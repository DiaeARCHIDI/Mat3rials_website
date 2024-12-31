import cv2
import numpy as np
import open3d as o3d

# Charger l'image couleur
image_path = "C:\\Users\\merye\\Downloads\\frames_output\\frame_63.png"
image = cv2.imread(image_path)
image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)  # Convertir en RGB pour Open3D

# Redimensionner pour réduire la complexité (optionnel)
image = cv2.resize(image, (256, 256))

# Générer les coordonnées 3D (X, Y, Z)
h, w, _ = image.shape
x, y = np.meshgrid(np.arange(w), np.arange(h))
z = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(
    float
)  # Profondeur à partir des niveaux de gris

# Normaliser Z pour qu'il ne soit pas trop grand
z = z / 255.0 * 10  # Ajuster l'échelle de profondeur

# Créer un nuage de points avec couleur
points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)
colors = image.reshape(-1, 3) / 255.0  # Normaliser les couleurs entre 0 et 1

# Convertir en nuage de points Open3D
pcd = o3d.geometry.PointCloud()
pcd.points = o3d.utility.Vector3dVector(points)
pcd.colors = o3d.utility.Vector3dVector(colors)

# Afficher le nuage de points avec couleur
o3d.visualization.draw_geometries([pcd], window_name="Objet 3D avec Couleurs")
