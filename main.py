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

from collections import Counter

from init_db import initialize_database

# Useful for the function for changing the password
from flask_wtf import FlaskForm
from wtforms import PasswordField
from wtforms.validators import DataRequired, Length


app = Flask(__name__)
app.secret_key = "votre_cle_secrete"
app.config["UPLOAD_FOLDER"] = "static/uploads"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///site.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# Initialisation de SQLAlchemy
db.init_app(app)

# Configuration de Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# Initialize the database and default data
with app.app_context():
    initialize_database()


@login_manager.user_loader
def load_user(user_id):
    """
    Charge un utilisateur depuis son identifiant unique.

    - user_id : Identifiant (int ou convertible en int).
    - Retourne l'objet `User` correspondant ou `None` si l'ID est invalide ou inexistant.
    - Vérifie la validité de l'ID et gère les exceptions (`ValueError`, `TypeError`).
    """
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return None
    return User.query.get(user_id)


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Mot de passe actuel", validators=[DataRequired()])
    new_password = PasswordField(
        "Nouveau mot de passe",
        validators=[
            DataRequired(),
            Length(
                min=8, message="Le mot de passe doit contenir au moins 8 caractères."
            ),
        ],
    )
    confirm_password = PasswordField(
        "Confirmer le nouveau mot de passe", validators=[DataRequired()]
    )


