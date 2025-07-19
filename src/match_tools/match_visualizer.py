import cv2
import numpy as np

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

import constants
from utils import conversions

class MatchVisualizer:
    def __init__(self, player_detections, ball_detections, minicourt_metadata, court_annotations):
        self.player_detections = player_detections
        self.ball_detections = ball_detections
        self.minicourt_metadata = minicourt_metadata
        self.court_annotations = court_annotations

    def draw_annotations(self, frame, frame_idx):
        player_frame = self.player_detections[frame_idx]
        ball_frame = self.ball_detections[frame_idx]

        # 👉 Agregar número de frame arriba a la izquierda
        cv2.putText(frame, f"Frame {frame_idx}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2, cv2.LINE_AA)

        # Dibujar jugadores
        for track_id, box in player_frame.items():
            x1, y1, x2, y2 = map(int, box)
            cv2.putText(frame, f"Player ID: {track_id}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

        # Dibujar pelota
        if 1 in ball_frame:
            box = ball_frame[1]
            x1, y1, x2, y2 = map(int, box)
            cv2.putText(frame, "Ball", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)

        return frame

    def draw_mini_court(self, frame, frame_idx, alpha=0.5):
        meta = self.minicourt_metadata[frame_idx]
        
        overlay = frame.copy()
        output = frame.copy()

        # Dibujar fondo (rectángulo blanco) en el overlay
        start = meta["background_box"]["start"]
        end = meta["background_box"]["end"]
        cv2.rectangle(overlay, start, end, (255, 255, 255), cv2.FILLED)

        # Dibujar líneas del minicourt en el overlay
        for (pt1, pt2) in meta["court_lines"]:
            pt1 = (int(pt1[0]), int(pt1[1]))
            pt2 = (int(pt2[0]), int(pt2[1]))
            cv2.line(overlay, pt1, pt2, (0, 0, 0), 2)

        # Dibujar posiciones de jugadores
        for player in meta["players"]:
            x, y = player["position"]
            cv2.circle(overlay, (int(x), int(y)), 5, (0, 255, 0), -1)

        # Dibujar pelota
        if meta["ball"] is not None:
            x, y = meta["ball"]["position"]
            cv2.circle(overlay, (int(x), int(y)), 5, (0, 0, 255), -1)

        # Aplicar transparencia sobre el frame original
        cv2.addWeighted(overlay, alpha, output, 1 - alpha, 0, output)
        
        return output

    def render_match(self, video_frames):
        output_frames = []
        for idx, frame in enumerate(video_frames):
            frame = self.draw_annotations(frame, idx)
            frame = self.draw_mini_court(frame, idx)
            output_frames.append(frame)
        return output_frames