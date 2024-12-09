from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_sqlalchemy import SQLAlchemy
import os
import cv2
import numpy as np
import open3d as o3d
import random

app = Flask(__name__)
app.secret_key = "votre_cle_secrete"
#app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Configuration de Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Initialisation de SQLAlchemy
db = SQLAlchemy(app)

# Modèles de la base de données
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    videos = db.relationship('Video', backref='author', lazy=True)
    admin = db.relationship('Admin', backref='user', uselist=False)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True)
    role = db.Column(db.String(50), nullable=False, default='SuperAdmin')  # Rôle unique : SuperAdmin
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.current_timestamp())


class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    filepath = db.Column(db.String(500), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime, nullable=False, default=db.func.current_timestamp())
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    compositions = db.relationship('Composition', backref='video', lazy=True)
    
    __table_args__ = (
        db.UniqueConstraint('title', 'user_id', name='unique_title_per_user'),
        db.UniqueConstraint('filename', 'user_id', name='unique_filename_per_user'),
    )

class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
    compositions = db.relationship('Composition', backref='material', lazy=True)

class Composition(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey('material.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)

with app.app_context():
    # Création des utilisateurs administrateurs par défaut
    if not User.query.filter_by(username='diae').first():
        admin1 = User(username='diae', password='12345678')
        db.session.add(admin1)
        db.session.commit()
        admin1_role = Admin(user_id=admin1.id, role='SuperAdmin')
        db.session.add(admin1_role)

    if not User.query.filter_by(username='fatima-zahrae').first():
        admin3 = User(username='fatima-zahrae', password='12345678')
        db.session.add(admin3)
        db.session.commit()
        admin3_role = Admin(user_id=admin3.id, role='SuperAdmin')
        db.session.add(admin3_role)

    db.session.commit()


@login_manager.user_loader
def load_user(user_id):
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return None
    return User.query.get(user_id)

# Fonction pour extraire les images d'une vidéo
def extract_frames(video_path, output_folder, frame_interval=30):
    os.makedirs(output_folder, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    frame_count = 0
    saved_frames = []

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        if frame_count % frame_interval == 0:
            frame_filename = os.path.join(output_folder, f"frame_{frame_count}.jpg")
            cv2.imwrite(frame_filename, frame)
            saved_frames.append(frame_filename)
        frame_count += 1

    cap.release()
    return saved_frames

# Routes
@app.route('/')
def index():
    return render_template("index.html")

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            login_user(user)
            return redirect(url_for("home"))
        else:
            flash("Identifiant ou mot de passe incorrect.")
    return render_template("login.html")

@app.route('/signup', methods=["GET", "POST"])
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
            new_user = User(username=username, password=password)
            db.session.add(new_user)
            db.session.commit()
            flash("Inscription réussie. Veuillez vous connecter.")
            return redirect(url_for("login"))
    return render_template("signup.html")

@app.route('/admin_panel')
@login_required
def admin_panel():
    # Vérifie si l'utilisateur est un SuperAdmin
    admin = Admin.query.filter_by(user_id=current_user.id).first()
    if not admin or admin.role != 'SuperAdmin':
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for('home'))

    # Récupère tous les administrateurs
    superadmins = User.query.join(Admin).filter(Admin.role == 'SuperAdmin').all()
    return render_template('admin_panel.html', superadmins=superadmins)

@app.route('/add_superadmin', methods=['POST'])
@login_required
def add_superadmin():
    # Vérifie si l'utilisateur est un SuperAdmin
    admin = Admin.query.filter_by(user_id=current_user.id).first()
    if not admin or admin.role != 'SuperAdmin':
        flash("Accès refusé : vous n'êtes pas SuperAdmin.", "danger")
        return redirect(url_for('home'))

    username = request.form.get('username')
    password = request.form.get('password')

    if User.query.filter_by(username=username).first():
        flash("Un utilisateur avec ce nom existe déjà.", "danger")
        return redirect(url_for('admin_panel'))

    new_user = User(username=username, password=password)
    db.session.add(new_user)
    db.session.commit()
    new_admin = Admin(user_id=new_user.id, role='SuperAdmin')
    db.session.add(new_admin)
    db.session.commit()

    flash("SuperAdmin ajouté avec succès.")
    return redirect(url_for('admin_panel'))

@app.route('/delete_superadmin/<int:user_id>', methods=['POST'])
@login_required
def delete_superadmin(user_id):
    # Vérifie si l'utilisateur est un SuperAdmin
    admin = Admin.query.filter_by(user_id=current_user.id).first()
    if not admin or admin.role != 'SuperAdmin':
        flash("Accès refusé : vous n'êtes pas SuperAdmin.")
        return redirect(url_for('home'))

    # Empêcher la suppression du dernier SuperAdmin
    superadmins = Admin.query.filter_by(role='SuperAdmin').count()
    if superadmins <= 1:
        flash("Vous ne pouvez pas supprimer le dernier SuperAdmin.")
        return redirect(url_for('admin_panel'))

    user = User.query.get_or_404(user_id)
    admin_role = Admin.query.filter_by(user_id=user_id).first()
    db.session.delete(admin_role)
    db.session.delete(user)
    db.session.commit()

    flash("SuperAdmin supprimé avec succès.")
    return redirect(url_for('admin_panel'))

@app.route('/admin/users')
@login_required
def admin_users():
    # Vérifier si l'utilisateur connecté est SuperAdmin
    if not current_user.admin or current_user.admin.role != 'SuperAdmin':
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for('home'))

    # Récupérer tous les utilisateurs
    users = User.query.all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/user/<int:user_id>')
@login_required
def admin_user_videos(user_id):
    # Vérifier si l'utilisateur connecté est SuperAdmin
    if not current_user.admin or current_user.admin.role != 'SuperAdmin':
        flash("Accès refusé. Réservé aux administrateurs.", "danger")
        return redirect(url_for('home'))

    # Trouver l'utilisateur par ID
    user = User.query.get_or_404(user_id)

    # Récupérer les vidéos de cet utilisateur
    videos = Video.query.filter_by(user_id=user.id).all()

    return render_template('admin_user_videos.html', user=user, videos=videos)


@app.route('/delete_video_by_admin/<int:video_id>', methods=['POST'])
@login_required
def delete_video_by_admin(video_id):
    # Vérifier si l'utilisateur est un administrateur
    if not current_user.admin:
        flash("Vous n'avez pas l'autorisation de supprimer cette vidéo.", "danger")
        return redirect(url_for('index'))  # Rediriger vers la page d'accueil si l'utilisateur n'est pas admin

    # Récupérer la vidéo à supprimer par son ID
    video_to_delete = Video.query.get_or_404(video_id)

    # Vérifier que l'utilisateur est bien un admin et que la vidéo existe
    try:
        # Suppression de la vidéo de la base de données
        db.session.delete(video_to_delete)
        db.session.commit()
        flash("Vidéo supprimée avec succès.", "success")
    except Exception as e:
        db.session.rollback()  # Rollback en cas d'erreur
        flash(f"Erreur lors de la suppression de la vidéo: {str(e)}", "danger")

    # Retourner à la liste des vidéos de l'utilisateur (propriétaire de la vidéo)
    return redirect(url_for('admin_user_videos', user_id=video_to_delete.user_id))  # Utilisez `user_id` ici



@app.route('/home')
@login_required
def home():
    return render_template('accueil.html')

@app.route('/upload')
@login_required
def upload():
    return render_template('upload.html')

@app.route('/upload_video', methods=['POST'])
@login_required
def upload_video():
    if 'video' not in request.files:
        flash("Aucune vidéo sélectionnée.")
        return redirect(url_for('upload'))

    video = request.files['video']
    title = request.form.get("title")
    
    # Vérification des doublons
    if Video.query.filter_by(title=title, user_id=current_user.id).first():
        flash("Une vidéo avec ce titre existe déjà. Veuillez en choisir un autre.")
        return redirect(url_for('upload'))

    if Video.query.filter_by(filename=video.filename, user_id=current_user.id).first():
        flash("Cette vidéo a déjà été téléchargée.")
        return redirect(url_for('upload'))

    if video and video.filename != '':
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], video.filename)
        video.save(filepath)
        
        new_video = Video(title=title, filepath=filepath, filename=video.filename, user_id=current_user.id)
        db.session.add(new_video)
        db.session.commit()

        output_folder = os.path.join(app.config['UPLOAD_FOLDER'], f"frames_video_{new_video.id}")
        extract_frames(filepath, output_folder)

        flash("Vidéo téléchargée et images extraites avec succès.")
        # Rendre la page avec les informations sur la vidéo téléchargée
        return render_template('upload.html', video_filename=video.filename, video=new_video)
    else:
        flash("Erreur lors du téléchargement.")
        return redirect(url_for('upload'))

