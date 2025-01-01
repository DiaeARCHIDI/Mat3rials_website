###
import cv2
import numpy as np
import open3d as o3d

# Charger l'image
image_path = "C:\\Users\\merye\\Downloads\\frames_output\\frame_63.png"
image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

# Redimensionner pour réduire la complexité (optionnel)
image = cv2.resize(image, (256, 256))

# Générer les coordonnées 3D (X, Y, Z)
h, w = image.shape
x, y = np.meshgrid(np.arange(w), np.arange(h))
z = image.astype(float)  # Utiliser l'intensité pour la profondeur

# Créer un nuage de points
points = np.stack((x.flatten(), y.flatten(), z.flatten()), axis=-1)

# Convertir en nuage de points Open3D
pcd = o3d.geometry.PointCloud()
pcd.points = o3d.utility.Vector3dVector(points)

# Afficher le nuage de points
o3d.visualization.draw_geometries([pcd], window_name="Objet 3D")

###
