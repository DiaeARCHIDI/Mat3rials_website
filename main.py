from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager,
    login_user,
    login_required,
    logout_user,
    current_user,
)
import os
import cv2
import numpy as np
import random
import time
import json
from flask import jsonify
from models import db, User, Admin, Video, Composition, Parameters
from flask import session
from models import FAQ
from collections import Counter
from init_db import initialize_database
from werkzeug.security import check_password_hash


app = Flask(__name__)
app.secret_key = "votre_cle_secrete"
app.config["UPLOAD_FOLDER"] = "static/uploads"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///site.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# Initialization of SQLAlchemy
db.init_app(app)

# Configuration of Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# Initialize the database and default data
with app.app_context():
    initialize_database()


@login_manager.user_loader
def load_user(user_id):
    """
    Loads a user from their unique identifier.
    - user_id: Identifier (int or convertible to int).
    - Returns the corresponding User object or None if the ID is invalid or does not exist.
    - Checks the validity of the ID and handles exceptions (ValueError, TypeError).
    """
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return None
    return User.query.get(user_id)


@app.route("/change_password", methods=["GET", "POST"])
@login_required
def change_password():
    """
    Handles password change for the current user.
    - Verifies the current password, checks the new password's length, and ensures the new password matches the confirmation.
    - Updates the password if all validations pass, and flashes success or error messages accordingly.
    """
    if request.method == "POST":
        # Retrieving form fields
        current_password = request.form.get("current_password")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        user = current_user
        if user is None:
            flash("Utilisateur non trouvé.", "danger")
            return redirect(url_for("change_password"))

        if not user.check_password(current_password, user.cell):
            flash("Mot de passe actuel incorrect.", "danger")
            return redirect(url_for("change_password"))

        # Checking the length of the new password
        if len(new_password) < 8:
            flash("Le mot de passe doit contenir au moins 8 caractères.", "danger")
            return redirect(url_for("change_password"))

        # Checking that the two new passwords match
        if new_password != confirm_password:
            flash("Les nouveaux mots de passe ne correspondent pas.", "danger")
            return redirect(url_for("change_password"))

        # Updating the user's password
        user.set_password(new_password, user.cell)
        db.session.commit()

        flash("Mot de passe changé avec succès.", "success")
        return redirect(url_for("change_password"))

    return render_template("change_password.html")


@app.route("/")
def index():
    """
    Return the homepage.
    """
    return render_template("index.html")


@app.route("/add_question", methods=["POST"])
def add_question():
    """
    Allows a user to submit a question anonymously.
    """
    data = request.get_json()

    if "question" not in data:
        return jsonify({"error": "Le champ 'question' est requis."}), 400

    new_question = FAQ(question=data["question"], status="pending")
    db.session.add(new_question)
    db.session.commit()
    return jsonify({"message": "Question soumise avec succès."}), 201


@app.route("/get_pending_questions", methods=["GET"])
def get_pending_questions():
    """
    Retrieves all questions with 'pending' status from the FAQ.
    """
    questions = FAQ.query.filter_by(status="pending").all()
    return jsonify(
        [{"id": q.id, "question": q.question, "status": q.status} for q in questions]
    )


@app.route("/manage_question", methods=["POST"])
def manage_question():
    """
    Manages the actions for a pending question in the FAQ.
    - Requires 'question_id' and 'action' fields in the request data.
    - 'approve' action updates the question's answer and changes the status to 'answered'.
    - 'delete' action removes the question from the database.
    - Returns a success or error message based on the action performed.
    """
    data = request.get_json()

    if "question_id" not in data or "action" not in data:
        return (
            jsonify({"error": "Les champs 'question_id' et 'action' sont requis."}),
            400,
        )

    question_id = data["question_id"]
    action = data["action"]
    answer = data.get("answer")

    faq_item = FAQ.query.filter_by(id=question_id, status="pending").first()

    if not faq_item:
        return jsonify({"error": "Question non trouvée."}), 404

    if action == "approve" and answer:
        faq_item.answer = answer
        faq_item.status = "answered"
    elif action == "delete":
        db.session.delete(faq_item)

    db.session.commit()
    return jsonify({"message": "Action effectuée avec succès."}), 200


@app.route("/get_faq")
def get_faq():
    """
    Retrieves all FAQs from the database.
    """
    faqs = FAQ.query.all()
    faq_list = [{"question": faq.question, "answer": faq.answer} for faq in faqs]
    return jsonify(faq_list)