@app.route('/view_uploaded_videos')
@login_required
def view_uploaded_videos():
    videos = Video.query.filter_by(user_id=current_user.id).all()
    return render_template('view_uploaded_videos.html', videos=videos)

@app.route('/view_images/<int:video_id>')
@login_required
def view_images(video_id):
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à voir ces images.")
        return redirect(url_for('view_uploaded_videos'))

    output_folder = os.path.join(app.config['UPLOAD_FOLDER'], f"frames_video_{video_id}")
    if not os.path.exists(output_folder):
        flash("Aucune image extraite pour cette vidéo.")
        return redirect(url_for('view_uploaded_videos'))

    image_files = os.listdir(output_folder)
    image_urls = [url_for('static', filename=f"uploads/frames_video_{video_id}/{img}") for img in image_files]
    return render_template('view_images.html', video_title=video.title, image_urls=image_urls)

#######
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
        raise ValueError("Impossible de lire l'image. Vérifiez qu'il s'agit d'un fichier image valide.")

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
#######

@app.route('/delete_video/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à supprimer cette vidéo.")
        return redirect(url_for('view_uploaded_videos'))

    try:
        if os.path.exists(video.filepath):
            os.remove(video.filepath)
        frames_folder = os.path.join(app.config['UPLOAD_FOLDER'], f"frames_video_{video_id}")
        if os.path.exists(frames_folder):
            for file in os.listdir(frames_folder):
                os.remove(os.path.join(frames_folder, file))
            os.rmdir(frames_folder)
        db.session.delete(video)
        db.session.commit()
        flash("Vidéo supprimée avec succès.")
    except Exception as e:
        flash(f"Erreur lors de la suppression de la vidéo : {e}")
    return redirect(url_for('view_uploaded_videos'))

@app.route('/logout')
def logout():
    logout_user()
    flash("Déconnecté avec succès.")
    return redirect(url_for("login"))

@app.route('/parametres', methods=['GET'])
@login_required
def parametres():
    return render_template('parametres.html')
@app.route('/calcul_composition', methods=['POST'])
@login_required
def calcul_composition():
    try:
        # Récupération des paramètres depuis le formulaire (sinon on prend les valeurs par défaut)
        epaisseur = int(request.form.get("epaisseur", 0)) 
        isolant = request.form.get("isolant", "aucun")
        isolation_acoustique = request.form.get("isolationAcoustique", "faible")
        texture = request.form.get("texture", "lisse")
        couleur = request.form.get("couleur", "aucune")
        nombre_images = int(request.form.get("nombreImages", 10))  # Nombre d'images entre 1 et 20

        # Logique de calcul de la composition (fonction graine)
        composition = []
        # Retourner les résultats (dans la même page ou une autre page)
        return render_template('parametres.html', composition=composition)

    except ValueError:
        flash("Erreur dans les données saisies. Veuillez vérifier.")
        return redirect(url_for('parametres'))


# Création des tables
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
