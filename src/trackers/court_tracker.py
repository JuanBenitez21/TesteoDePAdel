import cv2
import json
import os
import numpy as np


class ManualCourtAnnotator:
    def __init__(self, image_path, annotation_file=None, tolerance=0.01):
        self.image_path = image_path
        self.img_original = cv2.imread(image_path)
        if self.img_original is None:
            raise ValueError("No se pudo cargar la imagen. Verifica la ruta.")

        self.img_height, self.img_width = self.img_original.shape[:2]
        self.window_name = "Selecciona puntos"
        self.annotations = {
            'court_corners': [],
            'court_limits': [],
            'court_perspective': [],
            'net': [],
            'glass_limits': [],
            'mesh_limits': []
        }
        self.expected_points = {
            'court_corners': 4,
            'court_limits': 6,
            'court_perspective': 6,
            'net': 4,
            'glass_limits': None,
            'mesh_limits': None,
        }
        self.color_map = {
            'court_corners': (0, 255, 0),
            'court_limits': (255, 0, 0),
            'court_limits': (255, 255, 255),
            'net': (0, 0, 255),
            'glass_limits': (0, 255, 255),
            'mesh_limits': (255, 0, 255)
        }
        self.tolerance = tolerance  # tolerancia en normalizado (por defecto 0.01)
        self.current_points = []

        if annotation_file and os.path.exists(annotation_file):
            self.load_annotations(annotation_file)

    def normalize_point(self, x, y):
        return round(x / self.img_width, 6), round(y / self.img_height, 6)

    def denormalize_point(self, x_norm, y_norm):
        return int(x_norm * self.img_width), int(y_norm * self.img_height)

    def are_points_close(self, p1, p2):
        return np.linalg.norm(np.array(p1) - np.array(p2)) < self.tolerance

    def merge_close_points(self, points):
        if not points:
            return []

        merged = []
        for pt in points:
            added = False
            for i, mpt in enumerate(merged):
                if self.are_points_close(pt, mpt):
                    merged[i] = (
                        round((pt[0] + mpt[0]) / 2, 6),
                        round((pt[1] + mpt[1]) / 2, 6)
                    )
                    added = True
                    break
            if not added:
                merged.append(pt)
        return merged

    def click_event(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            norm_x, norm_y = self.normalize_point(x, y)
            self.current_points.append((norm_x, norm_y))

            x_px, y_px = self.denormalize_point(norm_x, norm_y)
            cv2.circle(self.img, (x_px, y_px), 5, (0, 0, 255), -1)

            if len(self.current_points) > 1:
                x1, y1 = self.denormalize_point(*self.current_points[-2])
                x2, y2 = self.denormalize_point(*self.current_points[-1])
                cv2.line(self.img, (x1, y1), (x2, y2), (0, 255, 0), 2)

            cv2.imshow(self.window_name, self.img)

    def annotate(self):
        cv2.namedWindow(self.window_name)

        for label, num_points in self.expected_points.items():
            print(f"\n▶️ Anotando: {label}")
            print(f"👉 Haz clic en {num_points if num_points else 'todos los'} puntos. Presiona una tecla para terminar.")

            self.img = self.img_original.copy()
            self.current_points = []

            cv2.imshow(self.window_name, self.img)
            cv2.setMouseCallback(self.window_name, self.click_event)

            if num_points is None:
                cv2.waitKey(0)
            else:
                while True:
                    cv2.imshow(self.window_name, self.img)
                    key = cv2.waitKey(1)
                    if key == ord('q'):
                        print(f"❌ Cancelado por el usuario en '{label}'")
                        break
                    if len(self.current_points) >= num_points:
                        print(f"✅ Capturados {len(self.current_points)} puntos para '{label}'")
                        break


            merged_points = self.merge_close_points(self.current_points)
            self.annotations[label] = merged_points

        cv2.destroyAllWindows()

    def save_annotations(self, filename):
        with open(filename, 'w') as f:
            json.dump(self.annotations, f, indent=4)
        print(f"📁 Anotaciones normalizadas guardadas en {filename}")

    def load_annotations(self, filename):
        with open(filename, 'r') as f:
            data = json.load(f)
        self.annotations = {
            label: [(round(float(x), 6), round(float(y), 6)) for (x, y) in points]
            for label, points in data.items()
        }
        print(f"📂 Anotaciones cargadas desde {filename}")

    def visualize(self):
        img_draw = self.img_original.copy()

        for label, points in self.annotations.items():
            color = self.color_map.get(label, (255, 255, 255))
            points_px = [self.denormalize_point(x, y) for x, y in points]

            for (x, y) in points_px:
                cv2.circle(img_draw, (x, y), 5, color, -1)

            if len(points_px) > 1:
                for i in range(len(points_px) - 1):
                    cv2.line(img_draw, points_px[i], points_px[i+1], color, 2)
                if label in ['court_corners', 'net', 'mesh_limits', 'glass_limits']:
                    cv2.line(img_draw, points_px[-1], points_px[0], color, 2)

        cv2.imshow("Anotaciones finales", img_draw)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    
    def draw_on_frame(self, frame):
        frame_draw = frame.copy()

        for label, points in self.annotations.items():
            color = self.color_map.get(label, (255, 255, 255))
            points_px = [self.denormalize_point(x, y) for x, y in points]

            for (x, y) in points_px:
                cv2.circle(frame_draw, (x, y), 4, color, -1)

            if len(points_px) > 1:
                for i in range(len(points_px) - 1):
                    cv2.line(frame_draw, points_px[i], points_px[i + 1], color, 2)

                if label in ['court_corners', 'net', 'mesh_limits', 'glass_limits']:
                    cv2.line(frame_draw, points_px[-1], points_px[0], color, 2)

        return frame_draw