@app.route("/change_password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()

    if form.validate_on_submit():
        current_password = form.current_password.data
        new_password = form.new_password.data
        confirm_password = form.confirm_password.data

        user = current_user
        if user is None:
            flash("Utilisateur non trouvé.", "danger")
            return redirect(url_for("change_password"))

        if not user.check_password(current_password, user.cell):
            flash("Mot de passe actuel incorrect.", "danger")
            return redirect(url_for("change_password"))
        if new_password != confirm_password:
            flash("Les nouveaux mots de passe ne correspondent pas.", "danger")
            return redirect(url_for("change_password"))
        user.set_password(new_password, user.cell)

        db.session.commit()

        flash("Mot de passe changé avec succès.", "success")
        return redirect(url_for("change_password"))

    return render_template("change_password.html", form=form)


@app.route("/")
def index():
    """
    Rend la page d'accueil.
    """
    return render_template("index.html")


USER_QUESTIONS_FILE = "user_questions.json"
FAQ_FILE = "faq_data.json"


def load_faq_data():
    """Charge les FAQ depuis le fichier JSON."""
    if os.path.exists(FAQ_FILE):
        with open(FAQ_FILE, "r") as file:
            return json.load(file)
    return []


def save_faq_data(faq_items):
    """Sauvegarde les FAQ dans le fichier JSON."""
    with open(FAQ_FILE, "w") as file:
        json.dump(faq_items, file, indent=4)


def load_user_questions():
    """Charge les questions des utilisateurs depuis le fichier JSON."""
    if os.path.exists(USER_QUESTIONS_FILE):
        with open(USER_QUESTIONS_FILE, "r") as file:
            return json.load(file)
    return []


def save_user_questions(questions):
    """Sauvegarde les questions des utilisateurs dans le fichier JSON."""
    with open(USER_QUESTIONS_FILE, "w") as file:
        json.dump(questions, file, indent=4)


@app.route("/add_question", methods=["POST"])
def add_question():
    """
    Permet aux utilisateurs d'ajouter une question sans réponse.
    """
    data = request.get_json()

    if "question" not in data:
        return jsonify({"error": "Le champ 'question' est requis."}), 400

    user_questions = load_user_questions()
    user_questions.append({"question": data["question"], "status": "pending"})
    save_user_questions(user_questions)

    return " ", 201


@app.route("/get_user_questions", methods=["GET"])
def get_user_questions():
    """
    Renvoie la liste des questions soumises par les utilisateurs.
    """
    return jsonify(load_user_questions())


@app.route("/manage_question", methods=["POST"])
def manage_question():
    """
    Permet aux superadmins de répondre ou de supprimer une question.
    """
    data = request.get_json()
    if "question" not in data or "action" not in data:
        return jsonify({"error": "Les champs 'question' et 'action' sont requis."}), 400

    question = data["question"]
    action = data["action"]
    user_questions = load_user_questions()

    for q in user_questions:
        if q["question"] == question:
            if action == "approve" and "answer" in data:
                # Ajouter à la FAQ
                faq_items = load_faq_data()
                faq_items.append({"question": question, "answer": data["answer"]})
                save_faq_data(faq_items)
            # Supprimer la question
            user_questions.remove(q)
            save_user_questions(user_questions)
            return " ", 200

    return " ", 404


@app.route("/user_questions")
@login_required
def user_questions():
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(
            url_for("index")
        )  # Redirige l'utilisateur s'il n'est pas SuperAdmin

    return render_template("questions_utilisateurs.html")


@app.context_processor
def inject_user_permissions():
    """
    Injecte les permissions utilisateur dans le contexte des templates.
    """
    return {"is_super_admin": getattr(current_user, "is_super_admin", False)}


@app.route("/get_faq", methods=["GET"])
def get_faq():
    """
    Renvoie la liste des FAQ.
    """
    return jsonify(load_faq_data())


@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Gère la connexion d'un utilisateur via un formulaire.

    - Récupère `username` et `password` en POST et vérifie les identifiants.
    - Si validé, l'utilisateur est connecté et redirigé. Sinon, un message d'erreur est affiché.
    """
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()

        if user:
            # Vérifier si le mot de passe est correct
            if user.check_password(password, user.cell):
                login_user(user)
                return redirect(url_for("home"))
            else:
                flash(
                    "Mot de passe incorrect.", "error"
                )  # Message pour mot de passe incorrect
        else:
            flash(
                "Nom d'utilisateur incorrect.", "error"
            )  # Message pour utilisateur incorrect

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    """
    Gère l'inscription d'un nouvel utilisateur via un formulaire.

    - Vérifie la disponibilité de l'identifiant, la correspondance des mots de passe et leur longueur.
    - Si valide, crée un nouvel utilisateur et redirige vers la page de connexion.
    - Affiche des messages d'erreur pour les cas invalides (identifiant existant, mots de passe non correspondants, ou trop court).
    - En cas d'exception (erreur lors de la création de l'utilisateur), un message générique peut être affiché.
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
            # Utiliser la méthode create_user pour créer un nouvel utilisateur
            new_user = User.create_user(username=username, password=password)

            flash("Inscription réussie. Veuillez vous connecter.")
            return redirect(url_for("login"))
    return render_template("signup.html")


@app.route("/admin_panel")
@login_required
def admin_panel():
    """
    Affiche le panneau d'administration pour les SuperAdmins.

    - Vérifie si l'utilisateur connecté est un SuperAdmin.
    - Si l'utilisateur n'a pas le rôle "SuperAdmin", l'accès est refusé et une redirection vers la page d'accueil se produit.
    - Récupère tous les administrateurs avec le rôle "SuperAdmin" et les passe au modèle `admin_panel.html`.
    """
    # Vérifie si l'utilisateur est un SuperAdmin
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for("home"))

    # Récupère tous les administrateurs
    # superadmins = User.query.join(Admin).filter(Admin.role == 'SuperAdmin').all()
    superadmins = Admin.query.filter_by(role="SuperAdmin").all()
    return render_template("admin_panel.html", superadmins=superadmins)


