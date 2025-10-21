# 🎾 Padel Vision Analytics

Sistema completo de análisis de partidos de pádel con **tracking de 4 jugadores**, detección de pelota, y generación automática de métricas avanzadas con **nombres reales** desde base de datos normalizada.

## ✨ Características Principales

- ✅ **Tracking robusto de 4 jugadores** con IDs estables
- ✅ **Nombres reales** integrados con base de datos normalizada
- ✅ **Detección de pelota** con interpolación automática
- ✅ **Métricas avanzadas**: velocidad, aceleración, distancias, golpeos
- ✅ **Sistema de persistencia** que mantiene identidad entre puntos
- ✅ **Recovery automático** cuando YOLO cambia IDs entre frames
- ✅ **Exportación a CSV** con 28 columnas de métricas
- ✅ **Aceleración GPU** con CUDA para detección rápida

## 🎯 Nuevo: Sistema de Tracking de 4 Jugadores

**Versión 2.0** - Octubre 2025

El sistema ahora detecta y trackea correctamente los **4 jugadores** en cada frame, asignando nombres reales desde la base de datos normalizada y manteniendo IDs estables incluso cuando YOLO cambia las asignaciones.

📚 **Documentación completa**: Ver [`docs/sistema_tracking_4_jugadores.md`](docs/sistema_tracking_4_jugadores.md)

### Resultados Típicos

Para un punto de ~248 frames:
- **993 registros** en CSV final (4 jugadores × 248 frames)
- **98% de frames** con los 4 jugadores detectados
- **Nombres correctos** en el 100% de los frames
- **Tiempo de procesamiento**: 12-15 min primera vez, ~5 seg con caché

---

## 📦 Estructura del Proyecto

```
padel-vision-analytics-light/
├── main_clean.ipynb              # 🎯 Notebook principal de análisis
├── normalize_database.py          # Script de normalización de BD
├── requirements.txt               # Dependencias Python
├── pyproject.toml                # Configuración del proyecto
│
├── src/
│   ├── trackers/
│   │   ├── player_tracker.py     # Detección YOLO de jugadores
│   │   ├── ball_tracker2.py      # Detección YOLO de pelota
│   │   └── court_tracker.py      # Anotaciones de cancha
│   ├── mini_court/
│   │   └── mini_court.py         # Proyección 2D top-down
│   ├── match_tools/
│   │   ├── match_analyzer.py     # 🆕 Análisis con nombres reales
│   │   ├── position_tracker.py   # 🆕 Sistema de persistencia
│   │   └── match_visualizer.py   # Visualización de resultados
│   └── models/
│       └── best_ball_detection.pt # Modelo YOLO de pelota
│
├── data/
│   ├── normalized/               # 🆕 Base de datos normalizada
│   │   ├── jugadores.csv
│   │   ├── partidos.csv
│   │   ├── puntos.csv
│   │   ├── participaciones_jugadores.csv
│   │   └── jugador_partido_posicion.csv
│   ├── mappings/                 # 🆕 Persistencia de jugadores
│   │   └── partido_XX_positions.json
│   ├── processed/
│   │   └── names/                # 🆕 CSVs finales con nombres
│   │       └── Partido_XX_Punto_YY_CON_NOMBRES.csv
│   ├── annotations/
│   │   └── Padel_annotations_XX_PUNTO_1.json
│   └── videos/
│       └── Partido_XX/
│           ├── PUNTO_1.mp4
│           ├── PUNTO_2.mp4
│           └── ...
│
├── stubs/                        # Caché de detecciones (.pkl)
│
├── docs/
│   ├── sistema_tracking_4_jugadores.md  # 🆕 Documentación completa
│   ├── normalizacion_base_datos.md
│   └── sistema_persistencia_jugadores.md
│
└── utils/
    ├── video_utils.py
    └── conversions.py
```

---

## ⚙️ Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/ljgarciac/padel-vision-analytics-light.git
cd padel-vision-analytics-light
```

### 2. Crear Entorno Virtual

```bash
python -m venv env
source env/bin/activate  # Linux/Mac
# o
.\env\Scripts\activate  # Windows
```

### 3. Instalar Dependencias

**Con GPU (CUDA 11.8 - Recomendado para RTX 3070)**:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
```

**Sin GPU (CPU)**:
```bash
pip install -r requirements.txt
```

### 4. Preparar Base de Datos

```bash
python normalize_database.py
```

**Output esperado**:
```
✅ Tablas generadas:
   - jugadores.csv (62 jugadores)
   - partidos.csv (30 partidos)
   - puntos.csv (180 puntos)
   - participaciones_jugadores.csv (240 participaciones)
   - jugador_partido_posicion.csv (120 posiciones)
```

---

## 🚀 Uso Rápido

### Análisis de un Punto

1. Abrir `main_clean.ipynb` en Jupyter/VS Code
2. Configurar partido y punto:
   ```python
   PARTIDO_NUM = 27
   PUNTO_NUM = 2
   ```
