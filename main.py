from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user,
)

from flask_sqlalchemy import SQLAlchemy
import os
import hashlib
import cv2
import random
import time
import open3d as o3d
import numpy as np
import threading
import json
import subprocess
from flask import jsonify
from models import db, User, Admin, Video, Material, Composition, Parameters

# Importing the initialization script
from init_db import initialize_database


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
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return None
    return User.query.get(user_id)


# Routes
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password, user.cell):
            login_user(user)
            return redirect(url_for("home"))
        else:
            flash("Identifiant ou mot de passe incorrect.")
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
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


@app.route("/admin/users")
@login_required
def admin_users():
    # Vérifier si l'utilisateur connecté est SuperAdmin
    # if not current_user.admin or current_user.admin.role != 'SuperAdmin':
    if not isinstance(current_user, Admin) or current_user.role != "SuperAdmin":
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for("home"))

    # Récupérer tous les utilisateurs
    users = User.query.all()
    return render_template("admin_users.html", users=users)


@app.route("/admin/user/<int:user_id>")
@login_required
def admin_user_videos(user_id):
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
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    return render_template("accueil.html", is_super_admin=is_super_admin)


@app.route("/upload")
@login_required
def upload():
    is_super_admin = (
        isinstance(current_user, Admin) and current_user.role == "SuperAdmin"
    )
    return render_template("upload.html", is_super_admin=is_super_admin)


@app.route("/upload_video", methods=["POST"])
@login_required
def upload_video():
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
    # Vérifier si l'utilisateur est un SuperAdmin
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
    logout_user()
    flash("Déconnecté avec succès.")
    return redirect(url_for("login"))


@app.route("/parametres/<int:video_id>", methods=["GET", "POST"])
@login_required
def parametres(video_id):
    # Vérification des droits de l'utilisateur
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à configurer les paramètres de cette vidéo.")
        return redirect(url_for("view_uploaded_videos"))

    parameters = None

    if request.method == "POST":
        # Récupérer les valeurs du formulaire
        epaisseur = request.form.get("epaisseur", type=int)  # Convertir en entier
        isolant = request.form.get("isolant")
        isolation_acoustique = request.form.get("isolationAcoustique")
        texture = request.form.get("texture")
        couleur = request.form.get("couleur")

        # Validation des données (vous pouvez ajouter plus de validations si nécessaire)
        if (
            not epaisseur
            or not isolant
            or not isolation_acoustique
            or not texture
            or not couleur
        ):
            flash("Tous les champs doivent être remplis.", "danger")
            return redirect(url_for("parametres", video_id=video_id))

        parameters = Parameters(
            epaisseur=epaisseur,
            isolant=isolant,
            isolation_acoustique=isolation_acoustique,
            texture=texture,
            couleur=couleur,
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
    if not os.path.exists(saved_frames_folder):
        raise FileNotFoundError(f"Le dossier '{saved_frames_folder}' n'existe pas.")

    saved_frames = os.listdir(saved_frames_folder)
    if saved_frames:
        random_frame = random.choice(saved_frames)
        return os.path.join(saved_frames_folder, random_frame)
    else:
        return None


def generate_3d_point_cloud(image_path, resize_dim=(256, 256)):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Le fichier image '{image_path}' n'existe pas.")

    # Charger l'image en niveaux de gris
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(
            "Impossible de lire l'image. Vérifiez qu'il s'agit d'un fichier image valide."
        )

    # Redimensionner l'image
    image = cv2.resize(image, resize_dim)

    # Générer les coordonnées 3D (X, Y, Z)
    h, w = image.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    z = image.astype(float)

    # Créer un nuage de points
    points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)

    # Retourner les points sous forme de JSON
    return points.tolist()