@app.route("/user_questions")
@login_required
def user_questions():
    """
    Verifies if the current user is a SuperAdmin and allows access to the user questions page.
    - Checks if the current user is an Admin with the "SuperAdmin" role.
    - If not, flashes an error message and redirects to the home page.
    - If the user is a SuperAdmin, renders the 'questions_utilisateurs.html' template.
    """
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for("index"))

    return render_template("questions_utilisateurs.html")


@app.context_processor
def inject_user_permissions():
    """
    Injecte les permissions utilisateur dans le contexte des templates.
    """
    return {"is_super_admin": getattr(current_user, "is_super_admin", False)}


@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Manages user login via a form.
    Retrieves username and password via POST and checks the credentials.
    If valid, the user is logged in and redirected.
    Otherwise, an error message is displayed.
    """
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()

        if user:
            # Check if the password is correct
            if user.check_password(password, user.cell):
                login_user(user)
                return redirect(url_for("home"))
            else:
                flash("Mot de passe incorrect.", "error")
        """else:
            flash(
                "Nom d'utilisateur incorrect.", "error"
            )  # Message pour utilisateur incorrect"""

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    """
    Manages the registration of a new user via a form.

    - Checks the availability of the username, the match of passwords, and their length.
    - If valid, creates a new user and redirects to the login page.
    - Displays error messages for invalid cases (existing username, non-matching passwords, or too short).
    - In case of an exception (error during user creation), a generic message can be displayed.
    """
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if User.query.filter_by(username=username).first():
            flash("Cet identifiant existe déjà.")
        elif password != confirm_password:
            flash("Les mots de passe ne correspondent pas.")
        elif len(password) < 8:
            flash("Le mot de passe doit contenir au moins 8 caractères.")
        else:
            # Use the create_user method to create a new user.
            new_user = User.create_user(username=username, password=password)

            flash("Inscription réussie. Veuillez vous connecter.")
            return redirect(url_for("login"))
    return render_template("signup.html")


@app.route("/admin_panel")
@login_required
def admin_panel():
    """
    Displays the admin panel for SuperAdmins.

    - Checks if the logged-in user is a SuperAdmin.
    - If the user does not have the 'SuperAdmin' role, access is denied and a redirection to the homepage occurs.
    - Retrieves all administrators with the 'SuperAdmin' role and passes them to the `admin_panel.html` template."
    """
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for("home"))
    superadmins = Admin.query.filter_by(role="SuperAdmin").all()
    return render_template("admin_panel.html", superadmins=superadmins)


@app.route("/add_superadmin", methods=["POST"])
@login_required
def add_superadmin():
    """
    Allows a SuperAdmin to add a new administrator.
    - Checks if the logged-in user is a SuperAdmin.
    - If the user is not a SuperAdmin, access is denied and a redirection to the homepage occurs.
    - Verifies that the username does not already exist in the database before creating a new administrator.
    - If the user exists, displays an error message and redirects to the admin panel.
    - If valid, creates a new administrator and redirects to the admin panel with a success message.
    """
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.", "danger")
        return redirect(url_for("home"))

    username = request.form.get("username")
    password = request.form.get("password")

    if User.query.filter_by(username=username).first():
        flash("Un utilisateur avec ce nom existe déjà.", "danger")
        return redirect(url_for("admin_panel"))
    new_admin = Admin.create_admin(username=username, password=password)
    flash("SuperAdmin ajouté avec succès.")
    return redirect(url_for("admin_panel"))


@app.route("/delete_superadmin/<int:user_id>", methods=["POST"])
@login_required
def delete_superadmin(user_id):
    """
    Allows a SuperAdmin to delete another SuperAdmin.
    - Checks that the logged-in user is a SuperAdmin.
    - Prevents the deletion of the last SuperAdmin (if there is only one SuperAdmin left, deletion is forbidden).
    - Retrieves the user and their admin role via the ID, then deletes them from the database.
    - If the deletion is successful, redirects to the admin panel with a success message.
    Exceptions:
    If the user does not exist or if the ID is invalid, a get_or_404 exception is raised.
    """
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for("home"))

    superadmins = Admin.query.filter_by(role="SuperAdmin").count()
    if superadmins <= 1:
        flash("Vous ne pouvez pas supprimer le dernier SuperAdmin.")
        return redirect(url_for("admin_panel"))

    user = User.query.get_or_404(user_id)
    admin_role = Admin.query.filter_by(id=user_id).first()
    db.session.delete(admin_role)
    db.session.delete(user)
    db.session.commit()

    flash("SuperAdmin supprimé avec succès.")
    return redirect(url_for("admin_panel"))


