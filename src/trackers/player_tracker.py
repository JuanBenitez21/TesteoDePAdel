from ultralytics import YOLO 
import cv2
import pickle
import sys
import pickle
import numpy as np
from tqdm import tqdm
from scipy.spatial.distance import euclidean
import torch
sys.path.append('../')
from utils import get_center_of_bbox, get_feet_position

class PlayerTracker:
    def __init__(self, model_path, court_annotations=None, max_reassignment_distance=80, hist_compare_method=cv2.HISTCMP_CORREL):
        self.model = YOLO(model_path)
        
        # Forzar uso de GPU si está disponible
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model.to(self.device)
        
        print(f"🔧 PlayerTracker inicializado en: {self.device.upper()}")
        if self.device == 'cuda':
            print(f"   GPU: {torch.cuda.get_device_name(0)}")
        
        self.raw_court_annotations = court_annotations
        self.court_polygon = None
        self.last_known_players = {}  # id -> center
        self.histories = {}           # id -> list of histograms
        self.max_reassignment_distance = max_reassignment_distance
        self.hist_compare_method = hist_compare_method
        self.hist_size = [16, 4, 4]   # bins for HSV
        self.hist_range = [0, 180, 0, 256, 0, 256]  # HSV ranges
        self.missing_ids = {}         # id -> last known hist + center

    def _init_court_polygon(self, frame):
        if not self.raw_court_annotations:
            return
        h, w = frame.shape[:2]
        coords = (
            self.raw_court_annotations.get("court_perspective")
        )
        if coords:
            self.court_polygon = [(int(x * w), int(y * h)) for (x, y) in coords]

    def is_inside_court(self, point):
        if self.court_polygon is None:
            return True
        return cv2.pointPolygonTest(np.array(self.court_polygon, dtype=np.int32), point, measureDist=False) >= 0

    def get_histogram(self, frame, bbox):
        x1, y1, x2, y2 = map(int, bbox)
        roi = frame[y1:y2, x1:x2]
        hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv_roi], [0, 1, 2], None, self.hist_size, self.hist_range)
        hist = cv2.normalize(hist, hist).flatten()
        return hist

    def compare_histograms(self, hist1, hist2):
        return cv2.compareHist(hist1, hist2, self.hist_compare_method)

    def detect_frames(self, frames, read_from_stub=False, stub_path=None):
        player_detections = []
        if read_from_stub and stub_path is not None:
            with open(stub_path, 'rb') as f:
                player_detections = pickle.load(f)
            return player_detections

        for idx, frame in enumerate(tqdm(frames, desc="Procesando frames")):
            if self.court_polygon is None:
                self._init_court_polygon(frame)

            player_dict = self.detect_frame(frame)
            player_detections.append(player_dict)

        if stub_path is not None:
            with open(stub_path, 'wb') as f:
                pickle.dump(player_detections, f)

        return player_detections

    def detect_frame(self, frame):
        results = self.model.track(frame, persist=True, verbose=False, device=self.device)[0]
        id_name_dict = results.names

        current_raw = {}
        for box in results.boxes:
            if box.id is None:
                continue
            try:
                track_id = int(box.id.tolist()[0])
                bbox = box.xyxy.tolist()[0]
                object_cls_id = box.cls.tolist()[0]
                object_cls_name = id_name_dict[object_cls_id]

                if object_cls_name == "person":
                    center = get_feet_position(bbox)
                    if self.is_inside_court(center):
                        hist = self.get_histogram(frame, bbox)
                        current_raw[track_id] = (bbox, center, hist)
            except (AttributeError, IndexError, TypeError, cv2.error):
                continue

        current_ids = set(current_raw.keys())
        previous_ids = set(self.last_known_players.keys())
        missing_ids = previous_ids - current_ids
        new_ids = current_ids - previous_ids
        matched_players = {}

        # Guardar los perdidos
        for lost_id in missing_ids:
            if lost_id in self.histories:
                avg_hist = np.mean(self.histories[lost_id], axis=0)
                self.missing_ids[lost_id] = {
                    "center": self.last_known_players[lost_id],
                    "hist": avg_hist
                }

        # Reasignación por cercanía espacial
        reassigned_ids = set()
        for new_id in list(new_ids):
            bbox_new, center_new, hist_new = current_raw[new_id]
            best_match = None
            best_dist = float('inf')

            for lost_id, data in self.missing_ids.items():
                center_old = data["center"]
                dist = euclidean(center_new, center_old)
                if dist < self.max_reassignment_distance and dist < best_dist:
                    best_dist = dist
                    best_match = lost_id

            if best_match is not None:
                matched_players[best_match] = bbox_new
                self._update_histories(best_match, hist_new)
                reassigned_ids.add(best_match)
                new_ids.remove(new_id)
                del self.missing_ids[best_match]

        # Reasignación por color (histograma)
        for new_id in list(new_ids):
            bbox_new, center_new, hist_new = current_raw[new_id]
            best_match = None
            best_score = -1

            for lost_id, data in self.missing_ids.items():
                score = self.compare_histograms(hist_new, data["hist"])
                if score > best_score:
                    best_score = score
                    best_match = lost_id

            if best_match is not None and best_score > 0.7:  # umbral
                matched_players[best_match] = bbox_new
                self._update_histories(best_match, hist_new)
                reassigned_ids.add(best_match)
                new_ids.remove(new_id)
                del self.missing_ids[best_match]
            else:
                matched_players[new_id] = bbox_new
                self._update_histories(new_id, hist_new)

        # Mantener los IDs que no se perdieron
        for id_ in current_ids & previous_ids:
            bbox, _, hist = current_raw[id_]
            matched_players[id_] = bbox
            self._update_histories(id_, hist)

        # Actualizar última posición
        self.last_known_players = {
            id_: get_feet_position(bbox) for id_, bbox in matched_players.items()
        }

        return matched_players

    def _update_histories(self, player_id, hist):
        if player_id not in self.histories:
            self.histories[player_id] = []
        self.histories[player_id].append(hist)
        if len(self.histories[player_id]) > 10:  # mantener últimos 10
            self.histories[player_id] = self.histories[player_id][-10:]

    def draw_bboxes(self, video_frames, player_detections):
        output_video_frames = []
        for frame, player_dict in zip(video_frames, player_detections):
            for track_id, bbox in player_dict.items():
                x1, y1, x2, y2 = bbox
                cv2.putText(frame, f"Player ID: {track_id}", (int(x1), int(y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            output_video_frames.append(frame)
        return output_video_frames