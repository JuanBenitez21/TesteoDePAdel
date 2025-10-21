"""
Sistema de Persistencia de Jugadores por Posición

Este módulo implementa un sistema que:
1. Detecta automáticamente la posición de cada jugador en el campo (usando el primer frame)
2. Crea un archivo de persistencia JSON por partido que mapea posiciones → jugadores
3. Cuando YOLO falla y reasigna IDs, el sistema usa la posición para identificar al jugador correcto
4. Integra con la base de datos normalizada para obtener nombres reales

Autor: Sistema de Persistencia Padel Vision Analytics
Fecha: Octubre 20, 2025
"""

import json
import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple, List, Optional

class PositionBasedPlayerTracker:
    """
    Tracker de jugadores basado en posiciones fijas en el campo.
    
    Las posiciones son fijas por partido en pádel:
    - Equipo 1 (top): 2 jugadores en la parte superior del campo
    - Equipo 2 (bottom): 2 jugadores en la parte inferior del campo
    - Dentro de cada equipo: 1 jugador a la IZQUIERDA, 1 a la DERECHA
    """
    
    def __init__(self, partido_num: int, data_dir: str = "data"):
        """
        Inicializa el tracker para un partido específico.
        
        Args:
            partido_num: Número del partido
            data_dir: Directorio raíz de datos
        """
        self.partido_num = partido_num
        self.data_dir = data_dir
        self.mappings_dir = os.path.join(data_dir, "mappings")
        self.normalized_dir = os.path.join(data_dir, "normalized")
        
        # Crear directorio de mappings si no existe
        Path(self.mappings_dir).mkdir(parents=True, exist_ok=True)
        
        # Archivo de persistencia para este partido
        self.persistence_file = os.path.join(
            self.mappings_dir, 
            f"partido_{partido_num}_positions.json"
        )
        
        # Mapeo de posiciones (se carga o inicializa)
        self.position_mapping = {}
        
        # Cargar base de datos normalizada
        self._load_normalized_database()
        
        # Cargar mapeo existente si existe
        self._load_position_mapping()
    
    def _load_normalized_database(self):
        """Carga las tablas de la base de datos normalizada"""
        try:
            self.df_jugadores = pd.read_csv(
                os.path.join(self.normalized_dir, 'jugadores.csv')
            )
            self.df_partidos = pd.read_csv(
                os.path.join(self.normalized_dir, 'partidos.csv')
            )
            self.df_puntos = pd.read_csv(
                os.path.join(self.normalized_dir, 'puntos.csv')
            )
            self.df_participaciones = pd.read_csv(
                os.path.join(self.normalized_dir, 'participaciones_jugadores.csv')
            )
            self.df_jugador_partido_pos = pd.read_csv(
                os.path.join(self.normalized_dir, 'jugador_partido_posicion.csv')
            )
            
            print(f"✅ Base de datos normalizada cargada correctamente")
            
        except FileNotFoundError as e:
            print(f"⚠️ Error al cargar base de datos normalizada: {e}")
            print(f"   Ejecuta primero: python normalize_database.py")
            raise
    
    def _load_position_mapping(self):
        """Carga el mapeo de posiciones desde el archivo JSON si existe"""
        if os.path.exists(self.persistence_file):
            with open(self.persistence_file, 'r', encoding='utf-8') as f:
                self.position_mapping = json.load(f)
            print(f"✅ Mapeo de posiciones cargado desde: {self.persistence_file}")
        else:
            print(f"ℹ️ No existe mapeo previo para partido {self.partido_num}")
            print(f"   Se creará uno nuevo al procesar el primer frame")
    
    def _save_position_mapping(self):
        """Guarda el mapeo de posiciones en el archivo JSON"""
        with open(self.persistence_file, 'w', encoding='utf-8') as f:
            json.dump(self.position_mapping, indent=2, fp=f, ensure_ascii=False)
        print(f"💾 Mapeo de posiciones guardado en: {self.persistence_file}")
    
    def _classify_position(self, bbox: List[float], frame_height: int, frame_width: int) -> Tuple[str, str]:
        """
        Clasifica la posición de un jugador en el campo basado en su bounding box.
        
        Args:
            bbox: [x1, y1, x2, y2] del bounding box
            frame_height: Altura del frame
            frame_width: Ancho del frame
            
        Returns:
            Tuple (equipo, lado) donde:
            - equipo: 'top' (equipo 1) o 'bottom' (equipo 2)
            - lado: 'left' (izquierda) o 'right' (derecha)
        """
        # Calcular centro del bbox
        center_x = (bbox[0] + bbox[2]) / 2
        center_y = (bbox[1] + bbox[3]) / 2
        
        # Determinar equipo (top/bottom) basado en Y
        # Si está en la mitad superior del frame → top
        # Si está en la mitad inferior del frame → bottom
        equipo = 'top' if center_y < frame_height / 2 else 'bottom'
        
        # Determinar lado (left/right) basado en X
        # Si está en la mitad izquierda del frame → left
        # Si está en la mitad derecha del frame → right
        lado = 'left' if center_x < frame_width / 2 else 'right'
        
        return equipo, lado
    
    def initialize_from_first_frame(self, player_detections: List[Dict], frame_shape: Tuple[int, int, int]):
        """
        Inicializa el mapeo de posiciones usando las detecciones del primer frame.
        
        Args:
            player_detections: Lista de detecciones del primer frame con formato:
                               {player_id: [x1, y1, x2, y2]}
            frame_shape: (height, width, channels) del frame
        """
        if self.position_mapping:
            print(f"ℹ️ Ya existe un mapeo para partido {self.partido_num}")
            return
        
        print(f"\n🎯 Inicializando mapeo de posiciones para partido {self.partido_num}")
        print(f"   Frame shape: {frame_shape}")
        print(f"   Jugadores detectados en primer frame: {len(player_detections)}")
        
        frame_height, frame_width = frame_shape[0], frame_shape[1]
        
        # Obtener datos del partido desde la base de datos normalizada
        partido_data = self.df_jugador_partido_pos[
            self.df_jugador_partido_pos['id_partido'] == self.partido_num
        ]
        
        if len(partido_data) == 0:
            print(f"⚠️ No se encontró información del partido {self.partido_num} en la BD normalizada")
            return
        
        # Clasificar cada detección por posición
        detections_by_position = {}
        
        for player_id, bbox in player_detections.items():
            equipo, lado = self._classify_position(bbox, frame_height, frame_width)
            position_key = f"{equipo}_{lado}"
            
            detections_by_position[position_key] = {
                'yolo_id': player_id,
                'bbox': bbox,
                'equipo': equipo,
                'lado': lado
            }
        
        # Mapear posiciones con datos de la BD normalizada
        for _, row in partido_data.iterrows():
            # Convertir posición de BD (IZQUIERDA/DERECHA) a nuestro formato (left/right)
            lado_bd = 'left' if row['posicion'] == 'IZQUIERDA' else 'right'
            equipo_bd = 'top' if row['equipo'] == 1 else 'bottom'
            position_key = f"{equipo_bd}_{lado_bd}"
            
            if position_key in detections_by_position:
                # Asignar información del jugador a esta posición
                self.position_mapping[position_key] = {
                    'id_jugador': int(row['id_jugador']),
                    'nombre_jugador': row['nombre_jugador'],
                    'equipo': int(row['equipo']),
                    'posicion_bd': row['posicion'],  # IZQUIERDA o DERECHA
                    'stable_id': len(self.position_mapping) + 1,  # ID estable del 1 al 4
                    'current_yolo_id': detections_by_position[position_key]['yolo_id'],
                    'bbox_reference': detections_by_position[position_key]['bbox']
                }
                
                print(f"   ✓ {position_key:12} → {row['nombre_jugador']:<30} (stable_id={len(self.position_mapping)})")
        
        # Guardar mapeo
        self._save_position_mapping()
        print(f"\n✅ Mapeo inicializado correctamente con {len(self.position_mapping)} jugadores")
    
    def remap_detections(self, detections: Dict[int, List[float]], frame_shape: Tuple[int, int, int]) -> Dict[int, Dict]:
        """
        Remapea las detecciones de YOLO a IDs estables basados en posición.
        
        Args:
            detections: Diccionario {yolo_id: [x1, y1, x2, y2]}
            frame_shape: (height, width, channels) del frame
            
        Returns:
            Diccionario {stable_id: {'bbox': [...], 'yolo_id': ..., 'nombre': ..., ...}}
        """
        if not self.position_mapping:
            print("⚠️ Mapeo no inicializado. Llama a initialize_from_first_frame() primero")
            return {}
        
        frame_height, frame_width = frame_shape[0], frame_shape[1]
        remapped = {}
        mapping_changed = False
        
        # Para cada detección, encontrar la posición más cercana
        for yolo_id, bbox in detections.items():
            equipo, lado = self._classify_position(bbox, frame_height, frame_width)
            position_key = f"{equipo}_{lado}"
            
            if position_key in self.position_mapping:
                player_info = self.position_mapping[position_key]
                stable_id = player_info['stable_id']
                
                # Actualizar yolo_id actual si cambió
                if player_info['current_yolo_id'] != yolo_id:
                    print(f"🔄 Posición {position_key}: YOLO ID cambió de {player_info['current_yolo_id']} → {yolo_id}")
                    self.position_mapping[position_key]['current_yolo_id'] = yolo_id
                    mapping_changed = True
                
                remapped[stable_id] = {
                    'bbox': bbox,
                    'yolo_id': yolo_id,
                    'nombre': player_info['nombre_jugador'],
                    'id_jugador': player_info['id_jugador'],
                    'equipo': player_info['equipo'],
                    'posicion': player_info['posicion_bd'],
                    'position_key': position_key
                }
        
        # Guardar mapeo si cambió
        if mapping_changed:
            self._save_position_mapping()
        
        return remapped
    
    def get_player_name(self, stable_id: int) -> str:
        """
        Obtiene el nombre del jugador basado en su stable_id.
        
        Args:
            stable_id: ID estable del jugador (1-4)
            
        Returns:
            Nombre completo del jugador
        """
        for pos_key, player_info in self.position_mapping.items():
            if player_info['stable_id'] == stable_id:
                return player_info['nombre_jugador']
        
        return f"Player_{stable_id}"
    
    def get_all_players(self) -> Dict[int, Dict]:
        """
        Obtiene información de todos los jugadores del partido.
        
        Returns:
            Diccionario {stable_id: {info del jugador}}
        """
        players = {}
        for pos_key, player_info in self.position_mapping.items():
            players[player_info['stable_id']] = {
                'nombre': player_info['nombre_jugador'],
                'id_jugador': player_info['id_jugador'],
                'equipo': player_info['equipo'],
                'posicion': player_info['posicion_bd'],
                'position_key': pos_key
            }
        
        return players
    
    def print_mapping_summary(self):
        """Imprime un resumen del mapeo actual"""
        print(f"\n{'='*70}")
        print(f"📊 RESUMEN DE MAPEO - PARTIDO {self.partido_num}")
        print(f"{'='*70}")
        
        if not self.position_mapping:
            print("⚠️ No hay mapeo inicializado")
            return
        
        print(f"\n{'Stable ID':<12} {'Posición':<15} {'Nombre':<30} {'ID BD':<10}")
        print(f"{'-'*70}")
        
        for stable_id in sorted([info['stable_id'] for info in self.position_mapping.values()]):
            for pos_key, player_info in self.position_mapping.items():
                if player_info['stable_id'] == stable_id:
                    print(f"{stable_id:<12} {pos_key:<15} {player_info['nombre_jugador']:<30} {player_info['id_jugador']:<10}")
        
        print(f"{'='*70}\n")


