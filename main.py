from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import os

app = Flask(__name__)
app.secret_key = "votre_cle_secrete"
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Configuration de Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Modèle utilisateur
class User(UserMixin):
    def __init__(self, username):
        self.id = username
        self.name = username

# Simuler une base de données d'utilisateurs (remplacer cette base par une vraie base de données en production)
users_db = {}

@login_manager.user_loader
def load_user(user_id):
    return User(user_id) if user_id in users_db else None

# Routes
@app.route('/')
def index():
    return render_template("index.html")

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        # Vérification des identifiants
        if username in users_db and users_db[username] == password:
            user = User(username)
            login_user(user)
            return redirect(url_for("home"))
        else:
            flash("Identifiant ou mot de passe incorrect.")
            return redirect(url_for("login"))
    return render_template("login.html")

@app.route('/signup', methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        # Vérification de la validité
        if username in users_db:
            flash("Cet identifiant existe déjà.")
            return redirect(url_for("signup"))
        elif password != confirm_password:
            flash("Les mots de passe ne correspondent pas.")
            return redirect(url_for("signup"))
        elif len(password) < 8:
            flash("Le mot de passe doit contenir au moins 8 caractères.")
            return redirect(url_for("signup"))
        else:
            # Ajouter l'utilisateur à la base de données
            users_db[username] = password
            flash("Inscription réussie. Veuillez vous connecter.")
            return redirect(url_for("login"))
    return render_template("signup.html")

@app.route('/home')
@login_required
def home():
    video_url = None
    video_path = os.path.join(app.config['UPLOAD_FOLDER'], 'uploaded_video.mp4')
    if os.path.exists(video_path):
        video_url = url_for('static', filename='uploads/uploaded_video.mp4')
    return render_template('accueil.html', video_url=video_url)


@app.route('/upload')
@login_required
def upload():
    return render_template('upload.html')

@app.route('/upload_video', methods=['POST'])
@login_required
def upload_video():
    if 'video' not in request.files:
        return redirect(url_for('home'))
    video = request.files['video']
    if video and video.filename != '':
        video.save(os.path.join(app.config['UPLOAD_FOLDER'], 'uploaded_video.mp4'))
    return redirect(url_for('home'))

@app.route("/logout")
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    flash("Déconnecté avec succès")
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)