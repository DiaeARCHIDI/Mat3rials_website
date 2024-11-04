from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "votre_cle_secrete"  # Nécessaire pour `flash`

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")
    password = request.form.get("password")
    
    # Vérification : identifiant avec des lettres seulement et mot de passe de 8 chiffres
    if username.isalpha() and password.isdigit() and len(password) == 8:
        return render_template("index.html", welcome_message=f"Bienvenue dans ta page, {username} !")
    else:
        flash("Identifiant ou mot de passe incorrect (8 chiffres pour le mot de passe)")
        return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)
