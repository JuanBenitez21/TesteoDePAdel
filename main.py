import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np
import os
import sys
import json
print("Current working directory:", os.getcwd())

from utils import (read_video, 
                   save_video,
                   )
from src.trackers import PlayerTracker, BallTracker, ManualCourtAnnotator
from src.mini_court import MiniCourt
from src.match_tools import MatchVisualizer
from src.match_tools import MatchAnalyzer


# Read video frames from a file
input_video_path = "data/raw/videos/Padel_3_short2.mp4"
video_frames, total_frames, fps, duration = read_video(input_video_path)
court_annotations_file = "data/raw/annotations/Padel_annotations_3.json"
metadata_file = "data/raw/metadata/metadata_export_3_short.json"
flag_visualization = False

if not os.path.exists(court_annotations_file):
    cap = cv2.VideoCapture(input_video_path)
    ret, frame = cap.read()  # Extrae el primer frame
    cap.release()

    # Guarda ese frame como imagen para editarla
    cv2.imwrite('frame_referencia.jpg', frame)
    annotator = ManualCourtAnnotator("frame_referencia.jpg", tolerance=0.01)

    # Si quieres anotar manualmente
    annotator.annotate()

    # Guardar anotaciones normalizadas
    annotator.save_annotations(court_annotations_file)

    # Visualizar el resultado final
    annotator.visualize()
    
    with open(court_annotations_file) as f:
        court_annotations = json.load(f)

    if os.path.exists('frame_referencia.jpg'):
        os.remove('frame_referencia.jpg')
else:
    with open(court_annotations_file) as f:
        court_annotations = json.load(f)

# - Instantiates the player and ball tracker objects using the provided models and court annotations.
player_tracker = PlayerTracker(model_path="yolov8x",
                               court_annotations=court_annotations)
ball_tracker = BallTracker(model_path="src/models/best_ball_detection.pt",
                           court_annotations=court_annotations)

# 4. Correr detección de jugadores
player_detections = player_tracker.detect_frames(video_frames,
                                                 read_from_stub=False,
                                                 stub_path=None
                                                 )

# 5. Correr detección de pelota (usando la lógica de inicialización cercana)
ball_detections = ball_tracker.detect_frames(video_frames, player_detections=player_detections)
ball_detections = ball_tracker.interpolate_ball_positions(ball_detections)

# 6. Proyectar las detecciones al Minicourt
mini_court = MiniCourt(
    frame=video_frames[0],
    court_annotations=court_annotations,
    player_detections=player_detections,
    ball_detections=ball_detections
)
projected_metadata = mini_court.get_projected_metadata()

# 7. Visualización final
if flag_visualization:
    visualizer = MatchVisualizer(
        player_detections=player_detections,
        ball_detections=ball_detections,
        court_annotations=court_annotations,
        minicourt_metadata=projected_metadata
    )

    output_video_frames = visualizer.render_match(video_frames)
    # 8. Guardar resultado
    save_video(output_video_frames, "data/processed/frames/output_padel_3_short.avi")

analyzer = MatchAnalyzer(projected_metadata, fps = fps, video_duration = duration)
stats_per_frame = analyzer.run()
df_final = analyzer.get_data_frame()

print(df_final)
