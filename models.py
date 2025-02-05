from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy import (
    Integer,
    String,
    DateTime,
    ForeignKey,
)
from flask_login import UserMixin
import hashlib
import os
import cv2
import random
import uuid
from datetime import datetime


# Initialisation de SQLAlchemy
class Base(DeclarativeBase):
    """
    Classe de base pour toutes les entités de la base de données.
    """
    pass


db = SQLAlchemy(model_class=Base)


# Modèles de la base de données
class User(UserMixin, db.Model):
    """
    Modèle représentant un utilisateur dans la base de données.

    Attributs :
        - id : Identifiant unique de l'utilisateur (clé primaire).
        - username : Nom d'utilisateur unique.
        - password_hash : Mot de passe haché.
        - cell : Identifiant unique de l'utilisateur généré.
        - type : Type de l'utilisateur (par défaut "user").
        - avis : Champ pour stocker l'avis de l'utilisateur (niveau de satisfaction).

    Relations :
        - videos : Liste des vidéos associées à cet utilisateur (relation avec la table Video).

    Méthodes :
        - hash_password(password, cell) : Hache le mot de passe avec l'identifiant de cellule.
        - set_password(password, cell) : Définit le mot de passe et l'identifiant de cellule de l'utilisateur.
        - check_password(password, cell) : Vérifie si le mot de passe et la cellule sont valides.
        - generate_cell() : Génère un identifiant unique pour l'utilisateur.
        - create_user(username, password) : Crée un nouvel utilisateur avec un mot de passe haché et une cellule unique.
    """

    __tablename__ = "Users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    cell: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False, default="user")
    avis: Mapped[str] = mapped_column(String(50), nullable=True)

    # Définition des relations
    videos: Mapped[list["Video"]] = relationship(
        "Video", back_populates="author", lazy="select"
    )

    __mapper_args__ = {
        "polymorphic_identity": "user",
        "polymorphic_on": "type",
    }

    @staticmethod
    def hash_password(password, cell):
        combined_string = password + cell
        return hashlib.sha256(combined_string.encode()).hexdigest()

    def set_password(self, password, cell):
        self.password_hash = self.hash_password(password, cell)
        self.cell = cell

    def check_password(self, password, cell):
        return self.password_hash == self.hash_password(password, cell)

    @staticmethod
    def generate_cell():
        """Génère un identifiant unique pour l'utilisateur (cell)"""
        return str(
            uuid.uuid4()
        )

    @staticmethod
    def create_user(username, password):
        """Créer un utilisateur avec un mot de passe haché et une cellule générée automatiquement."""
        cell = (
            User.generate_cell()
        )
        new_user = User(username=username, type="user")
        new_user.set_password(
            password, cell
        )
        db.session.add(new_user)
        db.session.commit()
        return new_user


class Admin(User):
    """
    Modèle représentant un administrateur, hérite de la classe User.

    Attributs :
        - id : Identifiant unique de l'administrateur (clé primaire, clé étrangère vers la table Users).
        - role : Rôle de l'administrateur (par défaut "SuperAdmin").
        - created_at : Date et heure de création de l'administrateur.

    Méthodes :
        - create_admin(username, password) : Crée un SuperAdmin avec un mot de passe haché et une cellule unique.
    """

    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Users.id"), primary_key=True
    )  # Clé étrangère vers User
    role: Mapped[str] = mapped_column(
        String(50), nullable=False, default="SuperAdmin"
    )  # Rôle unique : SuperAdmin
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    __mapper_args__ = {
        "polymorphic_identity": "admin",
    }

    @staticmethod
    def create_admin(username, password):
        cell = User.generate_cell()
        admin = Admin(role="SuperAdmin", username=username, type="admin")
        admin.set_password(password, cell)
        db.session.add(admin)
        db.session.commit()
        return admin