"""
@app.route('/reconstruction_3d', methods=['GET', 'POST'])
@login_required
def reconstruction_3d():
    if request.method == 'POST':
        try:
            # Chemin de l'image source
            image_path = os.path.join(app.root_path, 'static', 'uploads', 'frames_video_3', 'frame_0.jpg')
            if not os.path.exists(image_path):
                flash("Le fichier d'image source n'existe pas : vérifiez le chemin.", "danger")
                return redirect(url_for('view_uploaded_videos'))

            # Générer le nuage de points 3D
            points = generate_3d_point_cloud(image_path)
            flash("Reconstruction 3D générée avec succès.", "success")
        except FileNotFoundError as e:
            flash(str(e), "danger")
            return redirect(url_for('view_uploaded_videos'))
        except Exception as e:
            flash(f"Erreur lors de la génération de la reconstruction 3D : {str(e)}", "danger")
            return redirect(url_for('home'))

        # Retourner les points pour être utilisés côté client
        return render_template('reconstruction_3d.html', points=points)

    return render_template('reconstruction_3d.html', points=None)



@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
    # Charger l'image
    image_path = "C:/Users/diaea/Downloads/Tour_Eiffel_Wikimedia_Commons.jpg"
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

    if image is None:
        return "Erreur lors du chargement de l'image."

    # Redimensionner pour réduire la complexité (optionnel)
    image = cv2.resize(image, (256, 256))

    # Générer les coordonnées 3D (X, Y, Z)
    h, w = image.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    z = image.astype(float)

    # Créer un nuage de points
    points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)
    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)

    # Démarrer le serveur WebRTC pour afficher dans le navigateur
    o3d.visualization.webrtc_server.enable_webrtc()
    #o3d.visualization.draw_geometries([pcd], window_name="Objet 3D")
    # Rendre le nuage de points dans une page HTML
    return render_template("reconstruction_3D.html")




@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
    # Charger l'image
    image_path = "C:/Users/diaea/Downloads/Tour_Eiffel_Wikimedia_Commons.jpg"
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

    if image is None:
        return "Erreur lors du chargement de l'image."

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
"""
from flask import session


@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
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


"""

@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
    # Charger l'image
    image_path = "C:/Users/diaea/Downloads/Tour_Eiffel_Wikimedia_Commons.jpg"
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

    if image is None:
        return "Erreur lors du chargement de l'image."

    # Redimensionner pour réduire la complexité (optionnel)
    image = cv2.resize(image, (256, 256))

    # Générer les coordonnées 3D (X, Y, Z)
    h, w = image.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    z = image.astype(float)

    # Vérifiez les valeurs des coordonnées
    print("X min:", x.min(), "X max:", x.max())
    print("Y min:", y.min(), "Y max:", y.max())
    print("Z min:", z.min(), "Z max:", z.max())

    # Créer un nuage de points
    points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)

    # Vérifiez le nombre de points
    print("Nombre de points:", points.shape[0])

    # Sauvegarder le nuage de points dans un fichier .ply (format compatible avec Open3D)
    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)
    ply_path = "static/pointcloud.ply"
    o3d.io.write_point_cloud(ply_path, pcd)

    # Convertir le fichier PLY en format Potree
    potree_output_dir = "static/potree_output"
    if not os.path.exists(potree_output_dir):
        os.makedirs(potree_output_dir)
    ply_path = "C:/Users/diaea/Downloads/stanford_bunny_reduced.ply"
    potree_converter_path = "C:/Users/diaea/PotreeConverter/build/Release/PotreeConverter.exe"  # Chemin vers PotreeConverter.exe
    subprocess.run(
        [
            potree_converter_path,
            ply_path,
            "-o",
            potree_output_dir,
            "--output-format",
            "BINARY",
            "--source",
            "ply",
        ]
    )

    # Renvoyer la page HTML avec la possibilité de voir la reconstruction
    return render_template("reconstruction_3D.html")



@app.route("/reconstruction_3d", methods=["GET", "POST"])
@login_required
def reconstruction_3d():
    # Charger l'image
    image_path = "C:/Users/diaea/Downloads/Tour_Eiffel_Wikimedia_Commons.jpg"
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

    if image is None:
        return "Erreur lors du chargement de l'image."

    # Redimensionner pour réduire la complexité (optionnel)
    image = cv2.resize(image, (256, 256))

    # Générer les coordonnées 3D (X, Y, Z)
    h, w = image.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    z = image.astype(float)

    # Créer un nuage de points
    points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)

    # Convertir les points en JSON
    points_list = points.tolist()
    with open("static/points.json", "w") as f:
        json.dump(points_list, f)

    # Renvoyer la page HTML avec la possibilité de voir la reconstruction
    return render_template("reconstruction_3D.html")


@app.route("/points")
@login_required
def get_points():
    with open("static/points.json", "r") as f:
        points = json.load(f)
    return jsonify(points)
"""

# Création des tables
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