3. Ejecutar todas las celdas (Run All)
4. Resultado: `data/processed/names/Partido_27_Punto_2_CON_NOMBRES.csv`

### Salida Esperada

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

✅ DataFrame generado exitosamente
   📏 Dimensiones: 993 filas × 28 columnas

👥 Jugadores detectados (4):
   • Luis Jorge Garcia Camargo: 248 frames
   • Nicole Lizarazo: 248 frames
   • Nikol sofia avendaño: 248 frames
   • Valentina Alejandra Lopez Romero: 248 frames
```

---

## 📊 Métricas Calculadas (28 Columnas)

### Información de Frame
- `frame_idx`: Número de frame
- `duration`: Duración entre frames (s)
- `total_frames`: Total de frames del video
- `video_duration`: Duración total del video (s)

### Identificación de Jugador
- `player_id`: **Stable ID** (1-4, NO cambia)
- `player_name`: **Nombre real** del jugador
- `team`: Equipo (top/bottom)
- `zone`: Zona en cancha (left_box, right_box, back_court)

### Posiciones
- `ball_position_x/y`: Posición de la pelota (m)
- `player_position_x/y`: Posición del jugador (m)

### Distancias
- `distance_ball_to_net`: Distancia pelota → red (m)
- `distance_player_to_ball_m`: Distancia jugador → pelota (m)
- `distance_player_to_net_m`: Distancia jugador → red (m)
- `distance_player_to_teammate_m`: Distancia entre compañeros (m)

### Movimiento
- `player_displacement`: Desplazamiento entre frames (m)
- `player_speed_mps`: Velocidad instantánea (m/s)
- `player_acceleration_mps2`: Aceleración instantánea (m/s²)

### Pelota
- `ball_displacement`: Desplazamiento de pelota (m)
- `ball_speed_mps`: Velocidad de pelota (m/s)

### Eventos
- `player_hits_ball`: Booleano, ¿golpeó la pelota?
- `time_since_last_hit`: Tiempo desde último golpe (s)

---

## 🧠 Tecnologías

- **YOLOv8** (`ultralytics`) - Detección de objetos
- **PyTorch** con CUDA - Aceleración GPU
- **OpenCV** (`cv2`) - Procesamiento de video
- **Pandas** - Análisis de datos
- **NumPy** - Operaciones numéricas
- **Homografía** (`cv2.findHomography`) - Proyección 2D

---

## � Documentación

- **[Sistema de Tracking de 4 Jugadores](docs/sistema_tracking_4_jugadores.md)** - 🆕 Documentación completa del sistema
- **[Normalización de Base de Datos](docs/normalizacion_base_datos.md)** - Estructura de BD normalizada
- **[Sistema de Persistencia](docs/sistema_persistencia_jugadores.md)** - Cómo funciona el tracking por posición

---

## 🔧 Troubleshooting

### Solo aparece 1 jugador en el CSV

**Solución**:
```bash
# 1. Actualizar código
git pull origin main

# 2. Limpiar caches
Remove-Item "data\mappings\*.json"
Remove-Item "stubs\*.pkl"

# 3. Re-ejecutar desde PASO 7 en el notebook
```

### YOLO muy lento (sin GPU)

**Verificar CUDA**:
```python
import torch
print(f"CUDA disponible: {torch.cuda.is_available()}")
print(f"Dispositivo: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}")
```

**Si no detecta GPU**, reinstalar PyTorch con CUDA:
```bash
pip uninstall torch torchvision torchaudio
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Jugador "Unknown_XXX"

**Normal en 1-2 frames**. Si es persistente:
1. Verificar anotaciones de cancha
2. Revisar que los 4 jugadores estén visibles en el frame
3. Consultar [`docs/sistema_tracking_4_jugadores.md`](docs/sistema_tracking_4_jugadores.md#troubleshooting)

---

## 📌 Roadmap

### Completado ✅
- [x] Tracking de 4 jugadores con nombres reales
- [x] Sistema de persistencia por posición
- [x] Integración con BD normalizada
- [x] Aceleración GPU
- [x] Exportación a CSV completo

### En Desarrollo 🔄
- [ ] Clasificación automática de golpes (smash, bandeja, volea)
- [ ] Detección de eventos por audio
- [ ] Mapas de calor por jugador
- [ ] Dashboard interactivo
- [ ] API REST para análisis

---

## 📄 Licencia

Este proyecto es parte del trabajo académico de la Universidad de La Sabana.

---

## 👥 Autores

- **Jorge García** - Desarrollo inicial
- **Luis Ramírez** - Sistema de tracking de 4 jugadores (v2.0)

---

## 🙏 Agradecimientos

- Universidad de La Sabana - Sexto Semestre
- Curso: Analítica de Datos
- Año: 2025

---

## 📞 Contacto

Para preguntas o sugerencias, abrir un issue en GitHub o contactar a través del repositorio.

---

**Última actualización**: Octubre 21, 2025 - Sistema de tracking de 4 jugadores implementado y funcionando al 100%  
