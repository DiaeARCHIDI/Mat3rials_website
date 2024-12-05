from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_sqlalchemy import SQLAlchemy
import os
<<<<<<< HEAD
import hashlib
import cv2
import random
import time

=======
import cv2
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4

app = Flask(__name__)
app.secret_key = "votre_cle_secrete"
app.config['UPLOAD_FOLDER'] = 'static/uploads'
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
<<<<<<< HEAD
    video_hash = db.Column(db.String(64), nullable=False)  # SHA-256 hash
    uploaded_at = db.Column(db.DateTime, nullable=False, default=db.func.current_timestamp()) 
=======
    uploaded_at = db.Column(db.DateTime, nullable=False, default=db.func.current_timestamp())
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    compositions = db.relationship('Composition', backref='video', lazy=True)
    
    __table_args__ = (
        db.UniqueConstraint('title', 'user_id', name='unique_title_per_user'),
<<<<<<< HEAD
        db.UniqueConstraint('video_hash', 'user_id', name='unique_video_per_user'),
=======
        db.UniqueConstraint('filename', 'user_id', name='unique_filename_per_user'),
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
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
<<<<<<< HEAD
    db.create_all()  # Crée toutes les tables
=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
    # Création des utilisateurs administrateurs par défaut
    if not User.query.filter_by(username='diae').first():
        admin1 = User(username='diae', password='12345678')
        db.session.add(admin1)
        db.session.commit()
        admin1_role = Admin(user_id=admin1.id, role='SuperAdmin')
        db.session.add(admin1_role)

<<<<<<< HEAD
    if not User.query.filter_by(username='meryem').first():
        admin2 = User(username='meryem', password='12345678')
        db.session.add(admin2)
        db.session.commit()
        admin2_role = Admin(user_id=admin2.id, role='SuperAdmin')
        db.session.add(admin2_role)

=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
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

<<<<<<< HEAD

# Fonction pour calculer le hash d'une vidéo
def calculate_video_hash(file_path):
    hasher = hashlib.sha256()
    with open(file_path, 'rb') as video_file:
        while chunk := video_file.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()

=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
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
<<<<<<< HEAD

# Fonction pour générer des compositions aléatoires basées sur le hash vidéo
def generate_compositions(video_hash):
    random.seed(video_hash)  # Utiliser le hash comme graine
    materials = Material.query.all()
    
    if not materials:
        # Ajouter des matériaux par défaut si la table est vide
        default_materials = ["Plâtre", "Béton", "Bois", "Métal", "Autres"]
        for material_name in default_materials:
            new_material = Material(name=material_name)
            db.session.add(new_material)
        db.session.commit()
        materials = Material.query.all()
    
    quantities = [random.randint(0, 100) for _ in materials]
    total = sum(quantities)
    normalized_quantities = [round(q / total * 100, 2) for q in quantities]
    
    return [
        {"material": material, "quantity": quantity}
        for material, quantity in zip(materials, normalized_quantities)
    ]

=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4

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
<<<<<<< HEAD
    return redirect(url_for('admin_user_videos', user_id=video_to_delete.user_id))  # Utilisez user_id ici
=======
    return redirect(url_for('admin_user_videos', user_id=video_to_delete.user_id))  # Utilisez `user_id` ici
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4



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
<<<<<<< HEAD

    # Vérifier si le fichier vidéo est valide
    if not video or video.filename == '':
        flash("Erreur : fichier vidéo invalide.")
        return redirect(url_for('upload'))

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], video.filename)
    
    # Sauvegarder temporairement la vidéo pour calculer son hash
    video.save(filepath)

    # Calcul du hash SHA-256 de la vidéo
    with open(filepath, "rb") as file:
        file_hash = hashlib.sha256(file.read()).hexdigest()

    # Vérification des doublons
    if Video.query.filter_by(video_hash=file_hash, user_id=current_user.id).first():
        os.remove(filepath)  # Supprimer le fichier temporaire
        flash("Cette vidéo a déjà été téléchargée.")
        return redirect(url_for('upload'))

    if Video.query.filter_by(title=title, user_id=current_user.id).first():
        os.remove(filepath)  # Supprimer le fichier temporaire
        flash("Une vidéo avec ce titre existe déjà. Veuillez en choisir un autre.")
        return redirect(url_for('upload'))

    # Si tout est correct, enregistrer la vidéo dans la base de données
    new_video = Video(
        title=title,
        filepath=filepath,
        filename=video.filename,
        user_id=current_user.id,
        video_hash=file_hash
    )
    db.session.add(new_video)
    db.session.commit()

    # Générer et enregistrer les compositions
    compositions = generate_compositions(file_hash)
    for composition in compositions:
        new_composition = Composition(
            video_id=new_video.id,
            material_id=composition['material'].id,
            quantity=composition['quantity']
        )
        db.session.add(new_composition)
    db.session.commit()

    # Extraction des images de la vidéo
    output_folder = os.path.join(app.config['UPLOAD_FOLDER'], f"frames_video_{new_video.id}")
    extract_frames(filepath, output_folder)

    flash("Vidéo téléchargée et images extraites avec succès.")
    return render_template('upload.html', video_filename=video.filename, video=new_video)