@app.route("/admin/user/<int:user_id>")
@login_required
def admin_user_videos(user_id):
    """
    Allows a SuperAdmin to view the videos of a specific user.
    - Checks if the logged-in user is a SuperAdmin.
    - If the user is not a SuperAdmin, access is denied and redirected to the homepage.
    - Loads the user's information and their videos, then passes them to the admin_user_videos.html template.
    Exceptions:
    - If the specified user does not exist, a get_or_404 exception is raised.
    """
    is_superadmin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    if not is_superadmin:
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for("home"))
    user = User.query.get_or_404(user_id)
    videos = Video.query.filter_by(user_id=user.id).all()

    return render_template(
        "admin_user_videos.html", user=user, videos=videos, is_superadmin=is_superadmin
    )


@app.route("/delete_video_by_admin/<int:video_id>", methods=["POST"])
@login_required
def delete_video_by_admin(video_id):
    """
    Permet à un SuperAdmin de supprimer une vidéo et ses données associées.

    Arguments :
    - video_id : ID de la vidéo à supprimer.

    Résultat :
    - Supprime la vidéo, ses compositions, ses paramètres et ses fichiers associés.
    - En cas d'erreur, affiche un message d'échec et effectue un rollback de la transaction.
    """
    # Vérifier si l'utilisateur est un administrateur
    is_admin = isinstance(current_user, Admin) and current_user.role == "SuperAdmin"

    # Rediriger si l'utilisateur n'est pas un admin
    if not is_admin:
        flash("Vous n'avez pas l'autorisation de supprimer cette vidéo.", "danger")
        return redirect(url_for("index"))  # Redirection vers la page d'accueil
    # Récupérer la vidéo à supprimer par son ID
    video_to_delete = Video.query.get_or_404(video_id)

    try:
        # Supprimer les compositions associées à la vidéo
        compositions = Composition.query.filter_by(video_id=video_to_delete.id).all()
        for composition in compositions:
            db.session.delete(composition)  # Supprimer chaque entrée de composition

        # Supprimer les paramètres associés à la vidéo
        parameters = Parameters.query.filter_by(video_id=video_to_delete.id).first()
        if parameters:
            db.session.delete(
                parameters
            )  # Supprimer les paramètres associés à la vidéo

        db.session.commit()  # Commit des suppressions de compositions

        # Supprimer le fichier vidéo
        if os.path.exists(video_to_delete.filepath):
            time.sleep(1)  # Attendre 1 seconde pour s'assurer que le fichier est libre
            os.remove(video_to_delete.filepath)

        # Supprimer les frames associées
        frames_folder = os.path.join(
            app.config["UPLOAD_FOLDER"], f"frames_video_{video_id}"
        )
        if os.path.exists(frames_folder):
            for file in os.listdir(frames_folder):
                os.remove(os.path.join(frames_folder, file))
            os.rmdir(frames_folder)

        # Supprimer la vidéo de la base de données
        db.session.delete(video_to_delete)
        db.session.commit()
        flash("Vidéo supprimée avec succès.", "success")
    except Exception as e:
        db.session.rollback()  # Rollback en cas d'échec
        flash(f"Erreur lors de la suppression de la vidéo : {e}", "danger")
    return redirect(
        url_for(
            "admin_user_videos", user_id=video_to_delete.user_id, is_superadmin=is_admin
        )
    )


@app.route("/home")
@login_required
def home():
    """
    Affiche la page d'accueil avec un indicateur si l'utilisateur est un SuperAdmin.
    """
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    return render_template("accueil.html", is_super_admin=is_super_admin)


@app.route("/upload")
@login_required
def upload():
    """
    Affiche la page de téléchargement avec un indicateur si l'utilisateur est un SuperAdmin.
    """
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    return render_template("upload.html", is_super_admin=is_super_admin)


