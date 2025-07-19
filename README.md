# 🎾 Padel Match Analyzer

Este repositorio contiene una herramienta completa para analizar partidos de pádel a partir de video. Usa modelos YOLO para detectar y hacer tracking de jugadores y pelota, proyecta los datos sobre una cancha reducida (`MiniCourt`) y permite calcular métricas avanzadas como velocidad, distancia y tiempos de golpeo.

---

## 📦 Estructura del Proyecto

```
.
├── ball_tracker.py
├── player_tracker.py
├── minicourt.py
├── match_visualizer.py
├── match_analyzer.py
├── constants.py
├── utils/
│   └── conversions.py
├── data/
│   └── annotations.json
├── models/
│   ├── yolo_players.pt
│   └── yolo_ball.pt
└── README.md
```

---

## ⚙️ Requisitos

Instala las dependencias necesarias desde el archivo `requirements.txt`:

```bash
pip install -r requirements.txt
```

### requirements.txt

```txt
ultralytics==8.0.237
opencv-python==4.9.0.80
numpy==1.26.4
pandas==2.2.2
scipy==1.13.1
tqdm==4.66.4
```

---

## 🚀 Uso

### 1. Detección y Tracking

```python
from player_tracker import PlayerTracker
from ball_tracker import BallTracker

player_tracker = PlayerTracker(model_path="models/yolo_players.pt", court_annotations=annotations)
players = player_tracker.detect_frames(video_frames)

ball_tracker = BallTracker(model_path="models/yolo_ball.pt", court_annotations=annotations, minicourt=None)
balls = ball_tracker.detect_frames(video_frames, players)
```

### 2. Proyección en MiniCourt

```python
from minicourt import MiniCourt

minicourt = MiniCourt(frame=video_frames[0], court_annotations=annotations, player_detections=players, ball_detections=balls)
metadata = minicourt.get_projected_metadata()
```

### 3. Visualización

```python
from match_visualizer import MatchVisualizer

visualizer = MatchVisualizer(player_detections=players, ball_detections=balls, minicourt_metadata=metadata, court_annotations=annotations)
annotated_frames = visualizer.draw_annotations(video_frames, frame_idx=100)
```

---

## 📊 Métricas Calculadas

- Velocidad de jugadores y pelota
- Aceleración instantánea
- Tiempo desde último golpeo
- Distancia recorrida
- Zona de impacto del golpe
- Posiciones proyectadas sobre la cancha

---

## 🧠 Tecnologías

- YOLOv8 (`ultralytics`)
- OpenCV
- NumPy, Pandas
- Homografía y perspectiva (cv2.findHomography)

---

## 📝 Notas

- Los puntos de la cancha deben estar anotados en `court_corners` dentro del archivo de anotaciones.
- El `MiniCourt` proyecta jugadores/pelota desde el plano real al dibujo reducido usando una matriz de homografía.

---

## 📌 TODO

- Añadir clasificación automática de eventos (smash, bandeja, volea)
- Integrar audio y detección de golpeo por sonido
- Calcular zonas de calor por jugador

---

## © Autor

Jorge García – 2025  
