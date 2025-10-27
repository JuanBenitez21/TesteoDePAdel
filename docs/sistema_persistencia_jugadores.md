# 🎯 Sistema de Persistencia de Jugadores por Posición

**Fecha:** Octubre 20, 2025  
**Módulo:** `src/match_tools/position_tracker.py`

---

## 📋 Índice

1. [Problema a Resolver](#problema-a-resolver)
2. [Solución Implementada](#solución-implementada)
3. [Arquitectura del Sistema](#arquitectura-del-sistema)
4. [Uso del Sistema](#uso-del-sistema)
5. [Integración con MatchAnalyzer](#integración-con-matchanalyzer)
6. [Archivos Generados](#archivos-generados)
7. [Ejemplos Prácticos](#ejemplos-prácticos)

---

## ❌ Problema a Resolver

### El Problema de YOLO con IDs Inconsistentes

**YOLO (You Only Look Once)** es el modelo de detección de objetos utilizado para identificar jugadores en el video. Sin embargo, tiene una **limitación crítica**:

#### ⚠️ Problema:
```
Frame 1:  ID=1  → Nicole Lizarazo
Frame 2:  ID=1  → Nicole Lizarazo
Frame 3:  ID=1  → Nicole Lizarazo
Frame 4:  ❌ YOLO pierde detección (jugador oculto momentáneamente)
Frame 5:  ID=5  → Nicole Lizarazo  ⚠️ NUEVO ID! (era 1, ahora es 5)
Frame 6:  ID=5  → Nicole Lizarazo
Frame 7:  ID=5  → Nicole Lizarazo
```

#### 📊 Impacto en CSV Final:

Archivo generado SIN sistema de persistencia:
```csv
frame_idx,player_id,player_name,team
0,1,Player_1,top
1,1,Player_1,top
2,1,Player_1,top
3,1,Player_1,top
4,5,Player_5,top  ⚠️ Mismo jugador pero diferente ID
5,5,Player_5,top
6,5,Player_5,top
```

**Problemas:**
- ❌ Nicole Lizarazo aparece con 2 IDs diferentes (1 y 5)
- ❌ Imposible hacer análisis de un jugador específico
- ❌ Estadísticas fragmentadas
- ❌ No hay nombres reales, solo "Player_X"

---

## ✅ Solución Implementada

### Enfoque: Persistencia Basada en Posiciones Fijas

**Observación clave en pádel:**  
🎾 **Las posiciones de los jugadores son FIJAS durante todo el partido.**

```
Campo de Pádel:
┌─────────────────────────────┐
│                             │
│  👤 Nicole    👤 Valentina  │  ← Equipo 1 (top)
│   (izq)         (der)       │
│                             │
│ ═══════════RED═══════════   │
│                             │
│  👤 Luis      👤 Nikol      │  ← Equipo 2 (bottom)
│   (izq)         (der)       │
│                             │
└─────────────────────────────┘
```

### Lógica del Sistema:

1. **Primer Frame:** Detectar 4 jugadores + clasificar sus posiciones
2. **Mapeo Fijo:** Crear diccionario `{posición → jugador}`
3. **Persistencia:** Guardar en JSON por partido
4. **Frames Siguientes:** Cuando YOLO cambia IDs, usar posición para identificar al jugador correcto

---

## 🏗️ Arquitectura del Sistema

### Componentes

```
┌───────────────────────────────────────────────────────┐
│         YOLO Player Detection                         │
│   (IDs inconsistentes: 1,2,3,4 → 5,6,7,8)           │
└───────────────┬───────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────┐
│     PositionBasedPlayerTracker                        │
│  • Clasifica posición (top/bottom, left/right)       │
│  • Mapea posición → jugador de BD normalizada        │
│  • Asigna Stable ID (1-4)                            │
└───────────────┬───────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────┐
│     Archivo de Persistencia JSON                      │
│     data/mappings/partido_27_positions.json           │
│  {                                                    │
│    "top_left": {                                      │
│      "stable_id": 2,                                  │
│      "id_jugador": 24,                                │
│      "nombre_jugador": "Nicole Lizarazo",            │
│      "equipo": 1,                                     │
│      "posicion_bd": "IZQUIERDA",                     │
│      "current_yolo_id": 1                            │
│    }                                                  │
│  }                                                    │
└───────────────┬───────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────┐
│         MatchAnalyzer (Integrado)                     │
│  • Recibe detecciones remapeadas                     │
│  • Usa Stable IDs en lugar de YOLO IDs              │
│  • Agrega nombres reales en CSV final                │
└───────────────────────────────────────────────────────┘
```

### Clase Principal: `PositionBasedPlayerTracker`

```python
class PositionBasedPlayerTracker:
    """
    Tracker de jugadores basado en posiciones fijas en el campo.
    """
    
    def __init__(self, partido_num: int):
        """Inicializa tracker para un partido específico"""
        
    def _classify_position(self, bbox, frame_height, frame_width):
        """Clasifica posición: (top/bottom, left/right)"""
        
    def initialize_from_first_frame(self, player_detections, frame_shape):
        """Inicializa mapeo usando primer frame + BD normalizada"""
        
    def remap_detections(self, detections, frame_shape):
        """Remapea YOLO IDs → Stable IDs basándose en posición"""
        
    def get_player_name(self, stable_id):
        """Obtiene nombre real del jugador por Stable ID"""
```

---

## 🚀 Uso del Sistema

### Paso 1: Normalizar Base de Datos (Ya hecho)

```bash
python normalize_database.py
```

Esto genera:
- `data/normalized/jugadores.csv`
- `data/normalized/participaciones_jugadores.csv`
- `data/normalized/jugador_partido_posicion.csv`

### Paso 2: Análisis de Video con Persistencia

```python
from src.match_tools import MatchAnalyzer
from utils import read_video

# Leer video
video_frames, total_frames, fps, duration = read_video("data/videos/Partido_27/PUNTO_1.mp4")
frame_shape = video_frames[0].shape  # (height, width, channels)

# Detectar jugadores (YOLO)
player_detections = player_tracker.detect_frames(video_frames)

# Proyectar al minicourt
projected_metadata = mini_court.get_projected_metadata()

# 🌟 Crear MatchAnalyzer con sistema de persistencia
analyzer = MatchAnalyzer(
    projected_metadata,
    fps=fps,
    video_duration=duration,
    partido_num=27,  # ⭐ Activar persistencia
    player_detections=player_detections,  # ⭐ Detecciones completas
    frame_shape=frame_shape  # ⭐ Shape del frame
)

# Generar CSV con nombres correctos
df = analyzer.get_data_frame()
df.to_csv("data/processed/Partido_27_Punto_1_CON_NOMBRES.csv", index=False)
```

### Paso 3: Verificar Resultado

```python
print(df[['frame_idx', 'player_id', 'player_name', 'team']].head(20))
```

**Salida:**
```
   frame_idx  player_id                      player_name  team
0          0          1        Luis Jorge Garcia Camargo  bottom
1          0          2                   Nicole Lizarazo  top
2          0          3            Nikol sofia avendaño  bottom
3          0          4  Valentina Alejandra Lopez Romero  top
4          1          1        Luis Jorge Garcia Camargo  bottom
5          1          2                   Nicole Lizarazo  top
6          1          3            Nikol sofia avendaño  bottom
7          1          4  Valentina Alejandra Lopez Romero  top
...
```

✅ **IDs estables (1-4) + Nombres reales!**

---

## 🔗 Integración con MatchAnalyzer

### Modificaciones en `match_analyzer.py`

#### 1. Importación
```python
from .position_tracker import PositionBasedPlayerTracker
```

#### 2. Inicialización en `__init__`
```python
def __init__(self, minicourt_metadata, **kwargs):
    # ... código existente ...
    
    # Sistema de persistencia por posición
    self.partido_num = kwargs.get("partido_num", None)
    self.position_tracker = None
    self.use_position_tracking = self.partido_num is not None
    
    if self.use_position_tracking:
        self.position_tracker = PositionBasedPlayerTracker(self.partido_num)
        
        # Inicializar desde primer frame
        player_detections = kwargs.get("player_detections", None)
        frame_shape = kwargs.get("frame_shape", None)
        
        if player_detections and frame_shape:
            first_frame_dict = {}
            for player_id, bbox in player_detections[0].items():
                first_frame_dict[player_id] = bbox
            
            self.position_tracker.initialize_from_first_frame(
                first_frame_dict, frame_shape
            )
            
            # Aplicar remapeo a todos los frames
            self._apply_position_remapping(frame_shape)
```

#### 3. Método `_apply_position_remapping`
```python
def _apply_position_remapping(self, frame_shape):
    """Aplica remapeo basado en posiciones a todos los frames"""
    for frame in self.normalized_metadata:
        # ... lógica de remapeo ...
        frame['players'] = new_players  # Con stable IDs
```

#### 4. Método `get_player_name`
```python
def get_player_name(self, player_id):
    """Obtiene nombre real del jugador"""
    if self.position_tracker:
        return self.position_tracker.get_player_name(player_id)
    return f"Player_{player_id}"
```

#### 5. Modificación en `get_data_frame`
```python
row = {
    "frame_idx": frame_idx,
    "player_id": player_id,
    "player_name": self.get_player_name(player_id),  # ⭐ NOMBRE REAL
    "team": player_metrics.get("team"),
    # ... resto de campos ...
}
```

---

## 📁 Archivos Generados

### 1. Archivo de Persistencia por Partido

**Ubicación:** `data/mappings/partido_{num}_positions.json`

**Ejemplo:** `partido_27_positions.json`
```json
{
  "bottom_left": {
    "id_jugador": 18,
    "nombre_jugador": "Luis Jorge Garcia Camargo",
    "equipo": 2,
    "posicion_bd": "IZQUIERDA",
    "stable_id": 1,
    "current_yolo_id": 3,
    "bbox_reference": [400, 700, 500, 900]
  },
  "top_left": {
    "id_jugador": 24,
    "nombre_jugador": "Nicole Lizarazo",
    "equipo": 1,
    "posicion_bd": "IZQUIERDA",
    "stable_id": 2,
    "current_yolo_id": 1,
    "bbox_reference": [400, 200, 500, 400]
  },
  "bottom_right": {
    "id_jugador": 26,
    "nombre_jugador": "Nikol sofia avendaño",
    "equipo": 2,
    "posicion_bd": "DERECHA",
    "stable_id": 3,
    "current_yolo_id": 4,
    "bbox_reference": [1400, 700, 1500, 900]
  },
  "top_right": {
    "id_jugador": 36,
    "nombre_jugador": "Valentina Alejandra Lopez Romero",
    "equipo": 1,
    "posicion_bd": "DERECHA",
    "stable_id": 4,
    "current_yolo_id": 2,
    "bbox_reference": [1400, 200, 1500, 400]
  }
}
```

**Campos:**
- `id_jugador`: ID de la BD normalizada
- `nombre_jugador`: Nombre completo del jugador
- `equipo`: 1 (top) o 2 (bottom)
- `posicion_bd`: IZQUIERDA o DERECHA
- `stable_id`: ID estable (1-4)
- `current_yolo_id`: Último YOLO ID detectado (puede cambiar)
- `bbox_reference`: Bounding box de referencia del primer frame

### 2. CSV de Análisis con Nombres

**Ubicación:** `data/processed/names/Partido_{num}_Punto_{num}.csv`

**Columnas principales:**
```csv
frame_idx,player_id,player_name,team,zone,distance_player_to_ball_m,...
0,1,Luis Jorge Garcia Camargo,bottom,back_court,5.23,...
0,2,Nicole Lizarazo,top,left_box,3.45,...
0,3,Nikol sofia avendaño,bottom,right_box,8.12,...
0,4,Valentina Alejandra Lopez Romero,top,back_court,6.78,...
```

**✅ Ventajas:**
- ✓ IDs estables (no cambian)
- ✓ Nombres reales en cada fila
- ✓ Fácil filtrar por jugador: `df[df['player_name'] == 'Nicole Lizarazo']`
- ✓ Estadísticas correctas por jugador

---

## 💡 Ejemplos Prácticos

### Ejemplo 1: Procesar un Punto Completo

```python
import cv2
from utils import read_video, save_video
from src.trackers import PlayerTracker, BallTracker
from src.mini_court import MiniCourt
from src.match_tools import MatchAnalyzer, MatchVisualizer

# 1. Configuración
input_video = "data/videos/Partido_27/PUNTO_1.mp4"
court_annotations_file = "data/annotations/Padel_annotations_27_PUNTO_1.json"
output_csv = "data/processed/names/Partido_27_Punto_1.csv"
partido_num = 27

# 2. Leer video
video_frames, total_frames, fps, duration = read_video(input_video)
frame_shape = video_frames[0].shape

# 3. Cargar anotaciones de cancha
with open(court_annotations_file) as f:
    court_annotations = json.load(f)

# 4. Detectar jugadores
player_tracker = PlayerTracker(model_path="yolov8x", court_annotations=court_annotations)
player_detections = player_tracker.detect_frames(video_frames)

# 5. Detectar pelota
ball_tracker = BallTracker(
    model_path="src/models/best_ball_detection.pt",
    court_annotations=court_annotations
)
ball_detections = ball_tracker.detect_frames(video_frames, player_detections=player_detections)
ball_detections = ball_tracker.interpolate_ball_positions(ball_detections)

# 6. Proyectar al minicourt
mini_court = MiniCourt(
    frame=video_frames[0],
    court_annotations=court_annotations,
    player_detections=player_detections,
    ball_detections=ball_detections
)
projected_metadata = mini_court.get_projected_metadata()

# 7. 🌟 Analizar CON PERSISTENCIA 🌟
analyzer = MatchAnalyzer(
    projected_metadata,
    fps=fps,
    video_duration=duration,
    partido_num=partido_num,  # ⭐
    player_detections=player_detections,  # ⭐
    frame_shape=frame_shape  # ⭐
)

# 8. Generar CSV con nombres reales
df = analyzer.get_data_frame()
df.to_csv(output_csv, index=False)

print(f"✅ CSV generado: {output_csv}")
print(f"📊 Columnas: {df.columns.tolist()}")
print(f"\n👥 Jugadores detectados:")
print(df[['player_id', 'player_name']].drop_duplicates())
```

### Ejemplo 2: Verificar Mapeo de un Partido

```python
from src.match_tools import PositionBasedPlayerTracker

# Cargar tracker de un partido
tracker = PositionBasedPlayerTracker(partido_num=27)

# Ver resumen
tracker.print_mapping_summary()

# Obtener todos los jugadores
players = tracker.get_all_players()
for stable_id, info in players.items():
    print(f"ID {stable_id}: {info['nombre']} ({info['posicion']})")
```

**Salida:**
```
======================================================================
📊 RESUMEN DE MAPEO - PARTIDO 27
======================================================================

Stable ID    Posición        Nombre                         ID BD
----------------------------------------------------------------------
1            bottom_left     Luis Jorge Garcia Camargo      18
2            top_left        Nicole Lizarazo                24
3            bottom_right    Nikol sofia avendaño           26
4            top_right       Valentina Alejandra Lopez Romero 36
======================================================================
```

### Ejemplo 3: Estadísticas por Jugador

```python
import pandas as pd

df = pd.read_csv("data/processed/names/Partido_27_Punto_1.csv")

# Estadísticas de Nicole Lizarazo
nicole_data = df[df['player_name'] == 'Nicole Lizarazo']

stats = {
    'Frames totales': len(nicole_data),
    'Golpeos': nicole_data['player_hits_ball'].sum(),
    'Distancia promedio a pelota': nicole_data['distance_player_to_ball_m'].mean(),
    'Distancia promedio a red': nicole_data['distance_player_to_net_m'].mean(),
    'Velocidad promedio': nicole_data['player_speed_mps'].mean()
}

print("📊 Estadísticas de Nicole Lizarazo:")
for key, value in stats.items():
    print(f"   {key}: {value:.2f}" if isinstance(value, float) else f"   {key}: {value}")
```

---

## 🔧 Configuración y Parámetros

### Parámetros de `MatchAnalyzer`

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `minicourt_metadata` | list | ✅ | Metadata proyectada por MiniCourt |
| `fps` | float | ❌ | Frames por segundo (default: 30) |
| `video_duration` | float | ❌ | Duración del video en segundos |
| `partido_num` | int | ⭐ | Número del partido (activa persistencia) |
| `player_detections` | list | ⭐ | Detecciones de jugadores (todos los frames) |
| `frame_shape` | tuple | ⭐ | (height, width, channels) del frame |

⭐ = Requerido para activar sistema de persistencia

---

## 📊 Comparación: Antes vs Después

### ❌ Antes (Sin Persistencia)

**CSV Generado:**
```csv
frame_idx,player_id,player_name
0,1,Player_1
1,1,Player_1
2,1,Player_1
3,5,Player_5  ← Mismo jugador, ID diferente
4,5,Player_5
5,8,Player_8  ← Mismo jugador, ID diferente OTRA VEZ
```

**Problemas:**
- ❌ 1 jugador con 3 IDs diferentes (1, 5, 8)
- ❌ Sin nombres reales
- ❌ Imposible hacer estadísticas consistentes

### ✅ Después (Con Persistencia)

**CSV Generado:**
```csv
frame_idx,player_id,player_name
0,2,Nicole Lizarazo
1,2,Nicole Lizarazo
2,2,Nicole Lizarazo
3,2,Nicole Lizarazo
4,2,Nicole Lizarazo
5,2,Nicole Lizarazo
```

**Beneficios:**
- ✅ ID estable (siempre 2)
- ✅ Nombre real en cada fila
- ✅ Estadísticas consistentes
- ✅ Fácil análisis por jugador

---

## 🎯 Ventajas del Sistema

### 1. Robustez ante Fallos de YOLO
- ✅ Si YOLO pierde un jugador, el sistema lo reconoce por posición
- ✅ Mantiene consistencia de IDs durante todo el partido

### 2. Integración con BD Normalizada
- ✅ Usa la FK única de la tabla `jugador_partido_posicion`
- ✅ Nombres reales desde la base de datos

### 3. Persistencia entre Ejecuciones
- ✅ Archivo JSON guardado por partido
- ✅ No necesita recalcular en cada ejecución

### 4. Escalabilidad
- ✅ Funciona para cualquier partido con 4 jugadores
- ✅ Fácil extender a múltiples puntos del mismo partido

### 5. Debugging Simplificado
- ✅ Logs claros de remapeos
- ✅ Resumen visual del mapeo
- ✅ Fácil verificar corrección

---

## 🚨 Limitaciones y Consideraciones

### 1. Requiere Primer Frame Válido
- ⚠️ Los 4 jugadores deben estar visibles en el primer frame
- ⚠️ Si falta alguno, el sistema no inicializará correctamente

### 2. Posiciones Fijas
- ⚠️ Asume que jugadores no cambian de posición durante el partido
- ⚠️ En pádel esto es válido, pero en otros deportes puede no serlo

### 3. Dependencia de BD Normalizada
- ⚠️ Requiere ejecutar `normalize_database.py` primero
- ⚠️ Si la BD no tiene el partido, el sistema falla

### 4. Clasificación por Cuadrantes
- ⚠️ Usa división simple del frame en 4 cuadrantes
- ⚠️ Si jugadores están muy cerca de los bordes, puede haber error

---

## 🔮 Mejoras Futuras

### 1. Tracking por Características Visuales
- Usar embeddings de apariencia (color de ropa, etc.)
- Combinar con posición para mayor robustez

### 2. Re-inicialización Automática
- Si un jugador no se detecta por mucho tiempo, re-inicializar

### 3. Validación Cruzada
- Verificar que los nombres del CSV coinciden con detecciones reales
- Alertar si hay inconsistencias

### 4. Dashboard de Monitoreo
- Visualización en tiempo real del mapeo
- Indicadores de calidad de tracking

---

## 📞 Soporte y Referencias

### Archivos Clave

| Archivo | Ubicación | Descripción |
|---------|-----------|-------------|
| `position_tracker.py` | `src/match_tools/` | Clase principal del sistema |
| `match_analyzer.py` | `src/match_tools/` | Integración con MatchAnalyzer |
| `normalize_database.py` | raíz del proyecto | Script de normalización de BD |
| `partido_{num}_positions.json` | `data/mappings/` | Persistencia por partido |

### Documentación Relacionada

- `docs/normalizacion_base_datos.md` - Documentación de BD normalizada
- `README.md` - Documentación general del proyecto

---

**Última actualización:** Octubre 20, 2025  
**Versión:** 1.0