@app.route("/upload_video", methods=["POST"])
@login_required
def upload_video():
    """
    Permet à un utilisateur de télécharger une vidéo et d'enregistrer ses informations.

    Arguments :
    - Aucune, mais la vidéo est obtenue via `request.files` et le titre via `request.form`.

    Résultat :
    - Vérifie la validité du fichier vidéo, détecte les doublons et enregistre la vidéo dans la base de données si tout est valide.
    - Extrait les images de la vidéo et les sauvegarde.
    - Si une erreur est détectée (fichier invalide, doublon), un message d'erreur est affiché et l'utilisateur est redirigé vers la page de téléchargement.
    """
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )

    if "video" not in request.files:
        flash("Aucune vidéo sélectionnée.")
        return redirect(url_for("upload"))

    video = request.files["video"]
    title = request.form.get("title")

    # Vérifier si le fichier vidéo est valide
    if not video or video.filename == "":
        flash("Erreur : fichier vidéo invalide.")
        return redirect(url_for("upload"))

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], video.filename)

    # Sauvegarder temporairement la vidéo pour calculer son hash
    video.save(filepath)

    # Créer une instance temporaire de Video pour calculer le hash
    temp_video = Video(
        title=title, filepath=filepath, filename=video.filename, user_id=current_user.id
    )
    video_hash = temp_video.generate_video_hash()

    # Vérification des doublons
    if Video.query.filter_by(video_hash=video_hash, user_id=current_user.id).first():
        os.remove(filepath)  # Supprimer le fichier temporaire
        flash("Cette vidéo a déjà été téléchargée.")
        return redirect(url_for("upload"))

    if Video.query.filter_by(title=title, user_id=current_user.id).first():
        os.remove(filepath)  # Supprimer le fichier temporaire
        flash("Une vidéo avec ce titre existe déjà. Veuillez en choisir un autre.")
        return redirect(url_for("upload"))

    # Si tout est correct, enregistrer la vidéo dans la base de données
    new_video = Video(
        title=title,
        filepath=filepath,
        filename=video.filename,
        user_id=current_user.id,
        video_hash=video_hash,
    )
    db.session.add(new_video)
    db.session.commit()

    # Extraction des images de la vidéo
    output_folder = os.path.join(
        app.config["UPLOAD_FOLDER"], f"frames_video_{new_video.id}"
    )
    extracted_frames = new_video.extract_frames(output_folder)

    flash("Vidéo téléchargée et images extraites avec succès.")
    return render_template(
        "upload.html",
        video_filename=video.filename,
        video=new_video,
        is_super_admin=is_super_admin,
    )


@app.route("/composition/<int:video_id>", methods=["GET"])
@login_required
def view_composition(video_id):
    """
    Permet à un utilisateur de visualiser la composition d'une vidéo, si l'utilisateur en est le propriétaire.

    Arguments :
    - video_id : ID de la vidéo dont la composition doit être affichée.

    Résultat :
    - Vérifie si l'utilisateur est autorisé à accéder à la composition de la vidéo.
    - Récupère et affiche la composition associée à la vidéo en fonction des paramètres configurés.
    - Affiche un message d'erreur si l'utilisateur n'est pas autorisé ou si aucun paramètre/composition n'est trouvé.
    """
    # Vérification des droits de l'utilisateur
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à voir la composition de cette vidéo.")
        return redirect(url_for("view_uploaded_videos"))

    # Récupérer les paramètres associés à cette vidéo
    parameters = (
        Parameters.query.filter_by(video_id=video_id)
        .order_by(Parameters.created_at.desc())
        .first()
    )

    # Filtrer les compositions associées aux paramètres sélectionnés

    if parameters:
        composition = Composition.query.filter_by(
            parameters_id=parameters.id, video_id=video_id
        ).all()
        if not composition:
            flash("Aucune composition calculée pour ces paramètres.", "danger")
            return redirect(url_for("parameters", video_id=video_id))
    else:
        flash("Aucun paramètre configuré pour cette vidéo.", "danger")
        composition = None  # Aucun paramètre, donc pas de composition à afficher

    return render_template(
        "video_compositions.html", video=video, composition=composition
    )


@app.route("/view_uploaded_videos")
@login_required
def view_uploaded_videos():
    """
    Permet à un utilisateur de visualiser ses vidéos téléchargées.

    Résultat :
    - Récupère toutes les vidéos de l'utilisateur connecté et les affiche sur la page `view_uploaded_videos.html`.
    - Indique si l'utilisateur est un SuperAdmin pour adapter l'affichage.
    """
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    videos = Video.query.filter_by(user_id=current_user.id).all()

    return render_template(
        "view_uploaded_videos.html", videos=videos, is_super_admin=is_super_admin
    )


