from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import relationship, Mapped, mapped_column, declared_attr
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Float,
    UniqueConstraint,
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
    pass


db = SQLAlchemy(model_class=Base)


# Modèles de la base de données
class User(UserMixin, db.Model):
    __tablename__ = "Users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    cell: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False, default="user")

    # Définition des relations
    videos: Mapped[list["Video"]] = relationship(
        "Video", back_populates="author", lazy="select"
    )

    __mapper_args__ = {
        "polymorphic_identity": "user",  # Identifiant polymorphique pour la classe de base
        "polymorphic_on": "type",  # Indique la colonne qui définit le type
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
        )  # Utilisation de UUID pour générer un identifiant unique

    @staticmethod
    def create_user(username, password):
        """Créer un utilisateur avec un mot de passe haché et une cellule générée automatiquement."""
        cell = (
            User.generate_cell()
        )  # Appeler la méthode generate_cell pour générer un numéro unique

        # Créer un nouvel utilisateur
        new_user = User(username=username, type="user")
        new_user.set_password(
            password, cell
        )  # Utiliser la méthode set_password pour hacher le mot de passe et associer la cellule

        db.session.add(new_user)
        db.session.commit()
        return new_user


class Admin(User):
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
        "polymorphic_identity": "admin",  # Identifiant polymorphique pour les administrateurs
    }

    # Méthode pour créer un SuperAdmin
    @staticmethod
    def create_admin(username, password):
        cell = User.generate_cell()

        # Créer l'objet Admin associé à cet utilisateur
        admin = Admin(role="SuperAdmin", username=username, type="admin")
        admin.set_password(password, cell)
        db.session.add(admin)
        db.session.commit()
        return admin


class Video(db.Model):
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
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=True)

    compositions: Mapped["Composition"] = relationship(
        "Composition", back_populates="material", lazy="select"
    )


class Composition(db.Model):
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
        # Créer une chaîne unique basée sur la vidéo et les paramètres pour garantir une composition déterministe
        unique_string = f"{video.id}_{parameters.id}_{parameters.isolant}_{parameters.isolation_acoustique}_{parameters.texture}_{parameters.couleur}"

        # Générer un hash à partir de cette chaîne unique pour garantir une graine unique
        random.seed(hashlib.sha256(unique_string.encode()).hexdigest())

        # Appliquer un facteur de base pour les paramètres
        factor = 1
        if parameters.epaisseur:
            factor += parameters.epaisseur * 0.1
        if parameters.isolant != "aucun":
            factor += 0.2
        if parameters.isolation_acoustique != "faible":
            factor += 0.15
        if parameters.texture != "lisse":
            factor += 0.1
        if parameters.couleur != "aucune":
            factor += 0.05

        materials = Material.query.all()

        # Générer les quantités des matériaux
        quantities = []
        for _ in materials:
            quantity = (
                random.randint(10, 100) * factor
            )  # Appliquer le facteur et l'aléatoire
            quantities.append(quantity)

        total = sum(quantities)
        normalized_quantities = [round(q / total * 100, 2) for q in quantities]

        compositions = []
        for material, quantity in zip(materials, normalized_quantities):
            # Vérifier si la composition existe déjà pour cette vidéo et ces paramètres
            existing_composition = Composition.query.filter_by(
                video_id=video.id, parameters_id=parameters.id, material_id=material.id
            ).first()
            if existing_composition:
                continue  # Si la composition existe déjà, on passe à la suivante

            # Créer une nouvelle composition
            composition = Composition(
                video_id=video.id,
                material_id=material.id,
                quantity=quantity,
                parameters_id=parameters.id,
            )
            # Ajouter l'objet à la session
            db.session.add(composition)
            compositions.append(composition)

        # Valider les changements dans la base de données
        db.session.commit()

        return compositions


class Parameters(db.Model):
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
