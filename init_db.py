from models import db, User, Admin, Material, FAQ


def initialize_database():
    """
    Initializes the database by creating necessary tables and adding default data.

    Result:
    - Creates all the tables in the database.
    - Adds default materials to the `Material` table if it is empty.
    - Creates users with the "SuperAdmin" role if the default users do not exist.
    - Adds default FAQs if the FAQ table is empty.
    """

    # Create all tables
    db.create_all()

    # Add default materials if the table is empty
    if not Material.query.first():
        default_materials = ["Plaster", "Concrete", "Wood", "Metal", "Other"]
        for material_name in default_materials:
            new_material = Material(name=material_name)
            db.session.add(new_material)
        db.session.commit()
        print("Materials initialized with default data.")

    # Add default FAQs if the table is empty
    if not FAQ.query.first():
        default_faqs = [
            {
                "question": "Y a-t-il des restrictions sur la taille des fichiers vidéo ?",
                "answer": "Oui, la taille maximale des fichiers vidéo pour les téléchargements est de 2 Go. Si votre vidéo dépasse cette taille, nous vous recommandons de la compresser avant de la télécharger.",
                "status": "répondu",
            },
            {
                "question": "Que faire si je rencontre un problème technique ?",
                "answer": "Si vous rencontrez un problème technique, vérifiez d'abord votre connexion Internet et actualisez la page. Si le problème persiste, contactez notre support via le formulaire de contact disponible sur le site.",
                "status": "répondu",
            },
            {
                "question": "Mes vidéos sont-elles protégées et privées ?",
                "answer": "Les vidéos que vous téléchargez sont strictement privées et protégées. Elles sont cryptées à l'aide d'algorithmes de sécurité avancés et accessibles uniquement via votre compte.",
                "status": "répondu",
            },
            {
                "question": "Quels types de vidéos puis-je télécharger sur la plateforme ?",
                "answer": "Vous pouvez télécharger des vidéos dans des formats courants tels que MP4, MOV et AVI. Assurez-vous que la vidéo soit de bonne qualité pour obtenir des résultats précis.",
                "status": "répondu",
            },
        ]

        for faq in default_faqs:
            new_faq = FAQ(
                question=faq["question"],
                answer=faq["answer"],
                status=faq["status"],
            )
            db.session.add(new_faq)

        db.session.commit()
        print("FAQ initialized with default data.")

    # Create default users if they do not exist
    if not User.query.filter_by(username="diae").first():
        admin1 = Admin.create_admin(username="diae", password="12345678")
        print(f"SuperAdmin 'diae' created with role: {admin1.role}")

    if not User.query.filter_by(username="meryem").first():
        admin2 = Admin.create_admin(username="meryem", password="12345678")
        print(f"SuperAdmin 'meryem' created with role: {admin2.role}")

    if not User.query.filter_by(username="fatima-zahrae").first():
        admin3 = Admin.create_admin(
            username="fatima-zahrae",
            password="12345678")
        print(f"SuperAdmin 'fatima-zahrae' created with role: {admin3.role}")

    db.session.commit()
    print("Database initialized with default data.")


if __name__ == "__main__":
    from your_app import app

    with app.app_context():
        initialize_database()