@app.route("/view_images/<int:video_id>")
@login_required
def view_images(video_id):
    """
    Permet à un utilisateur ou un SuperAdmin de visualiser les images extraites d'une vidéo.

    Arguments :
    - video_id : ID de la vidéo dont les images doivent être affichées.

    Résultat :
    - Vérifie si l'utilisateur est autorisé à voir les images (propriétaire de la vidéo ou SuperAdmin).
    - Récupère et affiche les images extraites de la vidéo, ou affiche un message si aucune image n'est disponible.
    """
    session["video_id"] = video_id
    # Vérifier si l'utilisateur est un SuperAdmin
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id and not is_super_admin:
        flash("Vous n'êtes pas autorisé à voir ces images.")
        return redirect(url_for("view_uploaded_videos"))

    output_folder = os.path.join(
        app.config["UPLOAD_FOLDER"], f"frames_video_{video_id}"
    )
    if not os.path.exists(output_folder):
        flash("Aucune image extraite pour cette vidéo.")
        return redirect(url_for("view_uploaded_videos"))

    image_files = os.listdir(output_folder)
    image_urls = [
        url_for("static", filename=f"uploads/frames_video_{video_id}/{img}")
        for img in image_files
    ]
    return render_template(
        "view_images.html",
        video_title=video.title,
        image_urls=image_urls,
        is_super_admin=is_super_admin,
    )


@app.route("/delete_video/<int:video_id>", methods=["POST"])
@login_required
def delete_video(video_id):
    """
    Permet à un utilisateur de supprimer sa vidéo et ses données associées.

    Arguments :
    - video_id : ID de la vidéo à supprimer.

    Résultat :
    - Supprime la vidéo, ses compositions, ses paramètres, ses fichiers et frames associés.
    - En cas d'erreur, un message d'échec est affiché, et la transaction est annulée.
    """
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à supprimer cette vidéo.")
        return redirect(url_for("view_uploaded_videos"))

    try:
        # Supprimer les compositions associées à la vidéo
        compositions = Composition.query.filter_by(video_id=video.id).all()
        for composition in compositions:
            db.session.delete(composition)  # Supprimer chaque entrée de composition

        # Supprimer les paramètres associés à la vidéo
        parameters = Parameters.query.filter_by(video_id=video.id).first()
        if parameters:
            db.session.delete(
                parameters
            )  # Supprimer les paramètres associés à la vidéo

        db.session.commit()  # Commit des suppressions de compositions

        # Supprimer le fichier vidéo
        if os.path.exists(video.filepath):
            time.sleep(1)  # Attendre 1 seconde pour s'assurer que le fichier est libre
            os.remove(video.filepath)

        # Supprimer les frames associées

        frames_folder = os.path.join(
            app.config["UPLOAD_FOLDER"], f"frames_video_{video_id}"
        )
        if os.path.exists(frames_folder):
            for file in os.listdir(frames_folder):
                os.remove(os.path.join(frames_folder, file))
            os.rmdir(frames_folder)

        # Supprimer la vidéo de la base de données
        db.session.delete(video)
        db.session.commit()
        flash("Vidéo supprimée avec succès.", "success")
    except Exception as e:
        db.session.rollback()  # Rollback en cas d'échec
        flash(f"Erreur lors de la suppression de la vidéo : {e}", "danger")
    return redirect(url_for("view_uploaded_videos"))


@app.route("/logout")
def logout():
    """
    Déconnecte l'utilisateur et le redirige vers la page de connexion.
    """
    logout_user()
    flash("Déconnecté avec succès.")
    return redirect(url_for("login"))


