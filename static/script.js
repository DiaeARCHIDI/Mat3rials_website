// A choice that was made is to let in this file all the functions shared by several files 
// in order to avoid repetition in each html 
// otheriwise the function are written in each html 
// And We will add also the long functions in order to keep the html files clear and clean

document.getElementById('profile-btn').addEventListener('click', function() {
    document.querySelector('.profile-menu').classList.toggle('active');
});


// Functions used in view_uploaded_videos.html 

const sortSelect = document.getElementById('sort-videos');
const searchInput = document.getElementById('search-video');
const videoList = document.getElementById('video-list');

sortSelect.addEventListener('change', function() {
  const sortBy = this.value;
  sortVideos(sortBy);
});

searchInput.addEventListener('input', function() {
  const query = this.value.toLowerCase();
  filterVideos(query);
});

function sortVideos(sortBy) {
  const videos = Array.from(videoList.children);

  videos.sort((a, b) => {
    const titleA = a.querySelector('h3').textContent.toLowerCase();
    const titleB = b.querySelector('h3').textContent.toLowerCase();

    const dateA = new Date(
      a.querySelector('p').textContent
        .match(/(\d{2}\/\d{2}\/\d{4} \d{2}:\d{2})/)[0]
        .split('/')
        .reverse()
        .join('-')
    );

    const dateB = new Date(
      b.querySelector('p').textContent
        .match(/(\d{2}\/\d{2}\/\d{4} \d{2}:\d{2})/)[0]
        .split('/')
        .reverse()
        .join('-')
    );

    if (sortBy === 'name_asc') {
      return titleA.localeCompare(titleB);
    } else if (sortBy === 'name_desc') {
      return titleB.localeCompare(titleA);
    } else if (sortBy === 'date_asc') {
      return dateA - dateB;
    } else if (sortBy === 'date_desc') {
      return dateB - dateA;
    }
  });

  videos.forEach(video => videoList.appendChild(video));
}

function filterVideos(query) {
  const videos = Array.from(videoList.children);
  videos.forEach(video => {
    const title = video.querySelector('h3').textContent.toLowerCase();
    if (title.includes(query)) {
      video.style.display = '';
    } else {
      video.style.display = 'none';
    }
  });
}



// Functions used in reconstruction_3D.html 

var scene = new THREE.Scene();
var camera = new THREE.PerspectiveCamera(75, 800 / 600, 0.1, 1000);
var renderer = new THREE.WebGLRenderer();
renderer.setSize(800, 600);
document.getElementById('3d-viewer').appendChild(renderer.domElement);


var isAnimating = true;
var rotationSpeedX = 0.005;
var rotationSpeedY = 0.005;
var rotateX = false;
var rotateY = false;
var points;
var geometry;
var material; 

var isDragging = false;
var previousMousePosition = { x: 0, y: 0 };

renderer.domElement.addEventListener('mousedown', function (event) {
    isDragging = true;
});

renderer.domElement.addEventListener('mouseup', function () {
    isDragging = false;
});

renderer.domElement.addEventListener('mousemove', function (event) {
    if (isDragging) {
        var deltaMove = {
            x: event.offsetX - previousMousePosition.x,
            y: event.offsetY - previousMousePosition.y
        };

        points.rotation.y += deltaMove.x * 0.01;
        points.rotation.x += deltaMove.y * 0.01;
    }

    previousMousePosition = {
        x: event.offsetX,
        y: event.offsetY
    };
});

fetch("/static/points_3d.json")
    .then(response => response.json())
    .then(data => {
        geometry = new THREE.BufferGeometry();
        var vertices = new Float32Array(data.flat());
        geometry.setAttribute('position', new THREE.BufferAttribute(vertices, 3));

        var colors = new Float32Array(data.length * 3);
        for (let i = 0; i < data.length; i++) {
            let z = data[i][2] / 255.0;
            colors[i * 3] = z;
            colors[i * 3 + 1] = 1 - z;
            colors[i * 3 + 2] = 0.5;
        }

        geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));

        material = new THREE.PointsMaterial({
            size: 0.1,
            vertexColors: true,
            sizeAttenuation: true
        });

        points = new THREE.Points(geometry, material);
        scene.add(points);

        camera.position.z = 500;

        function animate() {
            if (isAnimating) {
                points.rotation.x += rotationSpeedX;
                points.rotation.y += rotationSpeedY;
            }
            if (rotateX) points.rotation.x += 0.01;
            if (rotateY) points.rotation.y += 0.01;

            renderer.render(scene, camera);
            requestAnimationFrame(animate);
        }
        animate();

        document.getElementById('rotationSpeedX').addEventListener('input', function () {
            rotationSpeedX = parseFloat(this.value);
        });
        document.getElementById('rotationSpeedY').addEventListener('input', function () {
            rotationSpeedY = parseFloat(this.value);
        });
        document.getElementById('toggleAnimation').addEventListener('click', function () {
            isAnimating = !isAnimating;
        });

        document.getElementById('zoom').addEventListener('input', function () {
            camera.position.z = parseFloat(this.value);
        });
        document.getElementById('pointColor').addEventListener('input', function () {
            material.color.set(this.value);
        });
        document.getElementById('backgroundColor').addEventListener('input', function () {
            scene.background = new THREE.Color(this.value);
        });

        document.getElementById('pointSize').addEventListener('input', function () {
            material.size = parseFloat(this.value);
            material.needsUpdate = true;
            document.getElementById('pointSizeValue').textContent = this.value;
        });

        document.getElementById('rotateX').addEventListener('click', function () {
            rotateX = true;
            rotateY = false;
        });
        document.getElementById('rotateY').addEventListener('click', function () {
            rotateX = false;
            rotateY = true;
        });
        document.getElementById('stopRotation').addEventListener('click', function () {
            rotateX = false;
            rotateY = false;
        });
        document.getElementById('resetView').addEventListener('click', function () {
            camera.position.set(0, 0, 500);
            points.rotation.set(0, 0, 0);
        });
    });
    

