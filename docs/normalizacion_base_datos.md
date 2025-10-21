# 📊 Normalización de Base de Datos - Sistema Padel Vision Analytics

**Fecha:** Octubre 20, 2025  
**Autor:** Sistema de Normalización Padel Vision Analytics

---

## 📋 Índice

1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Problema Original](#problema-original)
3. [Solución Implementada](#solución-implementada)
4. [Esquema de Base de Datos](#esquema-de-base-de-datos)
5. [Archivos Generados](#archivos-generados)
6. [Ejemplos de Uso](#ejemplos-de-uso)
7. [Estadísticas](#estadísticas)

---

## 🎯 Resumen Ejecutivo

Se implementó un sistema de **normalización de base de datos** que transforma los archivos originales `CANCHA1.csv` y `CANCHA2.csv` en una **estructura relacional** con **Foreign Keys (FK)** apropiadas para identificar de manera única cada jugador en cada contexto específico (partido, punto, equipo, posición).

### Objetivo Principal
Crear una estructura de datos normalizada que permita:
- Identificar de manera única cada jugador
- Relacionar jugadores con partidos, puntos y posiciones
- Facilitar el mapeo automático de IDs de YOLO a nombres reales
- Mantener persistencia de jugadores por posición en cada partido

---

## ❌ Problema Original

### Estructura de Datos Original

Los archivos `CANCHA1.csv` y `CANCHA2.csv` tenían una **estructura desnormalizada** con las siguientes columnas:

```csv
ID_PARTIDO, CANCHA, ID_PUNTO, 
ID_JUGADOR_1_EQUIPO_1, ID_JUGADOR_2_EQUIPO_1, 
ID_JUGADOR_1_EQUIPO_2, ID_JUGADOR_2_EQUIPO_2,
POSICION_JUGADOR_1_EQUIPO_1, POSICION_JUGADOR_2_EQUIPO_1,
POSICION_JUGADOR_1_EQUIPO_2, POSICION_JUGADOR_2_EQUIPO_2,
PUNTO_EQUIPO_1, PUNTO_EQUIPO_2
```

### Problemas Identificados

1. **Redundancia de datos**: Los nombres de jugadores se repetían en múltiples filas
2. **Sin identificadores únicos**: No había IDs numéricos para jugadores
3. **Estructura anidada**: 4 jugadores + 4 posiciones en una sola fila
4. **Difícil de consultar**: No se podían hacer queries eficientes por jugador
5. **No había Foreign Keys**: Imposible establecer relaciones formales entre entidades

### Ejemplo de Registro Original

```csv
27,1,1,Nicole Lizarazo,Valentina Lopez,Luis Garcia,Nikol avendaño,IZQUIERDA,DERECHA,IZQUIERDA,DERECHA,1,0
```

**Problemas:**
- Nicole Lizarazo aparece escrito exactamente igual en 12 filas (puntos del partido 27)
- No hay ID único para Nicole Lizarazo
- Para obtener todos los puntos de Nicole hay que buscar en 4 columnas diferentes

---

## ✅ Solución Implementada

### Enfoque: Normalización a 3FN (Tercera Forma Normal)

Se aplicó el proceso de **normalización de bases de datos** para eliminar redundancia y establecer relaciones apropiadas mediante **Foreign Keys**.

### Script Desarrollado

**Archivo:** `normalize_database.py`

**Funcionalidad:**
- Lee `CANCHA1.csv` y `CANCHA2.csv`
- Identifica entidades únicas (jugadores, partidos, puntos)
- Crea tablas relacionales con FKs
- Genera 5 archivos CSV normalizados
- Maneja datos faltantes (NaN) apropiadamente

---

## 🗄️ Esquema de Base de Datos

### Diagrama Entidad-Relación

```
┌─────────────────┐
│   JUGADORES     │
├─────────────────┤
│ id_jugador (PK) │◄───┐
│ nombre_completo │    │
└─────────────────┘    │
                       │
                       │ FK
                       │
┌─────────────────┐    │    ┌──────────────────────────┐
│    PARTIDOS     │    │    │  PARTICIPACIONES_        │
├─────────────────┤    │    │     JUGADORES            │
│ id_partido (PK) │◄───┼────┤──────────────────────────┤
│ cancha          │    │    │ id_participacion (PK)    │
└─────────────────┘    │    │ id_jugador (FK) ─────────┘
         ▲             │    │ id_punto (FK)
         │ FK          └────┤ equipo
         │                  │ posicion
┌─────────────────┐         │ punto_ganado
│     PUNTOS      │         └──────────────────────────┘
├─────────────────┤                     │
│ id_punto (PK)   │◄────────────────────┘
│ id_partido (FK) │
│ numero_punto    │
└─────────────────┘
         ▲
         │ FK
         │
┌──────────────────────────┐
│ JUGADOR_PARTIDO_         │
│    POSICION              │
├──────────────────────────┤
│ id_jugador (FK)          │
│ id_partido (FK)          │
│ equipo                   │
│ posicion                 │
│ nombre_jugador           │
└──────────────────────────┘
```

---

## 📁 Archivos Generados

Todos los archivos se encuentran en: `data/normalized/`

### 1. `jugadores.csv`

**Descripción:** Catálogo de jugadores únicos con ID numérico

**Estructura:**
```csv
id_jugador,nombre_completo
1,Andrea Julieth Sosa Rodriguez
2,Carlos Felipe Andrade Saenz
...
40,Valentina Jimenez Gomez
```

**Estadísticas:**
- 40 jugadores únicos identificados
- Cada jugador tiene un ID único autoincremental

**Uso:**
```python
# Obtener ID de un jugador por nombre
jugador_id = df_jugadores[df_jugadores['nombre_completo'] == 'Nicole Lizarazo']['id_jugador'].values[0]
```

---

### 2. `partidos.csv`

**Descripción:** Información de partidos únicos

**Estructura:**
```csv
id_partido,cancha
27,1
29,1
3,1
...
```

**Estadísticas:**
- 44 partidos únicos
- Relación partido-cancha claramente establecida

**Uso:**
```python
# Obtener todos los partidos de la cancha 1
partidos_cancha1 = df_partidos[df_partidos['cancha'] == 1]
```

---

### 3. `puntos.csv`

**Descripción:** Puntos jugados en cada partido con ID único

**Estructura:**
```csv
id_punto,id_partido,numero_punto
289,27,1
290,27,2
291,27,3
...
```

**Estadísticas:**
- 472 puntos únicos
- Cada punto tiene ID único y referencia al partido (FK)

**Foreign Keys:**
- `id_partido` → `partidos.id_partido`

**Uso:**
```python
# Obtener todos los puntos del partido 27
puntos_partido27 = df_puntos[df_puntos['id_partido'] == 27]
```

---

### 4. `participaciones_jugadores.csv` ⭐ (TABLA PRINCIPAL)

**Descripción:** Tabla central que relaciona jugadores con puntos específicos. **Cada registro representa una participación única** con FK única.

**Estructura:**
```csv
id_participacion,id_jugador,id_punto,equipo,posicion,punto_ganado
1,24,289,1,IZQUIERDA,0
2,36,289,1,DERECHA,0
3,18,289,2,IZQUIERDA,0
4,26,289,2,DERECHA,0
...
```

**Campos:**
- `id_participacion` (PK): Identificador único de cada participación
- `id_jugador` (FK): Referencia a `jugadores.id_jugador`
- `id_punto` (FK): Referencia a `puntos.id_punto`
- `equipo`: 1 o 2
- `posicion`: IZQUIERDA o DERECHA
- `punto_ganado`: 1 (ganó) o 0 (perdió)

**Estadísticas:**
- 1,884 participaciones registradas
- 4 participaciones por punto (4 jugadores)

**Foreign Keys:**
- `id_jugador` → `jugadores.id_jugador`
- `id_punto` → `puntos.id_punto`

**FK Única:** La combinación `(id_jugador, id_punto, equipo, posicion)` identifica de manera única cada participación.

**Ejemplo de Query:**
```python
# Obtener todas las participaciones de Nicole Lizarazo (id_jugador=24) en el partido 27
nicole_partido27 = df_participaciones[
    (df_participaciones['id_jugador'] == 24) &
    (df_participaciones['id_punto'].isin(puntos_partido27['id_punto']))
]
```

---

### 5. `jugador_partido_posicion.csv` (TABLA AUXILIAR)

**Descripción:** Mapeo simplificado de jugador → partido → posición fija. Facilita consultas rápidas de "¿qué posición juega X en el partido Y?"

**Estructura:**
```csv
id_jugador,id_partido,equipo,posicion,nombre_jugador
24,27,1,IZQUIERDA,Nicole Lizarazo
36,27,1,DERECHA,Valentina Alejandra Lopez Romero
18,27,2,IZQUIERDA,Luis Jorge Garcia Camargo
26,27,2,DERECHA,Nikol sofia avendaño
...
```

**Estadísticas:**
- 172 combinaciones únicas jugador-partido-posición
- Incluye nombre del jugador para facilitar visualización

**Uso Principal:**
```python
# Sistema de persistencia: dado un partido, obtener posiciones fijas
def get_player_positions_for_match(id_partido):
    return df_jugador_partido_pos[df_jugador_partido_pos['id_partido'] == id_partido]
```

---

## 💡 Ejemplos de Uso

### Ejemplo 1: Obtener FK única para un contexto específico

**Contexto:** Partido 27, Punto 1, Nicole Lizarazo en posición IZQUIERDA

```python
import pandas as pd

# Cargar datos
df_jugadores = pd.read_csv('data/normalized/jugadores.csv')
df_puntos = pd.read_csv('data/normalized/puntos.csv')
df_participaciones = pd.read_csv('data/normalized/participaciones_jugadores.csv')

# Paso 1: Obtener id_jugador
id_jugador = df_jugadores[df_jugadores['nombre_completo'] == 'Nicole Lizarazo']['id_jugador'].values[0]
# Resultado: id_jugador = 24

# Paso 2: Obtener id_punto
id_punto = df_puntos[(df_puntos['id_partido'] == 27) & (df_puntos['numero_punto'] == 1)]['id_punto'].values[0]
# Resultado: id_punto = 289

# Paso 3: Obtener participación específica
participacion = df_participaciones[
    (df_participaciones['id_jugador'] == 24) &
    (df_participaciones['id_punto'] == 289) &
    (df_participaciones['posicion'] == 'IZQUIERDA')
]

print(f"FK única (id_participacion): {participacion['id_participacion'].values[0]}")
# Output: FK única (id_participacion): 1
```

### Ejemplo 2: Sistema de Persistencia por Posición

```python
def get_player_mapping_for_match(id_partido):
    """
    Obtiene el mapeo de jugadores por posición para un partido específico.
    Retorna un diccionario: posicion -> (id_jugador, nombre)
    """
    df_mapping = pd.read_csv('data/normalized/jugador_partido_posicion.csv')
    partido_data = df_mapping[df_mapping['id_partido'] == id_partido]
    
    mapping = {}
    for _, row in partido_data.iterrows():
        key = f"equipo_{row['equipo']}_{row['posicion'].lower()}"
        mapping[key] = {
            'id_jugador': row['id_jugador'],
            'nombre': row['nombre_jugador'],
            'equipo': row['equipo'],
            'posicion': row['posicion']
        }
    
    return mapping

# Uso
mapping_partido27 = get_player_mapping_for_match(27)
print(mapping_partido27)

# Output:
# {
#   'equipo_1_izquierda': {'id_jugador': 24, 'nombre': 'Nicole Lizarazo', ...},
#   'equipo_1_derecha': {'id_jugador': 36, 'nombre': 'Valentina Lopez', ...},
#   'equipo_2_izquierda': {'id_jugador': 18, 'nombre': 'Luis Garcia', ...},
#   'equipo_2_derecha': {'id_jugador': 26, 'nombre': 'Nikol avendaño', ...}
# }
```

### Ejemplo 3: Estadísticas de un Jugador

```python
def get_player_stats(nombre_jugador):
    """Obtiene estadísticas completas de un jugador"""
    df_jugadores = pd.read_csv('data/normalized/jugadores.csv')
    df_participaciones = pd.read_csv('data/normalized/participaciones_jugadores.csv')
    
    # Obtener id_jugador
    id_jugador = df_jugadores[df_jugadores['nombre_completo'] == nombre_jugador]['id_jugador'].values[0]
    
    # Obtener todas las participaciones
    participaciones = df_participaciones[df_participaciones['id_jugador'] == id_jugador]
    
    stats = {
        'nombre': nombre_jugador,
        'total_puntos_jugados': len(participaciones),
        'puntos_ganados': participaciones['punto_ganado'].sum(),
        'puntos_perdidos': len(participaciones) - participaciones['punto_ganado'].sum(),
        'porcentaje_exito': (participaciones['punto_ganado'].sum() / len(participaciones)) * 100
    }
    
    return stats

# Uso
stats_nicole = get_player_stats('Nicole Lizarazo')
print(stats_nicole)
```

---

## 📊 Estadísticas Finales

### Resumen de Normalización

| Métrica | Valor |
|---------|-------|
| **Registros originales** | 476 (228 CANCHA1 + 248 CANCHA2) |
| **Jugadores únicos** | 40 |
| **Partidos únicos** | 44 |
| **Puntos únicos** | 472 |
| **Participaciones generadas** | 1,884 |
| **Mapeos jugador-partido-posición** | 172 |

### Beneficios de la Normalización

✅ **Eliminación de redundancia**
- Antes: Nombre "Nicole Lizarazo" repetido 48 veces en archivos originales
- Después: Nombre aparece 1 vez en `jugadores.csv`, referenciado por ID

✅ **Integridad referencial**
- Foreign Keys garantizan que no existan referencias inválidas
- Imposible tener una participación sin jugador o sin punto válido

✅ **Consultas eficientes**
- Query por jugador: O(1) con índice en `id_jugador`
- Query por partido: O(1) con índice en `id_partido`

✅ **Escalabilidad**
- Fácil agregar nuevos jugadores, partidos o puntos
- Estructura lista para migrar a base de datos SQL

---

## 🔄 Próximos Pasos

La estructura normalizada permite implementar:

1. **Sistema de Persistencia por Posición**
   - Usar `jugador_partido_posicion.csv` para mapear posiciones fijas
   - Identificar automáticamente jugadores cuando YOLO falla

2. **Sistema de Mapeo Automático**
   - Correlacionar IDs de YOLO con IDs normalizados
   - Agregar nombres reales en CSVs de análisis

3. **Base de Datos SQL** (opcional)
   - Migrar CSVs a SQLite/PostgreSQL
   - Crear índices para optimizar queries
   - Implementar triggers para validaciones

4. **API de Consulta**
   - Endpoint REST para consultar jugadores, partidos, estadísticas
   - Dashboard interactivo con métricas en tiempo real

---

## 📝 Notas Técnicas

### Manejo de Datos Faltantes

El script maneja apropiadamente valores `NaN`:
```python
if pd.notna(row['ID_JUGADOR_1_EQUIPO_1']):
    jugadores_set.add(row['ID_JUGADOR_1_EQUIPO_1'])
```

### Encoding UTF-8

Todos los archivos se guardan con encoding `utf-8-sig` para soportar caracteres especiales en nombres:
```python
df_jugadores.to_csv(path, index=False, encoding='utf-8-sig')
```

### Duplicados en Nombres

Se detectaron duplicados con diferencias mínimas:
- "Carlos Felipe Andrade Saenz " (con espacio final)
- "Carlos Felipe Andrade Sáenz " (con tilde)

**Solución recomendada:** Script de limpieza de nombres pre-normalización.

---

## 📞 Contacto y Soporte

Para dudas o sugerencias sobre la normalización:
- Archivo: `normalize_database.py`
- Directorio de salida: `data/normalized/`
- Documentación: Este archivo

**Última actualización:** Octubre 20, 2025
