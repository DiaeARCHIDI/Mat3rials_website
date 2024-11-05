from flask import Flask, render_template, request, redirect, url_for, flash, session
import os

app = Flask(__name__)
app.secret_key = "votre_cle_secrete"  # Necessary for `flash`
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# Make login required before accessing other pages
def login_required(f):
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash("Vous devez être connecté pour accéder à cette page.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

# Login page as the main page
@app.route('/')
def login():
    return render_template("index.html")

@app.route("/login", methods=["POST"])
def authenticate():
    username = request.form.get("username")
    password = request.form.get("password")
    if username.isalpha() and password.isdigit() and len(password) == 8:
        session['logged_in'] = True
        session['username'] = username
        return redirect(url_for("home"))
    else:
        flash("Identifiant ou mot de passe incorrect (8 chiffres pour le mot de passe)")
        return redirect(url_for("login"))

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