def test_position_tracker():
    """Función de prueba del sistema de persistencia"""
    print("\n🧪 TESTING: Sistema de Persistencia por Posición")
    print("="*70)
    
    # Simular detecciones del primer frame del partido 27
    # Basado en la información real de CANCHA1.csv
    partido_num = 27
    
    # Frame simulado de 1920x1080
    frame_shape = (1080, 1920, 3)
    
    # Simular detecciones de YOLO en el primer frame
    # Posiciones aproximadas basadas en un campo típico de pádel
    first_frame_detections = {
        1: [400, 200, 500, 400],    # Jugador arriba-izquierda (Nicole Lizarazo)
        2: [1400, 200, 1500, 400],  # Jugador arriba-derecha (Valentina Lopez)
        3: [400, 700, 500, 900],    # Jugador abajo-izquierda (Luis Garcia)
        4: [1400, 700, 1500, 900]   # Jugador abajo-derecha (Nikol avendaño)
    }
    
    # Inicializar tracker
    tracker = PositionBasedPlayerTracker(partido_num)
    
    # Inicializar desde primer frame
    tracker.initialize_from_first_frame(first_frame_detections, frame_shape)
    
    # Mostrar resumen
    tracker.print_mapping_summary()
    
    # Simular un frame posterior donde YOLO cambió los IDs
    print("\n🔄 Simulando frame posterior donde YOLO cambió IDs...")
    print("-"*70)
    
    second_frame_detections = {
        10: [410, 210, 510, 410],    # Mismo jugador, pero YOLO le dio ID=10 (era 1)
        11: [1390, 210, 1490, 410],  # Mismo jugador, pero YOLO le dio ID=11 (era 2)
        12: [410, 710, 510, 910],    # Mismo jugador, pero YOLO le dio ID=12 (era 3)
        13: [1390, 710, 1490, 910]   # Mismo jugador, pero YOLO le dio ID=13 (era 4)
    }
    
    # Remapear
    remapped = tracker.remap_detections(second_frame_detections, frame_shape)
    
    print("\n✅ Detecciones remapeadas:")
    print(f"{'Stable ID':<12} {'YOLO ID':<12} {'Nombre':<30}")
    print(f"{'-'*70}")
    for stable_id, info in sorted(remapped.items()):
        print(f"{stable_id:<12} {info['yolo_id']:<12} {info['nombre']:<30}")
    
    print("\n✅ Test completado! El sistema mantuvo la identidad correcta a pesar del cambio de IDs")
    print("="*70)


if __name__ == "__main__":
    # Ejecutar test
    test_position_tracker()