@app.route("/add_superadmin", methods=["POST"])
@login_required
def add_superadmin():
    """
    Permet à un SuperAdmin d'ajouter un nouvel administrateur.

    - Vérifie si l'utilisateur connecté est un SuperAdmin.
    - Si l'utilisateur n'est pas SuperAdmin, l'accès est refusé et une redirection vers la page d'accueil a lieu.
    - Vérifie que le nom d'utilisateur n'existe pas déjà dans la base de données avant de créer un nouvel administrateur.
    - Si l'utilisateur existe, affiche un message d'erreur et redirige vers le panneau d'administration.
    - Si valide, crée un nouvel administrateur et redirige vers le panneau d'administration avec un message de succès.
    """
    # Vérifie si l'utilisateur est un SuperAdmin
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.", "danger")
        return redirect(url_for("home"))

    username = request.form.get("username")
    password = request.form.get("password")

    if User.query.filter_by(username=username).first():
        flash("Un utilisateur avec ce nom existe déjà.", "danger")
        return redirect(url_for("admin_panel"))

    # Créer un nouvel administrateur
    new_admin = Admin.create_admin(username=username, password=password)

    flash("SuperAdmin ajouté avec succès.")
    return redirect(url_for("admin_panel"))


@app.route("/delete_superadmin/<int:user_id>", methods=["POST"])
@login_required
def delete_superadmin(user_id):
    """
    Permet à un SuperAdmin de supprimer un autre SuperAdmin.

    - Vérifie que l'utilisateur connecté est un SuperAdmin.
    - Empêche la suppression du dernier SuperAdmin (si un seul SuperAdmin reste, la suppression est interdite).
    - Récupère l'utilisateur et son rôle administrateur via l'ID, puis les supprime de la base de données.
    - Si la suppression réussit, redirige vers le panneau d'administration avec un message de succès.

    Exceptions :
    - Si l'utilisateur n'existe pas ou si l'ID est invalide, une exception `get_or_404` est levée.
    """
    # Vérifie si l'utilisateur est un SuperAdmin
    admin = Admin.query.filter_by(id=current_user.id).first()
    if not admin or admin.role != "SuperAdmin":
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for("home"))

    # Empêcher la suppression du dernier SuperAdmin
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


"""
@app.route("/admin/users")
@login_required
def admin_users():
    
    Permet à un SuperAdmin de récupérer la liste de tous les utilisateurs.

    - Vérifie que l'utilisateur connecté est un SuperAdmin.
    - Si l'utilisateur n'est pas un SuperAdmin, l'accès est refusé et redirigé vers la page d'accueil.
    - Si valide, récupère tous les utilisateurs et les passe au modèle `admin_users.html`.

    Exceptions :
    - Aucun mécanisme d'exception spécifique n'est implémenté, mais des erreurs peuvent survenir
    si la base de données est inaccessible.
    
    # Vérifier si l'utilisateur connecté est SuperAdmin
    # if not current_user.admin or current_user.admin.role != 'SuperAdmin':
    if not isinstance(current_user, Admin) or current_user.role != "SuperAdmin":
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for("home"))

    # Récupérer tous les utilisateurs
    users = User.query.all()
    return render_template("admin_users.html", users=users, count_avis=count_avis)
"""


@app.route("/admin/user/<int:user_id>")
@login_required
def admin_user_videos(user_id):
    """
    Permet à un SuperAdmin de consulter les vidéos d'un utilisateur spécifique.

    - Vérifie si l'utilisateur connecté est un SuperAdmin.
    - Si l'utilisateur n'est pas un SuperAdmin, l'accès est refusé et redirigé vers la page d'accueil.
    - Charge les informations de l'utilisateur et ses vidéos, puis les passe au modèle `admin_user_videos.html`.

    Exceptions :
    - Si l'utilisateur spécifié n'existe pas, une exception `get_or_404` est levée.
    """
    # Vérifiez si l'utilisateur est un SuperAdmin
    is_superadmin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )

    # Redirection si l'utilisateur n'est pas autorisé
    if not is_superadmin:
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for("home"))

    # Charger les informations de l'utilisateur et des vidéos
    user = User.query.get_or_404(user_id)
    videos = Video.query.filter_by(user_id=user.id).all()

    # Passer le contexte explicite au template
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
            return redirect(url_for("parametres", video_id=video_id))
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