class Video(db.Model):
    """
    Modèle représentant une vidéo téléchargée par un utilisateur.

    Attributs :
        - id : Identifiant unique de la vidéo (clé primaire).
        - title : Titre de la vidéo (unique par utilisateur).
        - filepath : Chemin du fichier vidéo.
        - filename : Nom du fichier vidéo.
        - video_hash : Hash SHA-256 de la vidéo pour l'identification unique.
        - uploaded_at : Date et heure de téléchargement de la vidéo.

    Relations :
        - author : Relation avec la classe User, représentant l'auteur de la vidéo.
        - compositions : Relation avec la classe Composition, représentant les compositions calculées pour la vidéo.
        - parameters : Relation avec la classe Parameters, représentant les paramètres associés à la vidéo.

    Contraintes :
        - `unique_title_per_user` : Assure l'unicité du titre de la vidéo pour chaque utilisateur.
        - `unique_video_per_user` : Assure l'unicité du hash vidéo pour chaque utilisateur.

    Méthodes :
        - generate_video_hash() : Génère un hash SHA-256 unique pour la vidéo basée sur son contenu.
        - extract_frames(output_folder, frame_interval=30) : Extrait des images de la vidéo à des intervalles spécifiés et les enregistre dans un dossier donné.
    """

    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    filepath: Mapped[str] = mapped_column(String(500), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    video_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # SHA-256 hash
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow()
    )

    # Relation avec User
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Users.id"), nullable=False
    )
    author: Mapped["User"] = relationship("User", back_populates="videos")

    compositions: Mapped["Composition"] = relationship(
        "Composition", back_populates="video", lazy="select"
    )
    parameters: Mapped["Parameters"] = relationship(
        "Parameters",
        back_populates="video",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        db.UniqueConstraint("title", "user_id", name="unique_title_per_user"),
        db.UniqueConstraint("video_hash", "user_id", name="unique_video_per_user"),
    )

    def generate_video_hash(self):
        hasher = hashlib.sha256()
        with open(self.filepath, "rb") as video_file:
            while chunk := video_file.read(8192):
                hasher.update(chunk)
        self.video_hash = hasher.hexdigest()
        return self.video_hash

    def extract_frames(self, output_folder, frame_interval=30):
        os.makedirs(output_folder, exist_ok=True)
        cap = cv2.VideoCapture(self.filepath)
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


class Material(db.Model):
    """
    Modèle représentant un matériau utilisé dans les compositions.

    Attributs :
        - id : Identifiant unique du matériau (clé primaire).
        - name : Nom du matériau (unique).
        - description : Description facultative du matériau.

    Relations :
        - compositions : Relation avec la classe Composition, représentant les compositions associées à ce matériau.

    Contraintes :
        - Le nom du matériau est unique dans la table.

    Cette classe permet de gérer différents matériaux qui peuvent être utilisés dans des compositions.
    """

    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=True)

    compositions: Mapped["Composition"] = relationship(
        "Composition", back_populates="material", lazy="select"
    )


