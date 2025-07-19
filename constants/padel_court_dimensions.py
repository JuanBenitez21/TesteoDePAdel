# Dimensiones oficiales del campo de pádel (en metros)
PADEL_COURT_WIDTH = 10.0     # metros
PADEL_COURT_LENGTH = 20.0    # metros

# Cuadro de servicio
SERVICE_BOX_WIDTH = 5.0
SERVICE_BOX_LENGTH = 7.0    # desde red hasta línea de saque

# Cuadro de servicio
SERVICE_BOX_WIDTH = 5.0
SERVICE_BOX_LENGTH = 6.95   # desde red hasta línea de saque

# Altura de la red (por si se usa en 3D o para validar rebotes)
GLASS_SIDE_LENGTH = 4.0     # metros

# Coordenadas en sistema de cancha real (top-down)
# Puede usarse para homografía: los 4 corners ideales (top-left, top-right, bottom-right, bottom-left)
REAL_COURT_CORNERS = [
    (0, 0),
    (PADEL_COURT_WIDTH, 0),
    (PADEL_COURT_WIDTH, PADEL_COURT_LENGTH),
    (0, PADEL_COURT_LENGTH)
]

# Centro de la red
NET_LINE = [
    (0, PADEL_COURT_LENGTH / 2),
    (PADEL_COURT_WIDTH, PADEL_COURT_LENGTH / 2)
]

PLAYER_HEIGHT = 1.8  # Altura promedio de un jugador en metros
