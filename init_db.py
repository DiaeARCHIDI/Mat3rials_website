def initialize_database():
    from main import db, User, Admin, Video, Material, Composition
    # Create all tables
    db.create_all()

    # Create default users if they don't exist
    if not User.query.filter_by(username='diae').first():
        admin1 = User(username='diae', password='12345678')
        db.session.add(admin1)
        db.session.commit()
        admin1_role = Admin(user_id=admin1.id, role='SuperAdmin')
        db.session.add(admin1_role)

    if not User.query.filter_by(username='meryem').first():
        admin2 = User(username='meryem', password='12345678')
        db.session.add(admin2)
        db.session.commit()
        admin2_role = Admin(user_id=admin2.id, role='SuperAdmin')
        db.session.add(admin2_role)

    if not User.query.filter_by(username='fatima-zahrae').first():
        admin3 = User(username='fatima-zahrae', password='12345678')
        db.session.add(admin3)
        db.session.commit()
        admin3_role = Admin(user_id=admin3.id, role='SuperAdmin')
        db.session.add(admin3_role)

    db.session.commit()
    print("Database initialized with default data.")

if __name__ == "__main__":
    from your_app import app
    with app.app_context():
        initialize_database()
