import math
import numpy as np
import pandas as pd
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
import constants
from .position_tracker import PositionBasedPlayerTracker

class MatchAnalyzer:
    def __init__(self, minicourt_metadata, **kwargs):
        """
        Args:
            minicourt_metadata (list): Metadata proyectada por MiniCourt frame a frame.
            **kwargs:
                - fps: Frames por segundo
                - video_duration: Duración del video
                - total_frames: Total de frames
                - partido_num: Número del partido (para persistencia)
                - player_detections: Detecciones de jugadores del primer frame
                - frame_shape: Shape del frame (height, width, channels)
        """
        self.metadata = minicourt_metadata
        self.court_width_pixels = 250   # fijo por definición del minicourt
        self.court_length_pixels = 450  # fijo por definición del minicourt
        self.analysis_results = []

        self.normalized_metadata = self._normalize_metadata(minicourt_metadata)

        self.fps = kwargs.get("fps", 30)
        self.video_duration = kwargs.get("video_duration", 0)
        self.total_frames = kwargs.get("total_frames", len(minicourt_metadata))
        self.frame_duration = self.video_duration / self.total_frames if self.video_duration > 0 else 1 / self.fps
        
        # Sistema de persistencia por posición
        self.partido_num = kwargs.get("partido_num", None)
        self.position_tracker = None
        self.use_position_tracking = self.partido_num is not None
        self.player_detections_full = kwargs.get("player_detections", None)  # ⭐ Guardar todas
        
        if self.use_position_tracking:
            print(f"\n🎯 Inicializando sistema de persistencia para partido {self.partido_num}")
            try:
                self.position_tracker = PositionBasedPlayerTracker(self.partido_num)
                
                # Inicializar desde primer frame si se proporcionan detecciones
                frame_shape = kwargs.get("frame_shape", None)
                
                if self.player_detections_full and frame_shape:
                    # Convertir detecciones del primer frame a formato dict {id: bbox}
                    first_frame_dict = {}
                    if len(self.player_detections_full) > 0:
                        for player_id, bbox in self.player_detections_full[0].items():
                            first_frame_dict[player_id] = bbox
                    
                    self.position_tracker.initialize_from_first_frame(
                        first_frame_dict, 
                        frame_shape
                    )
                    
                    # Aplicar remapeo a todos los frames en normalized_metadata
                    self._apply_position_remapping(frame_shape)
                    
                    self.position_tracker.print_mapping_summary()
                
            except Exception as e:
                print(f"⚠️ Error al inicializar position tracker: {e}")
                print(f"   Continuando sin sistema de persistencia...")
                self.use_position_tracking = False
                self.position_tracker = None

    def _apply_position_remapping(self, frame_shape):
        """
        Aplica el remapeo basado en posiciones a todos los frames en normalized_metadata.
        Usa las detecciones ORIGINALES de YOLO (con coordenadas del frame completo).
        
        IMPORTANTE: Actualiza PRIMERO los current_yolo_id del JSON antes de remapear.
        
        Args:
            frame_shape: (height, width, channels) del frame
        """
        if not self.position_tracker or not self.player_detections_full:
            return
        
        print(f"\n🔄 Aplicando remapeo de IDs basado en posiciones...")
        print(f"   📊 Total frames a procesar: {len(self.normalized_metadata)}")
        
        frames_remapped = 0
        
        for frame_idx, frame in enumerate(self.normalized_metadata):
            # Obtener detecciones originales de YOLO para este frame
            if frame_idx >= len(self.player_detections_full):
                continue
            
            original_detections = self.player_detections_full[frame_idx]
            
            # Remapear usando position tracker con las detecciones ORIGINALES
            # ⭐ Esto actualiza automáticamente los current_yolo_id en el JSON
            remapped = self.position_tracker.remap_detections(original_detections, frame_shape)
            
            # Actualizar los players en el frame con stable IDs
            players = frame.get('players', [])
            new_players = []
            
            # ⭐ MANTENER TODOS LOS JUGADORES, aunque no estén en el JSON
            for player in players:
                original_yolo_id = player['id']
                
                # Buscar si este YOLO ID está en el remapping
                matched_stable_id = None
                matched_info = None
                
                for stable_id, info in remapped.items():
                    if info['yolo_id'] == original_yolo_id:
                        matched_stable_id = stable_id
                        matched_info = info
                        break
                
                if matched_stable_id:
                    # Jugador reconocido: usar stable ID y nombre
                    new_player = dict(player)
                    new_player['id'] = matched_stable_id
                    new_player['original_yolo_id'] = original_yolo_id
                    new_player['nombre'] = matched_info['nombre']
                    new_players.append(new_player)
                else:
                    # Jugador NO reconocido: mantener con YOLO ID original
                    new_player = dict(player)
                    new_player['original_yolo_id'] = original_yolo_id
                    new_player['nombre'] = f"Unknown_{original_yolo_id}"
                    new_players.append(new_player)
                    print(f"⚠️ Frame {frame_idx}: Jugador YOLO ID={original_yolo_id} no matcheó con ninguna posición")
            
            frame['players'] = new_players
            
            if len(new_players) > 0:
                frames_remapped += 1
        
        print(f"   ✅ Remapeo completado: {frames_remapped}/{len(self.normalized_metadata)} frames")
        print(f"   👥 Jugadores únicos remapeados: {len(set(p['id'] for f in self.normalized_metadata for p in f.get('players', [])))}")

    
    def get_player_name(self, player_id):
        """
        Obtiene el nombre del jugador basado en su ID.
        
        Args:
            player_id: ID del jugador (stable ID si usa position tracking, YOLO ID si no)
            
        Returns:
            str: Nombre del jugador o ID si no se encuentra
        """
        if self.position_tracker:
            return self.position_tracker.get_player_name(player_id)
        
        return f"Player_{player_id}"



    def _normalize_metadata(self, metadata):
        """
        Ajusta las posiciones de jugadores y pelota para que sean relativas al minicourt.
        """
        normalized = []

        for frame in metadata:
            norm_frame = {
                "frame_idx": frame["frame_idx"],
                "players": [],
                "ball": None,
                "background_box": frame.get("background_box", {"start": (0, 0)}),
                "court_lines": frame.get("court_lines", [])
            }

            offset_x, offset_y = norm_frame["background_box"]["start"]

            for player in frame.get("players", []):
                pid = player["id"]
                x, y = player["position"]
                norm_frame["players"].append({
                    "id": pid,
                    "position": [x - offset_x, y - offset_y]
                })

            if "ball" in frame and frame["ball"] is not None:
                bx, by = frame["ball"]["position"]
                norm_frame["ball"] = {
                    "id": frame["ball"]["id"],
                    "position": [bx - offset_x, by - offset_y]
                }

            normalized.append(norm_frame)

        return normalized

    def pixel_to_meter_x(self, x_pixel):
        return (x_pixel / self.court_width_pixels) * constants.PADEL_COURT_WIDTH

    def pixel_to_meter_y(self, y_pixel):
        return (y_pixel / self.court_length_pixels) * constants.PADEL_COURT_LENGTH

    def pixel_point_to_meters(self, point):
        x, y = point
        return (
            self.pixel_to_meter_x(x),
            self.pixel_to_meter_y(y)
        )

    def euclidean_distance(self, p1, p2):
        return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

    def compute_distances_to_ball(self, frame_data):
        ball_data = frame_data.get('ball')
        players = frame_data.get('players', [])

        result = {
            'frame_idx': frame_data['frame_idx'],
            'distances_to_ball': [],
            'closest_player_id': None,
            'min_distance_to_ball': None
        }

        if not ball_data or not players:
            return result

        ball_pos_m = self.pixel_point_to_meters(ball_data['position'])

        min_distance = float('inf')
        closest_player_id = None

        for player in players:
            pid = player['id']
            player_pos_m = self.pixel_point_to_meters(player['position'])

            distance = self.euclidean_distance(player_pos_m, ball_pos_m)

            result['distances_to_ball'].append({
                'player_id': pid,
                'distance_to_ball_m': distance
            })

            if distance < min_distance:
                min_distance = distance
                closest_player_id = pid

        result['closest_player_id'] = closest_player_id
        result['min_distance_to_ball'] = min_distance

        return result

    def compute_distance_to_net(self, frame_data):
        players = frame_data.get("players", [])
        ball = frame_data.get("ball")
        frame_idx = frame_data["frame_idx"]
        results = []

        y_center_net_px = self.court_length_pixels / 2

        for player in players:
            pid = player["id"]
            _, y_pixel = player["position"]
            y_diff = abs(y_pixel - y_center_net_px)
            y_diff_m = self.pixel_to_meter_y(y_diff)

            results.append({
                "frame_idx": frame_idx,
                "id": pid,
                "type": "player",
                "distance_to_net_m": y_diff_m
            })

        if ball:
            _, y_pixel = ball["position"]
            y_diff = abs(y_pixel - y_center_net_px)
            y_diff_m = self.pixel_to_meter_y(y_diff)

            results.append({
                "frame_idx": frame_idx,
                "id": ball["id"],
                "type": "ball",
                "distance_to_net_m": y_diff_m
            })

        return results

    def compute_teammate_distances(self, frame_data):
        """
        Calcula la distancia entre compañeros de equipo para cada jugador.
        Retorna una lista de diccionarios por jugador.
        """
        frame_idx = frame_data["frame_idx"]
        players = frame_data.get("players", [])
        results = []

        if len(players) < 2:
            return results  # no se puede formar un equipo

        # Separar equipos por posición en Y (eje vertical)
        sorted_players = sorted(players, key=lambda p: p["position"][1])
        top_team = sorted_players[:2]
        bottom_team = sorted_players[2:]

        for team in [top_team, bottom_team]:
            if len(team) != 2:
                for player in team:
                    results.append({
                        "frame_idx": frame_idx,
                        "player_id": player["id"],
                        "teammate_distance_m": None
                    })
                continue

            p1, p2 = team
            pos1_m = self.pixel_point_to_meters(p1["position"])
            pos2_m = self.pixel_point_to_meters(p2["position"])
            distance = self.euclidean_distance(pos1_m, pos2_m)

            results.append({
                "frame_idx": frame_idx,
                "player_id": p1["id"],
                "teammate_distance_m": distance
            })
            results.append({
                "frame_idx": frame_idx,
                "player_id": p2["id"],
                "teammate_distance_m": distance
            })

        return results

    def compute_player_zones(self, frame_data):
        """
        Clasifica a cada jugador en una zona del MiniCourt:
        - 'left_box', 'right_box', 'back_court'
        La clasificación se hace en coordenadas de píxeles relativas al centro del minicourt.
        """
        results = {}

        center_x_px = self.court_width_pixels // 2    # 125
        center_y_px = self.court_length_pixels // 2   # 225

        # Altura del cuadro de servicio en píxeles
        boxes_y_pixels = (constants.SERVICE_BOX_LENGTH * self.court_length_pixels) / constants.PADEL_COURT_LENGTH


        for player in frame_data.get("players", []):
            pid = player["id"]
            px, py = player["position"]  # ya está en píxeles

            player_x_rel = px - center_x_px
            player_y_rel = py - center_y_px

            if abs(player_y_rel) > boxes_y_pixels:
                zone = "back_court"
            else:
                if player_y_rel < 0:
                    # Parte superior del minicourt
                    zone = "right_box" if player_x_rel < 0 else "left_box"
                else:
                    # Parte inferior del minicourt
                    zone = "left_box" if player_x_rel < 0 else "right_box"

            results[pid] = zone

        return results

    def assign_teams(self, frame_data):
        """
        Asigna los jugadores a equipo 1 (superior) o equipo 2 (inferior) en cada frame
        usando la posición vertical (y) de cada jugador.
        Retorna un diccionario {player_id: team_id}.
        """
        players = frame_data.get("players", [])
        
        if len(players) != 4:
            # En caso de menos jugadores, asignamos None
            return {player["id"]: None for player in players}

        # Ordenar por posición Y (menor Y = más arriba = equipo 1)
        sorted_players = sorted(players, key=lambda p: p["position"][1])
        team_assignments = {}
        
        for i, player in enumerate(sorted_players):
            team_assignments[player["id"]] = 'top' if i < 2 else 'bottom'

        return team_assignments

    def compute_hits_directional(self, min_distance_threshold=2.0, window=3):
        """
        Detecta posibles golpes de los jugadores a la pelota con una ventana de análisis más amplia.
        
        Criterios:
        - La pelota cambia de dirección en el eje Y entre [t-window] y [t+window]
        - El jugador más cercano a la pelota en el frame t está a menos de `min_distance_threshold` (en metros)

        Retorna: {(frame_idx, player_id): True}
        """
        hits = {}
        n = len(self.normalized_metadata)

        for i in range(window, n - window):
            curr_frame = self.normalized_metadata[i]
            prev_frame = self.normalized_metadata[i - window]
            next_frame = self.normalized_metadata[i + window]

            curr_ball = curr_frame.get("ball")
            prev_ball = prev_frame.get("ball")
            next_ball = next_frame.get("ball")

            if not (curr_ball and prev_ball and next_ball):
                continue

            curr_by = curr_ball["position"][1]
            prev_by = prev_ball["position"][1]
            next_by = next_ball["position"][1]

            dy_before = curr_by - prev_by
            dy_after = next_by - curr_by
            changed_direction = dy_before * dy_after < 0

            if not changed_direction:
                continue  # no hay inversión de dirección vertical

            # Buscar el jugador más cercano en el frame actual
            curr_ball_pos = curr_ball["position"]
            min_distance = float('inf')
            closest_player_id = None

            for player in curr_frame.get("players", []):
                pid = player["id"]
                player_pos = player["position"]
                distance_px = self.euclidean_distance(player_pos, curr_ball_pos)
                distance_m = self.pixel_to_meter_y(distance_px)  # conversión vertical (Y)

                if distance_m < min_distance:
                    min_distance = distance_m
                    closest_player_id = pid

            # Solo marcar como golpe si está suficientemente cerca
            if min_distance <= min_distance_threshold:
                hits[(curr_frame["frame_idx"], closest_player_id)] = True

        return hits

    def run(self):
        """
        Ejecuta todos los análisis por frame y organiza resultados en un diccionario por frame.
        
        Incluye:
        - Posición de la pelota
        - Distancias jugador-pelota
        - Distancias jugador-red
        - Distancia entre compañeros
        - Zona en cancha
        - Identificación de equipo
        - Identificación de golpeo (hit

        Nueva estructura:
        {
            frame_idx: {
                'ball': {
                    'ball_position_x': ...,
                    'ball_position_y': ...
                },
                'players': {
                    player_id: {
                        'distance_to_ball_m': ...,
                        'distance_to_net_m': ...,
                        'distance_to_teammate_m': ...
                    }
                }
            },
            ...
        }

        """
        self.analysis_results = {}

        hits_by_frame_and_player = self.compute_hits_directional()

        for frame_data in self.normalized_metadata:
            net_y_m = constants.PADEL_COURT_LENGTH / 2
            frame_idx = frame_data["frame_idx"]
            players = frame_data.get("players", [])
            ball = frame_data.get("ball")

            frame_result = {
                "frame": {"duration": self.frame_duration,
                          "total_frames": self.total_frames,
                          "video_duration": self.video_duration,},
                "ball": {},
                "players": {}
            }

            # Posición pelota
            if ball:
                bx_m, by_m = self.pixel_point_to_meters(ball["position"])
                frame_result["ball"]["ball_position_x"] = bx_m
                frame_result["ball"]["ball_position_y"] = by_m
                distance_ball_to_net = abs(by_m - net_y_m)
                frame_result["ball"]["distance_ball_to_net"] = distance_ball_to_net
            else:
                bx_m, by_m = None, None
                frame_result["ball"]["ball_position_x"] = None
                frame_result["ball"]["ball_position_y"] = None
                frame_result["ball"]["distance_ball_to_net"] = None

            # Distancias a compañero
            teammate_distances = self.compute_teammate_distances(frame_data)
            player_zones = self.compute_player_zones(frame_data)
            team_map = self.assign_teams(frame_data)
            teammate_map = {d["player_id"]: d["teammate_distance_m"] for d in teammate_distances}

            for player in players:
                pid = player["id"]
                px_m, py_m = self.pixel_point_to_meters(player["position"])
                distance_to_net = abs(py_m - net_y_m)

                distance_to_ball = (
                    self.euclidean_distance((px_m, py_m), (bx_m, by_m))
                    if bx_m is not None and by_m is not None else None
                )

                frame_result["players"][pid] = {
                    "player_position_x_m": player["position"][0],
                    "player_position_y_m": player["position"][1],
                    "player_position_x": px_m,
                    "player_position_y": py_m,
                    "distance_player_to_ball_m": distance_to_ball,
                    "distance_player_to_net_m": distance_to_net,
                    "distance_player_to_teammate_m": teammate_map.get(pid),
                    "zone": player_zones.get(pid),
                    "team": team_map.get(pid),
                    "hit": hits_by_frame_and_player.get((frame_idx, pid), False)
                }

            self.analysis_results[frame_idx] = frame_result

        return self.analysis_results
    
    def get_data_frame(self):
        """
        Convierte self.analysis_results en un DataFrame plano.
        Cada fila representa un jugador en un frame.
        """

        self.run()
        analysis_results = self.analysis_results

        data = []

        for frame_idx, frame_info in analysis_results.items():
            frame = frame_info.get("frame", {})
            ball_info = frame_info.get("ball", {})
            players_info = frame_info.get("players", {})

            for player_id, player_metrics in players_info.items():
                row = {
                    "frame_idx": frame_idx,
                    "duration": frame.get("duration", {}),
                    "total_frames": frame.get("total_frames", {}),
                    "video_duration": frame.get("video_duration", {}),
                    "player_id": player_id,
                    "player_name": self.get_player_name(player_id),  # ⭐ NOMBRE REAL DEL JUGADOR
                    "team": player_metrics.get("team"),
                    "zone": player_metrics.get("zone"),
                    "ball_position_x": ball_info.get("ball_position_x"),
                    "ball_position_y": ball_info.get("ball_position_y"),
                    "player_position_x": player_metrics.get("player_position_x"),
                    "player_position_y": player_metrics.get("player_position_x"),
                    "distance_ball_to_net": ball_info.get("distance_ball_to_net"),
                    "distance_player_to_ball_m": player_metrics.get("distance_player_to_ball_m"),
                    "distance_player_to_net_m": player_metrics.get("distance_player_to_net_m"),
                    "distance_player_to_teammate_m": player_metrics.get("distance_player_to_teammate_m"),
                    "player_hits_ball": player_metrics.get("hit"),
                    
                }
                data.append(row)
        df = pd.DataFrame(data)
        
        df = df.sort_values(['player_id', 'frame_idx'])

        # Posiciones anteriores por jugador
        df['prev_x'] = df.groupby('player_id')['player_position_x'].shift(1)
        df['prev_y'] = df.groupby('player_id')['player_position_y'].shift(1)

        # Distancia euclidiana
        df['player_displacement'] = np.sqrt((df['player_position_x'] - df['prev_x'])**2 + 
                                            (df['player_position_y'] - df['prev_y'])**2)

        # Velocidad = distancia / tiempo
        df['player_speed_mps'] = df['player_displacement'] / df['duration']

        df['prev_speed'] = df.groupby('player_id')['player_speed_mps'].shift(1)
        df['player_acceleration_mps2'] = (df['player_speed_mps'] - df['prev_speed']) / df['duration']

        df['ball_position_x_prev'] = df.groupby('frame_idx')['ball_position_x'].shift(1)
        df['ball_position_y_prev'] = df.groupby('frame_idx')['ball_position_y'].shift(1)

        df['ball_displacement'] = np.sqrt((df['ball_position_x'] - df['ball_position_x_prev'])**2 +
                                        (df['ball_position_y'] - df['ball_position_y_prev'])**2)

        df['ball_speed_mps'] = df['ball_displacement'] / df['duration']

        df['time_since_last_hit'] = np.nan

        # Grupo por jugador
        for pid, group in df.groupby('player_id'):
            group = group.sort_values('frame_idx')
            last_hit_time = 0
            time_accum = 0
            hit_times = []

            for i, row in group.iterrows():
                if row['player_hits_ball']:
                    time_since = time_accum
                    last_hit_time = 0
                    time_accum = 0
                else:
                    time_accum += row['duration']
                    time_since = time_accum
                hit_times.append(time_since)

        df.loc[group.index, 'time_since_last_hit'] = hit_times
        
        return df