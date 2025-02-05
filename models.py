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


# SQLAlchemy Initialization
class Base(DeclarativeBase):
    """
    Base class for all database entities.
    """

    pass


db = SQLAlchemy(model_class=Base)


# Database Models
class User(UserMixin, db.Model):
    """
    Model representing a user in the database.

    Attributes:
        - id: Unique identifier for the user (primary key).
        - username: Unique username.
        - password_hash: Hashed password.
        - cell: Unique identifier generated for the user.
        - type: User type (default "user").
        - user_review: Field to store user feedback (satisfaction level).

    Relationships:
        - videos: List of videos associated with this user (relation with the Video table).

    Methods:
        - hash_password(password, cell): Hashes the password using the cell identifier.
        - set_password(password, cell): Sets the user's password and cell identifier.
        - check_password(password, cell): Verifies if the password and cell are valid.
        - generate_cell(): Generates a unique identifier for the user.
        - create_user(username, password): Creates a new user with a hashed password and unique cell.
    """

    __tablename__ = "Users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    cell: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False, default="user")
    user_review: Mapped[int] = mapped_column(Integer, nullable=True)

    # Define relationships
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
        """Generates a unique identifier for the user (cell)."""
        return str(uuid.uuid4())

    @staticmethod
    def create_user(username, password):
        """Creates a user with a hashed password and automatically generated cell."""
        cell = User.generate_cell()
        new_user = User(username=username, type="user")
        new_user.set_password(password, cell)
        db.session.add(new_user)
        db.session.commit()
        return new_user


class Admin(User):
    """
    Model representing an administrator, inheriting from the User class.

    Attributes:
        - id: Unique identifier for the administrator (primary key, foreign key to the Users table).
        - role: Administrator role (default "SuperAdmin").
        - created_at: Date and time of administrator creation.

    Methods:
        - create_admin(username, password): Creates a SuperAdmin with a hashed password and unique cell.
    """

    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Users.id"), primary_key=True
    )  # Foreign key to User
    role: Mapped[str] = mapped_column(
        String(50), nullable=False, default="SuperAdmin"
    )  # Unique role: SuperAdmin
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
    Model representing a video uploaded by a user.

    Attributes:
        - id: Unique identifier for the video (primary key).
        - title: Video title (unique per user).
        - filepath: Path to the video file.
        - filename: Name of the video file.
        - video_hash: SHA-256 hash of the video for unique identification.
        - uploaded_at: Date and time of video upload.

    Relationships:
        - author: Relation with the User class, representing the author of the video.
        - compositions: Relation with the Composition class, representing compositions calculated for the video.
        - parameters: Relation with the Parameters class, representing parameters associated with the video.

    Constraints:
        - `unique_title_per_user`: Ensures title uniqueness for each user.
        - `unique_video_per_user`: Ensures video hash uniqueness for each user.

    Methods:
        - generate_video_hash(): Generates a unique SHA-256 hash for the video based on its content.
        - extract_frames(output_folder, frame_interval=30): Extracts images from the video at specified intervals and saves them to a given folder.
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

    # Relationship with User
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
    Model representing a material used in compositions.

    Attributes:
        - id: Unique identifier of the material (primary key).
        - name: Name of the material (unique).
        - description: Optional description of the material.

    Relationships:
        - compositions: Relationship with the Composition class, representing compositions associated with this material.

    Constraints:
        - The name of the material must be unique in the table.

    This class manages different materials that can be used in compositions.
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
    Model representing a material composition for a video.

    Attributes:
        - id: Unique identifier of the composition (primary key).
        - video_id: Reference to the associated video's identifier.
        - material_id: Reference to the identifier of the material used in the composition.
        - quantity: Quantity of material used in the composition.
        - parameters_id: Reference to the identifier of the parameters used for the composition.

    Relationships:
        - video: Relationship with the Video class, representing the video associated with this composition.
        - material: Relationship with the Material class, representing the material used in the composition.
        - parameters: Relationship with the Parameters class, representing the parameters used in the composition.

    Static Method:
        - generate_compositions(video, parameters): Generates a material composition for a given video
          based on the specified parameters, calculating the quantity of each material and saving
          unique compositions in the database.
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
        Generates a material composition based on the specified parameters.
        """
        # Create a deterministic seed based on parameters
        unique_string = f"{video.id}{parameters.id}{parameters.insulation}{parameters.acoustic_insulation}{parameters.texture}_{parameters.color}"
        random.seed(hashlib.sha256(unique_string.encode()).hexdigest())

        # Weights of parameters influencing the composition
        param_weights = {
            "thickness": 0.4,  # Major influence
            "insulation": 0.3,  # Moderate influence
            "acoustic_insulation": 0.15,  # Low-moderate influence
            "texture": 0.1,  # Low influence
            "color": 0.05,  # Minor influence
        }

        # Normalize parameter values
        thickness_score = min(
            max(parameters.thickness / 100, 0), 1
        )  # Normalized between 0 and 1
        insulation_score = 1 if parameters.insulation != "none" else 0
        acoustic_score = {"low": 0.2, "medium": 0.6, "high": 1}.get(
            parameters.acoustic_insulation, 0
        )
        texture_score = 0.8 if parameters.texture != "smooth" else 0.2
        color_score = 0.7 if parameters.color != "none" else 0.3

        # Compute total impact score
        total_score = (
            param_weights["thickness"] * thickness_score
            + param_weights["insulation"] * insulation_score
            + param_weights["acoustic_insulation"] * acoustic_score
            + param_weights["texture"] * texture_score
            + param_weights["color"] * color_score
        )

        # Retrieve materials
        materials = Material.query.all()
        base_quantities = [random.uniform(0.8, 1.2) for _ in materials]

        # Adjust quantities based on total score
        adjusted_quantities = [
            round(base * (1 + total_score), 2) for base in base_quantities
        ]

        # Normalize quantities so their sum is 100%
        total = sum(adjusted_quantities)
        normalized_quantities = [round(q / total * 100, 2) for q in adjusted_quantities]

        # Create or update compositions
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
    Model representing the parameters associated with a video.

    Attributes:
        - id: Unique identifier for the parameters (primary key).
        - thickness: Material thickness (optional).
        - insulation: Type of insulation used (optional).
        - acoustic_insulation: Level of acoustic insulation (optional).
        - texture: Type of material texture (optional).
        - color: Material color (optional).
        - created_at: Date and time when the parameters were created.
        - video_id: Reference to the associated video's identifier.

    Relationships:
        - video: Relationship with the Video class, representing the video associated with these parameters.
        - compositions: Relationship with the Composition class, representing compositions using these parameters.
    """

    __tablename__ = "parameters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    thickness: Mapped[int] = mapped_column(Integer, nullable=True)
    insulation: Mapped[str] = mapped_column(String(50), nullable=True)
    acoustic_insulation: Mapped[str] = mapped_column(String(50), nullable=True)
    texture: Mapped[str] = mapped_column(String(50), nullable=True)
    color: Mapped[str] = mapped_column(String(50), nullable=True)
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
