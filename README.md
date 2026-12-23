# Lo Conocías — Reporte de Jugador

Plantilla para generar las 2 imágenes de la sección **Lo Conocías**:
una de Ranking Percentil y otra de Valoración, con datos reales de la FPL API oficial.

![Ejemplo Ranking](output/ranking_osorio.png)
![Ejemplo Valoración](output/valoracion_osorio.png)

## Cómo usarlo

### 1. Instalar dependencias

    pip install -r requirements.txt

### 2. Cambiar de jugador

Abre `reporte.py` y cambia **solo** el bloque `1. PLANTILLA`:

    JUGADOR_NOMBRE = "DARÍO OSORIO"
    JUGADOR_BUSQUEDA = "osorio"  # web_name en la FPL
    JUGADOR_POSICION = 3         # 1=POR, 2=DEF, 3=MED, 4=DEL
    NOTA = 7.5
    FORTALEZAS = [...]
    DEBILIDADES = [...]
    CONCLUSION = [...]

### 3. Generar las imágenes

    python reporte.py

Saldrán en `output/`:

- `ranking_<jugador>.png`
- `valoracion_<jugador>.png`

## Cómo funciona

- Los datos (xG, xA, influencia, creatividad, amenaza, DC, tarjetas) se bajan de la FPL API oficial.
- El percentil se calcula contra jugadores de la misma posición con más de 90 minutos.
- Disciplina va al revés: menos tarjetas = mejor percentil.
- La nota del círculo es manual, la pones tú en `NOTA`.

## Notas

- Si ya generaste un jugador, su configuración queda guardada en `players/<jugador>.json`.
- Si cambias el texto de un jugador ya generado, borra su `.json` en `players/` para que coja el nuevo texto.
- Las fuentes se descargan solas la primera vez en `fonts/`.