@app.route('/video_compositions/<int:video_id>')
@login_required
def video_compositions(video_id):
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à voir ces compositions.")
        return redirect(url_for('view_uploaded_videos'))

    compositions = Composition.query.filter_by(video_id=video_id).all()
    return render_template('video_compositions.html', video=video, compositions=compositions)


=======
    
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
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4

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

<<<<<<< HEAD

=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
@app.route('/delete_video/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    video = Video.query.get_or_404(video_id)
<<<<<<< HEAD

=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
    if video.user_id != current_user.id:
        flash("Vous n'êtes pas autorisé à supprimer cette vidéo.")
        return redirect(url_for('view_uploaded_videos'))

    try:
<<<<<<< HEAD
        # Supprimer les compositions associées à la vidéo
        compositions = Composition.query.filter_by(video_id=video.id).all()
        for composition in compositions:
            db.session.delete(composition)  # Supprimer chaque entrée de composition
        db.session.commit()  # Commit des suppressions de compositions

        # Supprimer le fichier vidéo
        if os.path.exists(video.filepath):
            time.sleep(1)  # Attendre 1 seconde pour s'assurer que le fichier est libre
            os.remove(video.filepath)

        # Supprimer les frames associées
=======
        if os.path.exists(video.filepath):
            os.remove(video.filepath)
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
        frames_folder = os.path.join(app.config['UPLOAD_FOLDER'], f"frames_video_{video_id}")
        if os.path.exists(frames_folder):
            for file in os.listdir(frames_folder):
                os.remove(os.path.join(frames_folder, file))
            os.rmdir(frames_folder)
<<<<<<< HEAD

        # Supprimer la vidéo de la base de données
        db.session.delete(video)
        db.session.commit()
        flash("Vidéo supprimée avec succès.", "success")
    except Exception as e:
        db.session.rollback()  # Rollback en cas d'échec
        flash(f"Erreur lors de la suppression de la vidéo : {e}", "danger")
    return redirect(url_for('view_uploaded_videos'))



=======
        db.session.delete(video)
        db.session.commit()
        flash("Vidéo supprimée avec succès.")
    except Exception as e:
        flash(f"Erreur lors de la suppression de la vidéo : {e}")
    return redirect(url_for('view_uploaded_videos'))

>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
@app.route('/logout')
def logout():
    logout_user()
    flash("Déconnecté avec succès.")
    return redirect(url_for("login"))

<<<<<<< HEAD

=======
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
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
<<<<<<< HEAD
        
=======

>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4

# Création des tables
with app.app_context():
    db.create_all()

if __name__ == "__main__":
<<<<<<< HEAD
    app.run(debug=True) 
=======
    app.run(debug=True)
>>>>>>> 9178e7dcf475875b0956547d24cc37e9782984b4