@app.route("/parametres/<int:video_id>", methods=["GET", "POST"])
@login_required
def parametres(video_id):
    """
    Permet à un utilisateur de configurer les paramètres associés à une vidéo.

    Arguments :
    - video_id : ID de la vidéo pour laquelle les paramètres sont définis.

    Résultat :
    - Vérifie les droits de l'utilisateur pour configurer les paramètres de la vidéo.
    - Si le formulaire est soumis, valide les données et enregistre les paramètres dans la base de données.
    - Redirige vers la page de calcul de composition après un enregistrement réussi ou affiche un message d'erreur si nécessaire.
    """
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à configurer les paramètres de cette vidéo.")
        return redirect(url_for("view_uploaded_videos"))

    parameters = None

    if request.method == "POST":
        # Récupérer les valeurs du formulaire
        thickness = request.form.get("thickness", type=int)  # Convertir en entier
        insulation = request.form.get("insulation")
        acoustic_insulation = request.form.get("acoustic_insulation")
        texture = request.form.get("texture")
        color = request.form.get("color")

        # Validation des données (vous pouvez ajouter plus de validations si nécessaire)
        if (
            not thickness
            or not insulation
            or not acoustic_insulation
            or not texture
            or not color
        ):
            flash("Tous les champs doivent être remplis.", "danger")
            return redirect(url_for("parametres", video_id=video_id))

        parameters = Parameters(
            thickness=thickness,
            insulation=insulation,
            acoustic_insulation=acoustic_insulation,
            texture=texture,
            color=color,
            video_id=video_id,
        )
        db.session.add(parameters)
        # Sauvegarder les modifications
        db.session.commit()

        flash("Les paramètres ont été enregistrés avec succès.", "success")
        # return redirect(url_for('calcul_composition', video_id=video_id))
        return redirect(url_for("calcul_composition", video_id=video_id))

    # Affichage du formulaire avec les paramètres existants
    return render_template("parametres.html", parameters=parameters, video=video)


@app.route("/calcul_composition/<int:video_id>", methods=["GET"])
@login_required
def calcul_composition(video_id):
    """
    Permet à un utilisateur de calculer la composition d'une vidéo en fonction de ses paramètres.

    Arguments :
    - video_id : ID de la vidéo pour laquelle la composition doit être calculée.

    Résultat :
    - Vérifie que l'utilisateur est autorisé à calculer la composition et que les paramètres sont configurés.
    - Calcule et enregistre la composition, puis redirige vers la page de visualisation de la composition.
    - En cas d'erreur, un message d'erreur est affiché et l'utilisateur est redirigé vers la page des paramètres.
    """
    # Vérification des droits de l'utilisateur
    video = Video.query.get_or_404(
        video_id
    )  # Récupérer l'instance de la vidéo à partir de l'ID
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à calculer la composition de cette vidéo.")
        return redirect(url_for("view_uploaded_videos"))

    # Récupérer les paramètres associés à cette vidéo
    parameters = (
        Parameters.query.filter_by(video_id=video.id)
        .order_by(Parameters.created_at.desc())
        .first()
    )

    if not parameters:
        flash("Veuillez configurer les paramètres avant de calculer la composition.")
        return redirect(url_for("parametres", video_id=video.id))

    try:
        # Générer la composition en utilisant la méthode de Composition
        composition = Composition.generate_compositions(
            video, parameters
        )  # Passer l'instance `video` ici
        flash("La composition a été calculée et enregistrée avec succès.")
        return redirect(url_for("view_composition", video_id=video.id))

    except ValueError as e:
        flash(f"Erreur lors du calcul : {str(e)}")
        return redirect(url_for("parametres", video_id=video.id))


