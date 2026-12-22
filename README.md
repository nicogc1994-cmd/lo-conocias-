# Darío Osorio — Ranking Percentil + Valoración

Genera 2 imágenes listas para publicar en Instagram con datos reales de la
FPL API oficial + valoración propia a partir del visionado.

## Qué hace

- Descarga el `bootstrap-static` de la FPL API oficial.
- Calcula todas las métricas por 90 minutos (/90).
- Calcula el percentil de cada métrica frente a todos los mediocampistas
  con más de 90 minutos jugados.
- Dibuja las 2 imágenes con Pillow.

### Archivos generados

- `ranking_osorio.png` (1080 x 1350) - Percentiles vs. mediocampistas
- `valoracion_osorio.png` (1080 x 1380) - Nota + Fortalezas + Debilidades + Conclusión

### Métricas del Ranking

- **ATAQUE:** xG, xA
- **CREATIVIDAD:** Influencia, Creatividad, Amenaza
- **DEFENSA:** DC (Contribución Defensiva)
- **DISCIPLINA:** Amarillas, Rojas (invertido: menos tarjetas = mejor percentil)

## Cómo usarlo

### Opción 1: Google Colab (recomendado)

1. Abre un notebook nuevo en Colab.
2. Pega el contenido de `osorio_ranking_valoracion.py` en una celda.
3. Ejecuta.
4. Descarga las imágenes desde `/content/`.

### Opción 2: En local

```bash
pip install -r requirements.txt
python osorio_ranking_valoracion.py
