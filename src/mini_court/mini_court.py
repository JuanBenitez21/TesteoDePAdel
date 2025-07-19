import cv2
import sys
import os
import numpy as np
import ipdb

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

import constants
from utils import conversions
from utils.video_utils import get_feet_position

print(os.getcwd())

class MiniCourt():
    def __init__(self, frame, court_annotations, player_detections, ball_detections):
        self.drawing_rectangle_width = 250
        self.drawing_rectangle_height = 450
        self.buffer = 50
        self.padding_court = 20

        self.frame_height, self.frame_width = frame.shape[:2]

        self.drawing_key_points = []
        self.lines = []

        self.player_detections = player_detections
        self.ball_detections = ball_detections
        self.court_annotations = court_annotations

        self.set_canvas_background_box_position(frame)
        self.set_mini_court_position()
        self.set_court_drawing_keypoints()
        self.set_court_lines()
        self.homography_matrix = self.compute_homography()

    def convert_meters_to_pixels_x(self, meters):
        return meters * (self.court_drawing_width / 10.0)

    def convert_meters_to_pixels_y(self, meters):
        return meters * (self.court_drawing_length / 20.0)

    def set_canvas_background_box_position(self, frame):
        self.end_x = frame.shape[1] - self.buffer
        self.end_y = self.buffer + self.drawing_rectangle_height
        self.start_x = self.end_x - self.drawing_rectangle_width
        self.start_y = self.end_y - self.drawing_rectangle_height

    def set_mini_court_position(self):
        self.court_start_x = self.start_x + self.padding_court
        self.court_start_y = self.start_y + self.padding_court
        self.court_end_x = self.end_x - self.padding_court
        self.court_end_y = self.end_y - self.padding_court
        self.court_drawing_width = self.court_end_x - self.court_start_x
        self.court_drawing_length = self.court_end_y - self.court_start_y

    def set_court_drawing_keypoints(self):
        drawing_key_points = [0] * 32

        # ----- ESQUINAS DE LA CANCHA -----
        drawing_key_points[0] = int(self.court_start_x)  # (x0) Esquina superior izquierda
        drawing_key_points[1] = int(self.court_start_y)  # (y0)
        drawing_key_points[2] = int(self.court_end_x)    # (x1) Esquina superior derecha
        drawing_key_points[3] = int(self.court_start_y)  # (y1)
        drawing_key_points[4] = int(self.court_start_x)  # (x2) Esquina inferior izquierda
        drawing_key_points[5] = int(self.court_start_y + self.convert_meters_to_pixels_y(constants.PADEL_COURT_LENGTH))  # (y2)
        drawing_key_points[6] = drawing_key_points[2]    # (x3) Esquina inferior derecha
        drawing_key_points[7] = drawing_key_points[5]    # (y3)

        # ----- RED (mitad de la cancha) -----
        mid_y = drawing_key_points[1] + self.convert_meters_to_pixels_y(constants.PADEL_COURT_LENGTH / 2)
        drawing_key_points[8]  = drawing_key_points[0]   # (x4) Línea de red lado izquierdo
        drawing_key_points[9]  = mid_y                   # (y4)
        drawing_key_points[10] = drawing_key_points[2]   # (x5) Línea de red lado derecho
        drawing_key_points[11] = mid_y                   # (y5)

        # ----- LÍNEAS DE CUADROS DE SAQUE (delanteros y traseros) -----
        drawing_key_points[12] = drawing_key_points[0]   # (x6) Límite superior cuadro de saque (izq)
        drawing_key_points[13] = mid_y - self.convert_meters_to_pixels_y(constants.SERVICE_BOX_LENGTH)  # (y6)
        drawing_key_points[14] = drawing_key_points[2]   # (x7)
        drawing_key_points[15] = drawing_key_points[13]  # (y7)
        drawing_key_points[16] = drawing_key_points[0]   # (x8) Límite inferior cuadro de saque (izq)
        drawing_key_points[17] = mid_y + self.convert_meters_to_pixels_y(constants.SERVICE_BOX_LENGTH)  # (y8)
        drawing_key_points[18] = drawing_key_points[2]   # (x9)
        drawing_key_points[19] = drawing_key_points[17]  # (y9)

        # ----- LÍNEA CENTRAL ENTRE CUADROS DE SAQUE -----
        drawing_key_points[20] = drawing_key_points[0] + self.convert_meters_to_pixels_x(constants.SERVICE_BOX_WIDTH)  # (x10)
        drawing_key_points[21] = drawing_key_points[13]  # (y10)
        drawing_key_points[22] = drawing_key_points[20]  # (x11)
        drawing_key_points[23] = drawing_key_points[17]  # (y11)

        # ----- VIDRIO LATERAL CERCA DE FONDO (4 metros desde línea de fondo hacia adentro) -----
        drawing_key_points[24] = drawing_key_points[0]   # (x12) Línea vidrio lateral superior (izq)
        drawing_key_points[25] = drawing_key_points[1] + self.convert_meters_to_pixels_y(constants.GLASS_SIDE_LENGTH)  # (y12)
        drawing_key_points[26] = drawing_key_points[2]   # (x13) Línea vidrio lateral superior (der)
        drawing_key_points[27] = drawing_key_points[3] + self.convert_meters_to_pixels_y(constants.GLASS_SIDE_LENGTH)  # (y13)

        drawing_key_points[28] = drawing_key_points[4]   # (x14) Línea vidrio lateral inferior (izq)
        drawing_key_points[29] = drawing_key_points[5] - self.convert_meters_to_pixels_y(constants.GLASS_SIDE_LENGTH)  # (y14)
        drawing_key_points[30] = drawing_key_points[6]   # (x15) Línea vidrio lateral inferior (der)
        drawing_key_points[31] = drawing_key_points[7] - self.convert_meters_to_pixels_y(constants.GLASS_SIDE_LENGTH)  # (y15)

        self.drawing_key_points = drawing_key_points

    def set_court_lines(self):
        kp = self.drawing_key_points
        self.lines = []

        def line(i1, i2):
            return [(kp[i1], kp[i1+1]), (kp[i2], kp[i2+1])]

        self.lines.extend([
            line(0, 2), line(2, 6), line(6, 4), line(4, 0),
            line(8, 10), line(12, 14), line(16, 18), line(20, 22),
            line(24, 28), line(26, 30), line(12, 16), line(14, 18),
            line(12, 20), line(14, 20), line(16, 22), line(18, 22)
        ])

    def compute_homography(self):
        if "court_corners" not in self.court_annotations:
            raise ValueError("Faltan puntos 'court_corners' para calcular homografía.")

        src_pts = np.array([
            (x * self.frame_width, y * self.frame_height)
            for (x, y) in self.court_annotations["court_corners"]
        ], dtype=np.float32)

        dst_pts = np.array([
            [self.drawing_key_points[0], self.drawing_key_points[1]],
            [self.drawing_key_points[2], self.drawing_key_points[3]],
            [self.drawing_key_points[6], self.drawing_key_points[7]],
            [self.drawing_key_points[4], self.drawing_key_points[5]]
        ], dtype=np.float32)

        print("Court corners (input):", src_pts)
        print("Mini Court corners (input):", dst_pts)
        print("Frame size:", self.frame_width, self.frame_height)

        H, _ = cv2.findHomography(src_pts, dst_pts)
        return H

    def warp_point(self, point):
        src = np.array([[point]], dtype=np.float32)
        dst = cv2.perspectiveTransform(src, self.homography_matrix)
        return int(dst[0][0][0]), int(dst[0][0][1])

    def get_projected_metadata(self):
        metadata = []

        for i, (player_frame, ball_frame) in enumerate(zip(self.player_detections, self.ball_detections)):
            frame_data = {
                "frame_idx": i,
                "players": [],
                "ball": None,
                "court_lines": self.lines,
                "background_box": {
                    "start": (self.start_x, self.start_y),
                    "end": (self.end_x, self.end_y)
                }
            }

            for player_id, box in player_frame.items():
                x, y = get_feet_position((box[0], box[1], box[2], box[3]))
                px, py = self.warp_point((x, y))
                frame_data["players"].append({"id": player_id, "position": (px, py)})
                # ipdb.set_trace()

            if 1 in ball_frame:
                box = ball_frame[1]
                x = (box[0] + box[2]) / 2
                y = (box[1] + box[3]) / 2
                px, py = self.warp_point((x, y))
                frame_data["ball"] = {"id": 1, "position": (px, py)}

            metadata.append(frame_data)

        return metadata