class Composition(db.Model):
    """
    Modèle représentant une composition de matériaux pour une vidéo.

    Attributs :
        - id : Identifiant unique de la composition (clé primaire).
        - video_id : Référence à l'identifiant de la vidéo associée.
        - material_id : Référence à l'identifiant du matériau utilisé dans la composition.
        - quantity : Quantité de matériau utilisé dans la composition.
        - parameters_id : Référence à l'identifiant des paramètres utilisés pour la composition.

    Relations :
        - video : Relation avec la classe Video, représentant la vidéo associée à cette composition.
        - material : Relation avec la classe Material, représentant le matériau utilisé dans la composition.
        - parameters : Relation avec la classe Parameters, représentant les paramètres utilisés pour la composition.

    Méthode statique :
        - generate_compositions(video, parameters) : Génère une composition de matériaux pour une vidéo donnée
          en fonction des paramètres spécifiés, en calculant la quantité de chaque matériau et en sauvegardant
          les compositions uniques dans la base de données.
    """

    __tablename__ = "compositions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    video_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("videos.id"), nullable=False
    )
    material_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("materials.id"), nullable=False
    )
    quantity: Mapped[float] = mapped_column(db.Float, nullable=False)
    parameters_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("parameters.id"), nullable=False
    )

    video: Mapped["Video"] = relationship("Video", back_populates="compositions")
    material: Mapped["Material"] = relationship(
        "Material", back_populates="compositions"
    )
    parameters: Mapped["Parameters"] = relationship(
        "Parameters", back_populates="compositions"
    )

    @staticmethod
    def generate_compositions(video, parameters):
        """
        Génère une composition de matériaux en fonction des paramètres spécifiés.
        """
    # Créer une graine déterministe basée sur les paramètres
        unique_string = f"{video.id}{parameters.id}{parameters.isolant}{parameters.isolation_acoustique}{parameters.texture}_{parameters.couleur}"
        random.seed(hashlib.sha256(unique_string.encode()).hexdigest())

    # Poids des paramètres influençant la composition
        param_weights = {
            "epaisseur": 0.4,  # Influence majeure
            "isolant": 0.3,    # Influence modérée
            "isolation_acoustique": 0.15,  # Influence modérée-faible
            "texture": 0.1,    # Influence faible
            "couleur": 0.05,   # Influence mineure
        }

    # Normalisation des valeurs des paramètres
        epaisseur_score = min(max(parameters.epaisseur / 100, 0), 1)  # Normalisé entre 0 et 1
        isolant_score = 1 if parameters.isolant != "aucun" else 0
        acoustique_score = {"faible": 0.2, "moyenne": 0.6, "élevée": 1}.get(
            parameters.isolation_acoustique, 0
        )
        texture_score = 0.8 if parameters.texture != "lisse" else 0.2
        couleur_score = 0.7 if parameters.couleur != "aucune" else 0.3

    # Calcul de l'impact total
        total_score = (
            param_weights["epaisseur"] * epaisseur_score
            + param_weights["isolant"] * isolant_score
            + param_weights["isolation_acoustique"] * acoustique_score
            + param_weights["texture"] * texture_score
            + param_weights["couleur"] * couleur_score
        )

    # Récupération des matériaux
        materials = Material.query.all()
        base_quantities = [random.uniform(0.8, 1.2) for _ in materials]

    # Ajuster les quantités en fonction du score total
        adjusted_quantities = [
            round(base * (1 + total_score), 2) for base in base_quantities
        ]

    # Normaliser les quantités pour que la somme fasse 100%
        total = sum(adjusted_quantities)
        normalized_quantities = [round(q / total * 100, 2) for q in adjusted_quantities]

    # Créer ou mettre à jour les compositions
        compositions = []
        for material, quantity in zip(materials, normalized_quantities):
            existing_composition = Composition.query.filter_by(
                video_id=video.id, parameters_id=parameters.id, material_id=material.id
            ).first()
            if existing_composition:
                existing_composition.quantity = quantity
            else:
                composition = Composition(
                    video_id=video.id,
                    material_id=material.id,
                    quantity=quantity,
                    parameters_id=parameters.id,
                )
                db.session.add(composition)
                compositions.append(composition)

        db.session.commit()

        return compositions


class Parameters(db.Model):
    """
    Modèle représentant les paramètres associés à une vidéo.

    Attributs :
        - id : Identifiant unique des paramètres (clé primaire).
        - epaisseur : Épaisseur du matériau (optionnel).
        - isolant : Type d'isolant utilisé (optionnel).
        - isolation_acoustique : Niveau d'isolation acoustique (optionnel).
        - texture : Type de texture du matériau (optionnel).
        - couleur : Couleur du matériau (optionnel).
        - created_at : Date et heure de création des paramètres.
        - video_id : Référence à l'identifiant de la vidéo associée.

    Relations :
        - video : Relation avec la classe Video, représentant la vidéo associée à ces paramètres.
        - compositions : Relation avec la classe Composition, représentant les compositions utilisant ces paramètres.
    """

    __tablename__ = "parameters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    epaisseur: Mapped[int] = mapped_column(Integer, nullable=True)
    isolant: Mapped[str] = mapped_column(String(50), nullable=True)
    isolation_acoustique: Mapped[str] = mapped_column(String(50), nullable=True)
    texture: Mapped[str] = mapped_column(String(50), nullable=True)
    couleur: Mapped[str] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    video_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("videos.id"), nullable=False
    )
    video: Mapped["Video"] = relationship("Video", back_populates="parameters")

    compositions: Mapped["Composition"] = relationship(
        "Composition", back_populates="parameters"
    )



class UserQuestion(db.Model):
    """
    Model representing an unanswered user question.

    Attributes:
    id (int): Unique identifier of the question (primary key).
    question (str): Content of the user's question.
    status (str): Status of the question (pending or approved).
    user_id (int): Identifier of the user who asked the question.
    created_at (datetime): Date and time of the question.
    """
    
    __tablename__ = "user_questions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("Users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", backref="questions")


class FAQ(db.Model):
    """
    Model representing a question-answer in the FAQ.

    Attributes:
    id (int): Unique identifier of the question-answer (primary key).
    question (str): Question asked by a user.
    answer (str): Answer provided by an admin.
    created_at (datetime): Date and time of addition to the FAQ.
    """
    
    __tablename__ = "faq"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question: Mapped[str] = mapped_column(String(255), nullable=False)
    answer: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