def get_random_frame_from_extracted(saved_frames_folder):
    """
    Récupère un frame aléatoire à partir des images extraites d'une vidéo.

    Arguments :
    - saved_frames_folder : Chemin vers le dossier contenant les images extraites.

    Résultat :
    - Retourne le chemin du fichier d'un frame choisi aléatoirement, ou None si le dossier est vide.
    - Lève une exception `FileNotFoundError` si le dossier n'existe pas.
    """
    if not os.path.exists(saved_frames_folder):
        raise FileNotFoundError(f"Le dossier '{saved_frames_folder}' n'existe pas.")

    saved_frames = os.listdir(saved_frames_folder)
    if saved_frames:
        random_frame = random.choice(saved_frames)
        return os.path.join(saved_frames_folder, random_frame)
    else:
        return None


def generate_3d_point_cloud(image_path, resize_dim=(256, 256)):
    """
    Génère un nuage de points 3D à partir d'une image en niveaux de gris.

    Arguments :
    - image_path : Chemin vers l'image à traiter.
    - resize_dim : Dimensions (largeur, hauteur) pour redimensionner l'image avant traitement (par défaut (256, 256)).

    Résultat :
    - Retourne une liste de points 3D (X, Y, Z) représentant le nuage de points généré à partir de l'image.
    - Lève une exception `FileNotFoundError` si l'image n'existe pas.
    - Lève une exception `ValueError` si l'image ne peut pas être lue correctement.

    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Le fichier image '{image_path}' n'existe pas.")

    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(
            "Impossible de lire l'image. Vérifiez qu'il s'agit d'un fichier image valide."
        )

    image = cv2.resize(image, resize_dim)

    h, w = image.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    z = image.astype(float)

    points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)
    return points.tolist()


@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
    """
    Génère un nuage de points 3D à partir d'une image en niveaux de gris.

    Arguments :
    - image_path : Chemin vers l'image à traiter.
    - resize_dim : Dimensions (largeur, hauteur) pour redimensionner l'image avant traitement (par défaut (256, 256)).

    Résultat :
    - Retourne une liste de points 3D (X, Y, Z) représentant le nuage de points généré à partir de l'image.
    - Lève une exception `FileNotFoundError` si l'image n'existe pas.
    - Lève une exception `ValueError` si l'image ne peut pas être lue correctement.

    """
    # Récupérer l'ID de la vidéo depuis la session
    video_id = session.get("video_id")

    if not video_id:
        flash("Vidéo non trouvée.")
        return redirect(url_for("view_uploaded_videos"))

    if request.method == "POST":
        # Récupérer l'URL de l'image sélectionnée
        selected_image_url = request.form.get("selected_image")
        if not selected_image_url:
            flash("Aucune image sélectionnée.")
            return redirect(url_for("view_images", video_id=video_id))

        # Extraire le nom de fichier de l'URL de l'image
        image_filename = selected_image_url.split("/")[-1]

        # Construire le chemin de l'image à partir de son nom de fichier
        output_folder = os.path.join("static/uploads", f"frames_video_{video_id}")
        image_path = os.path.join(output_folder, image_filename)

        # Vérifier si le fichier existe
        if not os.path.exists(image_path):
            flash(f"Le fichier {image_filename} n'existe pas dans {output_folder}.")
            return redirect(url_for("view_images", video_id=video_id))
        # Charger l'image
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            flash("Erreur lors du chargement de l'image.")
            return redirect(url_for("view_images", video_id=video_id))

        # Redimensionner pour réduire la complexité (optionnel)
        image = cv2.resize(image, (256, 256))

        # Générer les coordonnées 3D (X, Y, Z)
        h, w = image.shape
        x, y = np.meshgrid(np.arange(w), np.arange(h))
        z = image.astype(float)

        # Créer un nuage de points
        points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)

        # Exporter les points au format JSON
        points_json = points.tolist()  # Convertir les points en liste Python
        with open("static/points_3d.json", "w") as f:
            json.dump(points_json, f)

        # Rendre la page HTML avec Three.js pour afficher le nuage de points
        return render_template("reconstruction_3D.html")

    # Si la méthode est GET, afficher le formulaire ou la page d'instructions
    return render_template("select_image_for_reconstruction.html")


@app.route("/history")
@login_required
def history():
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    # Récupérer les vidéos de l'utilisateur actuel
    user_videos = Video.query.filter_by(user_id=current_user.id).all()

    # Construire une liste des informations nécessaires
    history_data = []
    for video in user_videos:
        # Récupérer tous les paramètres associés à la vidéo
        parameters_list = Parameters.query.filter_by(video_id=video.id).all()

        for parameters in parameters_list:
            # Récupérer toutes les compositions associées à ces paramètres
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

            # Ajouter les données de la vidéo et des paramètres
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

    # Rendre la page avec les données
    return render_template(
        "history.html", history_data=history_data, is_super_admin=is_super_admin
    )


@app.route("/delete_composition/<int:parameters_id>", methods=["POST"])
@login_required
def delete_composition(parameters_id):
    # Vérifier que les paramètres existent et appartiennent à l'utilisateur actuel
    parameters = Parameters.query.filter_by(id=parameters_id).first()

    # Si les paramètres n'existent pas ou la vidéo associée n'appartient pas à l'utilisateur actuel
    if not parameters or parameters.video.user_id != current_user.id:
        return jsonify({"error": "Paramètres introuvables ou non autorisés"}), 404

    # Supprimer toutes les compositions associées
    Composition.query.filter_by(parameters_id=parameters_id).delete()

    # Supprimer les paramètres
    db.session.delete(parameters)
    db.session.commit()

    return jsonify({"success": "Composition supprimée avec succès"})


@app.route("/submit_feedback", methods=["POST"])
@login_required
def submit_feedback():
    # Vérification de l'utilisateur connecté
    if not current_user.is_authenticated:
        return jsonify({"error": "Utilisateur non authentifié"}), 403

    # Récupérer les données envoyées depuis le frontend
    data = request.get_json()
    user_review = data.get("user_review")  # Ce sera un entier (1, 2, 3, 4 ou 5)
    user_id = data.get("user_id")

    # Vérifier que l'avis est dans la plage valide
    if user_review not in [1, 2, 3, 4, 5]:
        return jsonify({"error": "L'avis doit être compris entre 1 et 5"}), 400

    # Vérifier si l'utilisateur existe
    user = User.query.get(user_id)
    if user:
        # Mise à jour de l'avis avec le nombre d'étoiles
        user.user_review = user_review
        print(
            f"Mise à jour de l'avis pour {user.username}: {user.user_review} étoiles"
        )  # Affichage de l'avis
        db.session.commit()
        db.session.flush()  # Pour s'assurer que la session est mise à jour immédiatement
        return jsonify({"message": "Avis enregistré avec succès"}), 200
    else:
        return jsonify({"error": "Utilisateur non trouvé"}), 404


@app.route("/admin/users")
@login_required
def admin_users():
    """
    Permet à un SuperAdmin de voir le tableau de bord avec tous les utilisateurs et les statistiques d'avis.
    """
    # Vérifier si l'utilisateur connecté est SuperAdmin
    if not isinstance(current_user, Admin) or current_user.role != "SuperAdmin":
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for("home"))

    # Récupérer tous les utilisateurs
    users = User.query.all()
    user_review = [
        user.user_review for user in users if user.user_review is not None
    ]  # Récupérer les avis

    # Compter les occurrences de chaque type d'avis
    count_user_review = dict(Counter(user_review))

    count_user_review.setdefault("1", 0)
    count_user_review.setdefault("2", 0)
    count_user_review.setdefault("3", 0)
    count_user_review.setdefault("4", 0)
    count_user_review.setdefault("5", 0)
    # Sérialisation pour JSON
    count_user_review = {str(k): int(v) for k, v in count_user_review.items()}
    total_votes = len(user_review)
    print("Résumé des avis:", count_user_review)
    print("Total des votes:", total_votes)

    return render_template(
        "admin_users.html",
        users=users,
        count_user_review=count_user_review,
        total_votes=total_votes,
    )


# Création des tables
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
