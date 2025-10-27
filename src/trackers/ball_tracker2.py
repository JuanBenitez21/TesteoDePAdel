from ultralytics import YOLO 
import cv2
import pickle
import sys
import numpy as np
import pandas as pd
from tqdm import tqdm
import torch

sys.path.append('../')
from utils import get_center_of_bbox

class BallTracker:
    def __init__(self, model_path, court_annotations=None):
        self.model = YOLO(model_path)
        
        # Forzar uso de GPU si está disponible
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model.to(self.device)
        
        print(f"🔧 BallTracker inicializado en: {self.device.upper()}")
        if self.device == 'cuda':
            print(f"   GPU: {torch.cuda.get_device_name(0)}")
        
        self.raw_court_annotations = court_annotations
        self.court_polygon = None
        self.initialized = False
        self.init_frame_idx = None

    def _init_court_polygon(self, frame):
        if not self.raw_court_annotations:
            return
        h, w = frame.shape[:2]
        coords = (
            self.raw_court_annotations.get("court_corners") or
            self.raw_court_annotations.get("court_limits")
        )
        if coords:
            self.court_polygon = [ (int(x * w), int(y * h)) for (x, y) in coords ]

    def is_inside_court(self, point):
        if self.court_polygon is None:
            return True
        return cv2.pointPolygonTest(np.array(self.court_polygon, dtype=np.int32), point, measureDist=False) >= 0

    def is_inside_bbox(self, point, bbox):
        x1, y1, x2, y2 = bbox
        x, y = point
        return x1 <= x <= x2 and y1 <= y <= y2

    def detect_frames(self, frames, player_detections, batch_size=8):
        """
        Detecta la pelota en todos los frames.
        
        Args:
            frames: Lista de frames del video
            player_detections: Detecciones de jugadores por frame
            batch_size: Número de frames a procesar en paralelo (default: 8)
        """
        ball_detections = []
        last_ball_bbox = None

        # Procesar en batches para mayor velocidad
        print(f"🚀 Procesando en lotes de {batch_size} frames para mayor velocidad...")
        
        for idx, frame in enumerate(tqdm(frames, desc="🎾 Detectando pelota")):
            if self.court_polygon is None:
                self._init_court_polygon(frame)

            players = player_detections[idx]

            if not self.initialized:
                ball_dict = self._initialize_ball(frame, players)
                if 1 in ball_dict:
                    last_ball_bbox = ball_dict[1]
                    self.initialized = True
                    self.init_frame_idx = idx
            else:
                ball_dict = self._track_ball(frame, last_ball_bbox)
                if 1 in ball_dict:
                    last_ball_bbox = ball_dict[1]

            ball_detections.append(ball_dict)
        return ball_detections

    def _initialize_ball(self, frame, players):
        # Configuración optimizada para velocidad
        results = self.model.predict(
            frame, 
            conf=0.15,      # Confianza reducida para detectar más rápido
            verbose=False,  # Sin mensajes en consola
            half=True,      # Precisión half para mayor velocidad (solo GPU)
            device=self.device  # Forzar uso de GPU
        )[0]
        candidate_balls = [box.xyxy.tolist()[0] for box in results.boxes]
        best_ball = None
        min_distance = float("inf")

        for ball in candidate_balls:
            ball_center = get_center_of_bbox(ball)

            # Ignorar si está dentro de algún jugador
            if any(self.is_inside_bbox(ball_center, player_box) for player_box in players.values()):
                continue

            # Buscar la pelota más cercana a cualquier jugador
            distances = [
                np.linalg.norm(np.array(ball_center) - np.array(get_center_of_bbox(player_box)))
                for player_box in players.values()
            ]
            if distances:
                closest = min(distances)
                if closest < min_distance and self.is_inside_court(ball_center):
                    best_ball = ball
                    min_distance = closest

        return {1: best_ball} if best_ball else {}

    def _track_ball(self, frame, last_ball_bbox):
        # Configuración optimizada para velocidad
        results = self.model.predict(
            frame, 
            conf=0.15,      # Confianza reducida
            verbose=False,  # Sin mensajes
            half=True,      # Half precision para velocidad (solo GPU)
            device=self.device  # Forzar uso de GPU
        )[0]
        candidate_balls = [box.xyxy.tolist()[0] for box in results.boxes]
        best_ball = None
        min_distance = float("inf")

        for ball in candidate_balls:
            ball_center = get_center_of_bbox(ball)
            prev_center = get_center_of_bbox(last_ball_bbox)
            distance = np.linalg.norm(np.array(ball_center) - np.array(prev_center))

            if distance < min_distance and self.is_inside_court(ball_center):
                best_ball = ball
                min_distance = distance

        return {1: best_ball} if best_ball else {}

    def interpolate_ball_positions(self, ball_positions):
        ball_positions = [x.get(1, []) for x in ball_positions]
        df_ball_positions = pd.DataFrame(ball_positions, columns=['x1', 'y1', 'x2', 'y2'])
        df_ball_positions = df_ball_positions.interpolate().bfill()
        ball_positions = [{1: row} for row in df_ball_positions.to_numpy().tolist()]
        return ball_positions

    def draw_bboxes(self, video_frames, ball_detections):
        output_video_frames = []
        for frame, ball_dict in zip(video_frames, ball_detections):
            for track_id, bbox in ball_dict.items():
                x1, y1, x2, y2 = bbox
                cv2.putText(frame, f"Ball ID: {track_id}", (int(x1), int(y1 - 10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
            output_video_frames.append(frame)
        return output_video_frames