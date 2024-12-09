// Sélection du bouton et ajout d'un événement de clic
document.getElementById('myButton').addEventListener('click', function() {
    document.getElementById('message').textContent = "Merci d'avoir cliqué !";
});

document.getElementById('reconstruction_form').addEventListener('submit', function(e) {
    e.preventDefault(); // Empêche le rechargement de la page
    
    var formData = new FormData(this); // Récupère les données du formulaire
    
    fetch('/reconstruction_3d', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Afficher un message de succès ou rediriger
            alert("Reconstruction 3D générée avec succès.");
            window.location.href = data.redirect_url;
        } else {
            // Afficher un message d'erreur
            alert("Erreur : " + data.error_message);
        }
    })
    .catch(error => console.error('Error:', error));
});

// S'assurer que le fichier PLYLoader est chargé
if (typeof THREE.PLYLoader === 'undefined') {
    alert('Le PLYLoader n\'est pas chargé correctement.');
}

function init3DVisualization(outputPath) {
    // Créer la scène, la caméra et le rendu Three.js
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
    const renderer = new THREE.WebGLRenderer();
    renderer.setSize(window.innerWidth, window.innerHeight);
    document.getElementById('viewer').appendChild(renderer.domElement);

    // Charger le fichier PLY
    const loader = new THREE.PLYLoader();
    loader.load(outputPath, function (geometry) {
        const material = new THREE.PointsMaterial({ color: 0xffffff, size: 0.05 });
        const points = new THREE.Points(geometry, material);
        scene.add(points);

        // Positionner la caméra
        camera.position.z = 5;

        // Fonction d'animation
        function animate() {
            requestAnimationFrame(animate);
            points.rotation.x += 0.01;
            points.rotation.y += 0.01;
            renderer.render(scene, camera);
        }
        animate();
    });
}

// Vérifier l'existence du fichier PLY et lancer l'initialisation si valide
const outputPath = "{{ output_path }}"; // Valeur obtenue dans le template HTML
if (outputPath) {
    init3DVisualization(outputPath);
} else {
    document.getElementById('visualisation').innerHTML = "<p>Le fichier PLY n'est pas accessible ou n'a pas été généré correctement. Veuillez réessayer.</p>";
}

// Adapter la taille de la fenêtre à la taille du rendu
window.addEventListener('resize', () => {
    const renderer = new THREE.WebGLRenderer();
    renderer.setSize(window.innerWidth, window.innerHeight);
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
});



// Partie du Carroussel d'images 
// Fonction pour faire défiler les images à gauche
function slideLeft() {
    const carouselContainer = document.querySelector('.carousel-container');
    carouselContainer.scrollBy({ left: -window.innerWidth, behavior: 'smooth' });
  }
  
  // Fonction pour faire défiler les images à droite
  function slideRight() {
    const carouselContainer = document.querySelector('.carousel-container');
    carouselContainer.scrollBy({ left: window.innerWidth, behavior: 'smooth' });
  }
  
  // Attacher les événements aux flèches
  document.querySelector('.carousel-arrow-left').addEventListener('click', slideLeft);
  document.querySelector('.carousel-arrow-right').addEventListener('click', slideRight);
  