document.getElementById('fullscreenBtn').addEventListener('click', function () {
    var viewer = document.getElementById('3d-viewer');
    
    if (viewer.requestFullscreen) {
        viewer.requestFullscreen();
    } else if (viewer.mozRequestFullScreen) {
        viewer.mozRequestFullScreen();
    } else if (viewer.webkitRequestFullscreen) {
        viewer.webkitRequestFullscreen();
    } else if (viewer.msRequestFullscreen) {
        viewer.msRequestFullscreen();
    }
});

document.addEventListener('fullscreenchange', function () {
    var fullscreenBtn = document.getElementById('fullscreenBtn');
    if (document.fullscreenElement) {
        fullscreenBtn.style.display = 'none';
    } else {
        fullscreenBtn.style.display = 'block';
    }
});


document.addEventListener('webkitfullscreenchange', function () {
    var fullscreenBtn = document.getElementById('fullscreenBtn');
    if (document.webkitFullscreenElement) {
        fullscreenBtn.style.display = 'none';
    } else {
        fullscreenBtn.style.display = 'block';
    }
});

document.addEventListener('mozfullscreenchange', function () {
    var fullscreenBtn = document.getElementById('fullscreenBtn');
    if (document.mozFullScreen) {
        fullscreenBtn.style.display = 'none';
    } else {
        fullscreenBtn.style.display = 'block';
    }
});

document.addEventListener('MSFullscreenChange', function () {
    var fullscreenBtn = document.getElementById('fullscreenBtn');
    if (document.msFullscreenElement) {
        fullscreenBtn.style.display = 'none';
    } else {
        fullscreenBtn.style.display = 'block';
    }
});


// Functions used in upload.html 

let hasErrors = false;

function playSound() {
  document.getElementById('upload-sound').play();
}

function showProgressBar() {
  document.getElementById('progress-container').style.display = 'block';
  var progressBar = document.getElementById('progress-bar');
  var progress = 0;
  var interval = setInterval(function () {
    progress += 10;
    progressBar.value = progress;
    if (progress >= 100) {
      clearInterval(interval);
      progressBar.style.backgroundColor = 'green';
    }
  }, 1000);
}

document.getElementById('video').addEventListener('change', async function (event) {
  const file = event.target.files[0];
  const uploadButton = document.getElementById('upload-btn');
  const videoError = document.getElementById('video-error');
  const titleError = document.getElementById('title-error');
  uploadButton.disabled = true;
  videoError.textContent = "";
  titleError.textContent = "";
  hasErrors = false;

  if (!file) return;

  if (file.type !== 'video/mp4') {
    videoError.textContent = 'Veuillez télécharger une vidéo au format MP4.';
    hasErrors = true;
  }

  const videoElement = document.createElement('video');
  videoElement.src = URL.createObjectURL(file);

  videoElement.onloadedmetadata = async function () {
    const duration = videoElement.duration;

    if (duration > 180) {
      videoError.textContent = 'La vidéo doit être inférieure à 2 minutes.';
      hasErrors = true;
    }

    // The verification of the blurry of the video is based on the Laplacian method
    // by applying the Laplacian operator, which highlights edges in a video frame. 
    // The variance of the Laplacian is then computed, if it falls below a threshold, the frame is classified as blurry.
     
    const isBlurry = await checkBlur(videoElement);
    if (isBlurry) {
      videoError.textContent = 'La vidéo semble floue. Veuillez télécharger une vidéo plus claire.';
      hasErrors = true;
    }
    uploadButton.disabled = hasErrors;
  };
});

function checkBlur(videoElement) {
  return new Promise((resolve, reject) => {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('2d');

    videoElement.currentTime = 0;

    videoElement.onseeked = function () {
      canvas.width = videoElement.videoWidth;
      canvas.height = videoElement.videoHeight;

      context.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
      const imageData = context.getImageData(0, 0, canvas.width, canvas.height);
      const gray = convertToGrayscale(imageData.data, canvas.width, canvas.height);

      const laplacian = applyLaplacian(gray, canvas.width, canvas.height);
      const variance = calculateVariance(laplacian);

      const threshold = 20;
      resolve(variance < threshold);
    };

    videoElement.onerror = function () {
      reject("Erreur lors de la lecture de la vidéo.");
    };
  });
}

function convertToGrayscale(pixels, width, height) {
  const gray = new Float32Array(width * height);
  for (let i = 0; i < pixels.length; i += 4) {
    const r = pixels[i];
    const g = pixels[i + 1];
    const b = pixels[i + 2];
    gray[i / 4] = 0.299 * r + 0.587 * g + 0.114 * b;
  }
  return gray;
}

function applyLaplacian(gray, width, height) {
  const kernel = [0, -1, 0, -1, 4, -1, 0, -1, 0];
  const result = new Float32Array(gray.length);

  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      let sum = 0;
      for (let ky = -1; ky <= 1; ky++) {
        for (let kx = -1; kx <= 1; kx++) {
          const pixel = gray[(y + ky) * width + (x + kx)];
          const weight = kernel[(ky + 1) * 3 + (kx + 1)];
          sum += pixel * weight;
        }
      }
      result[y * width + x] = sum;
    }
  }
  return result;
}

function calculateVariance(data) {
  const mean = data.reduce((acc, val) => acc + val, 0) / data.length;
  return data.reduce((acc, val) => acc + (val - mean) ** 2, 0) / data.length;
}