@app.route("/parameters/<int:video_id>", methods=["GET", "POST"])
@login_required
def parameters(video_id):
    """
    Allows a user to configure the parameters associated with a video.

    Args:
    - video_id (int): ID of the video for which the parameters are being set.

    Returns:
    - Redirects the user if they do not have permission to configure the video.
    - If the form is submitted, validates the data and saves the parameters to the database.
    - Redirects to the composition calculation page upon successful saving, or displays an error message if needed.
    """
    video = Video.query.get_or_404(video_id)

    # Ensure the user is authorized to modify the video parameters
    if video.user_id != current_user.id:
        flash(
            "Vous n'êtes pas autorisé à configurer les paramètres de cette vidéo.",
            "danger",
        )
        return redirect(url_for("view_uploaded_videos"))

    parameters = None

    if request.method == "POST":
        # Retrieve form values and convert thickness to an integer
        thickness = request.form.get("thickness", type=int)
        insulation = request.form.get("insulation")
        acoustic_insulation = request.form.get("acoustic_insulation")
        texture = request.form.get("texture")
        color = request.form.get("color")

        # Validate input data (ensuring all fields are filled)
        if not all([thickness, insulation, acoustic_insulation, texture, color]):
            flash("Tous les champs doivent être remplis.", "danger")
            return redirect(url_for("parameters", video_id=video_id))

        # Save parameters to the database
        parameters = Parameters(
            thickness=thickness,
            insulation=insulation,
            acoustic_insulation=acoustic_insulation,
            texture=texture,
            color=color,
            video_id=video_id,
        )
        db.session.add(parameters)
        db.session.commit()  # Commit changes

        flash("Les paramètres ont été enregistrés avec succès.", "success")
        return redirect(url_for("calcul_composition", video_id=video_id))

    # Render the form with existing parameters
    return render_template("parameters.html", parameters=parameters, video=video)


@app.route("/calcul_composition/<int:video_id>", methods=["GET"])
@login_required
def calcul_composition(video_id):
    """
    Allows a user to calculate the composition of a video based on its parameters.

    Args:
    - video_id (int): ID of the video for which the composition should be calculated.

    Returns:
    - Checks if the user is authorized to calculate the composition and if the parameters are configured.
    - Computes and saves the composition, then redirects to the composition viewing page.
    - If an error occurs, an error message is displayed, and the user is redirected to the parameters page.
    """
    # Verify user authorization
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash(
            "Vous n'êtes pas autorisé à calculer la composition de cette vidéo.",
            "danger",
        )
        return redirect(url_for("view_uploaded_videos"))

    # Retrieve parameters associated with this video
    parameters = (
        Parameters.query.filter_by(video_id=video.id)
        .order_by(Parameters.created_at.desc())
        .first()
    )

    if not parameters:
        flash(
            "Veuillez configurer les paramètres avant de calculer la composition.",
            "danger",
        )
        return redirect(url_for("parameters", video_id=video.id))

    try:
        # Generate composition using Composition method
        composition = Composition.generate_compositions(video, parameters)
        flash("La composition a été calculée et enregistrée avec succès.", "success")
        return redirect(url_for("view_composition", video_id=video.id))
    except ValueError as e:
        flash(f"Erreur lors du calcul : {str(e)}", "danger")
        return redirect(url_for("parameters", video_id=video.id))


@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
    """
    Generates a 3D point cloud from a grayscale image.

    Returns:
    - A list of 3D points (X, Y, Z) representing the generated point cloud.
    - Raises a `FileNotFoundError` if the image does not exist.
    - Raises a `ValueError` if the image cannot be read properly.
    """
    # Retrieve video ID from session
    video_id = session.get("video_id")

    if not video_id:
        flash("Vidéo non trouvée.", "danger")
        return redirect(url_for("view_uploaded_videos"))

    if request.method == "POST":
        # Retrieve the selected image URL
        selected_image_url = request.form.get("selected_image")
        if not selected_image_url:
            flash("Aucune image sélectionnée.", "danger")
            return redirect(url_for("view_images", video_id=video_id))

        # Extract filename from the image URL
        image_filename = selected_image_url.split("/")[-1]

        # Construct the image path from the filename
        output_folder = os.path.join("static/uploads", f"frames_video_{video_id}")
        image_path = os.path.join(output_folder, image_filename)

        # Verify if the file exists
        if not os.path.exists(image_path):
            flash(
                f"Le fichier {image_filename} n'existe pas dans {output_folder}.",
                "danger",
            )
            return redirect(url_for("view_images", video_id=video_id))

        # Load the image
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            flash("Erreur lors du chargement de l'image.", "danger")
            return redirect(url_for("view_images", video_id=video_id))

        # Resize to reduce complexity (optional)
        image = cv2.resize(image, (256, 256))

        # Generate 3D coordinates (X, Y, Z)
        h, w = image.shape
        x, y = np.meshgrid(np.arange(w), np.arange(h))
        z = image.astype(float)

        # Create a point cloud
        points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)

        # Export points to JSON format
        points_json = points.tolist()
        with open("static/points_3d.json", "w") as f:
            json.dump(points_json, f)

        # Render HTML page with Three.js to display the point cloud
        return render_template("reconstruction_3D.html")

    # If GET method, display form or instructions page
    return render_template("select_image_for_reconstruction.html")


