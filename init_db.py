def initialize_database():
    """
    Initialise la base de données en créant les tables nécessaires et en ajoutant des données par défaut.
        
    Résultat :
    - Crée toutes les tables de la base de données.
    - Ajoute des matériaux par défaut dans la table `Material` si elle est vide.
    - Crée des utilisateurs avec le rôle "SuperAdmin" si les utilisateurs par défaut n'existent pas.
    """
    from models import db, User, Admin, Video, Material, Composition, Parameters
    
    # Créer toutes les tables
    db.create_all()

    # Ajouter des matériaux par défaut si la table est vide
    if not Material.query.first():
        default_materials = ["Plâtre", "Béton", "Bois", "Métal", "Autres"]
        for material_name in default_materials:
            new_material = Material(name=material_name)
            db.session.add(new_material)
        db.session.commit()
        print("Materials initialized with default data.")
        
    # Créer des utilisateurs par défaut s'ils n'existent pas
    if not User.query.filter_by(username='diae').first():
        #user1 = User.create_user(username='diae', password='12345678')  # Crée un utilisateur
        admin1 = Admin.create_admin(username='diae', password='12345678')  # Crée un admin associé à cet utilisateur
        print(f"SuperAdmin 'diae' created with role: {admin1.role}")

    if not User.query.filter_by(username='meryem').first():
        #user2 = User.create_user(username='meryem', password='12345678')  # Crée un utilisateur
        admin2 = Admin.create_admin(username='meryem', password='12345678')  # Crée un admin associé à cet utilisateur
        print(f"SuperAdmin 'meryem' created with role: {admin2.role}")

    if not User.query.filter_by(username='fatima-zahrae').first():
        #user3 = User.create_user(username='fatima-zahrae', password='12345678')  # Crée un utilisateur
        admin3 = Admin.create_admin(username='fatima-zahrae', password='12345678')  # Crée un admin associé à cet utilisateur
        print(f"SuperAdmin 'fatima-zahrae' created with role: {admin3.role}")

    db.session.commit()
    print("Database initialized with default data.")


if __name__ == "__main__":
    from your_app import app
    with app.app_context():
        initialize_database()