@app.route("/history")
@login_required
def history():
    """
    Retrieves the history of videos, their parameters, and compositions for the logged-in user.

    Returns:
    - Renders the history page displaying all user-uploaded videos along with their configurations and compositions.
    """
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    # Fetch all videos uploaded by the current user
    user_videos = Video.query.filter_by(user_id=current_user.id).all()

    # Build a structured history data list
    history_data = []
    for video in user_videos:
        # Retrieve all parameters associated with the video
        parameters_list = Parameters.query.filter_by(video_id=video.id).all()

        for parameters in parameters_list:
            # Retrieve all compositions linked to these parameters
            compositions = Composition.query.filter_by(
                parameters_id=parameters.id
            ).all()

            composition_data = []
            for composition in compositions:
                composition_data.append(
                    {
                        "material": composition.material.name,
                        "quantity": composition.quantity,
                    }
                )

            # Add video and parameter data to the history
            history_data.append(
                {
                    "video_title": video.title,
                    "created_at": parameters.created_at,
                    "parameters": {
                        "id": parameters.id,
                        "thickness": parameters.thickness,
                        "insulation": parameters.insulation,
                        "acoustic_insulation": parameters.acoustic_insulation,
                        "texture": parameters.texture,
                        "color": parameters.color,
                    },
                    "compositions": composition_data,
                }
            )

    # Render the history page with the compiled data
    return render_template(
        "history.html", history_data=history_data, is_super_admin=is_super_admin
    )


@app.route("/delete_composition/<int:parameters_id>", methods=["POST"])
@login_required
def delete_composition(parameters_id):
    """
    Deletes a composition and its associated parameters based on the given parameter ID.

    Arguments:
    - parameters_id: ID of the parameters to be deleted.

    Returns:
    - JSON response indicating success or failure of the deletion.
    """
    # Check if parameters exist and belong to the current user
    parameters = Parameters.query.filter_by(id=parameters_id).first()

    if not parameters or parameters.video.user_id != current_user.id:
        return jsonify({"error": "Paramètres introuvables ou non autorisés"}), 404

    # Delete all compositions associated with these parameters
    Composition.query.filter_by(parameters_id=parameters_id).delete()

    # Remove the parameters from the database
    db.session.delete(parameters)
    db.session.commit()

    return jsonify({"success": "Composition supprimée avec succès"})


@app.route("/submit_feedback", methods=["POST"])
@login_required
def submit_feedback():
    """
    Allows a user to submit feedback by rating between 1 and 5.

    Returns:
    - JSON response confirming feedback submission or indicating errors.
    """
    if not current_user.is_authenticated:
        return jsonify({"error": "Utilisateur non authentifié"}), 403

    # Retrieve data from the request
    data = request.get_json()
    user_review = data.get("user_review")  # Rating (1 to 5)
    user_id = data.get("user_id")

    # Validate rating range
    if user_review not in [1, 2, 3, 4, 5]:
        return jsonify({"error": "L'avis doit être compris entre 1 et 5"}), 400

    # Fetch user and update the review score
    user = User.query.get(user_id)
    if user:
        user.user_review = user_review
        print(f"Mise à jour de l'avis pour {user.username}: {user.user_review} étoiles")
        db.session.commit()
        db.session.flush()
        return jsonify({"message": "Avis enregistré avec succès"}), 200
    else:
        return jsonify({"error": "Utilisateur non trouvé"}), 404


@app.route("/admin/users")
@login_required
def admin_users():
    """
    Allows a SuperAdmin to view the user dashboard and review statistics.

    Returns:
    - Renders the admin dashboard with user details and feedback analytics.
    """
    if not isinstance(current_user, Admin) or current_user.role != "SuperAdmin":
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for("home"))

    # Fetch all users
    users = User.query.all()
    user_review = [user.user_review for user in users if user.user_review is not None]

    # Count occurrences of each rating
    count_user_review = dict(Counter(user_review))

    for i in range(1, 6):
        count_user_review.setdefault(i, 0)

    # Serialize for JSON
    count_user_review = {str(k): int(v) for k, v in count_user_review.items()}
    total_votes = len(user_review)

    return render_template(
        "admin_users.html",
        users=users,
        count_user_review=count_user_review,
        total_votes=total_votes,
    )


# Create database tables within the application context
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
