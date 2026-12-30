# -*- coding: utf-8 -*-
"""
Lo Conocías - Reporte de Jugador
Genera 2 imágenes para redes:
    1. ranking_<jugador>.png    -> Ranking Percentil vs su posición (1080x1350 para IG)
    2. valoracion_<jugador>.png -> Valoración con nota, fortalezas, debilidades y conclusión

Uso:
    python reporte.py

Para otro jugador, cambia SOLO el bloque 1. PLANTILLA.
Datos: FPL API oficial (https://fantasy.premierleague.com/api/bootstrap-static/)
"""
from __future__ import annotations

import io
import json
import random
import zipfile
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

# ============================================================
#  1. PLANTILLA - AQUÍ CAMBIAS EL JUGADOR
# ============================================================
JUGADOR_NOMBRE = "MORGAN GIBBS-WHITE"
JUGADOR_BUSQUEDA = "gibbs-white"
JUGADOR_POSICION = 3
TEMPORADA_TEXTO = "TEMPORADA 26/27  •  PREMIER LEAGUE"
NOTA = 8.0

FORTALEZAS = [
    "Es creatividad con piernas: 14 grandes ocasiones creadas y 47 pases claves lo cual explica porque es .",
    "Juego aéreo: 56 duelos ganados, 3,40 por 90. 2 goles de cabeza.",
    "Trabajo defensivo: 15 despejes, 1 bajo palos.",
    "Precisión: 20 de 39 tiros a puerta, 51,3 % de acierto.",
]
DEBILIDADES = [
    "Falla lo claro: 16 grandes ocasiones falladas, 2.º que más de la Premier.",
    "Pase flojo: 60,3 % de acierto, de los peores de la Premier.",
    "No regatea: 8 de 23, 34,8 % de éxito.",
    "Fuera de juego: 18 veces, 1,09 por 90, de los peores entre delanteros.",
]
CONCLUSION = [
    "9 de área que fija centrales y vive del servicio.",
    "Titular en los 17 partidos, algo que es noticia tras su historial de lesiones.",
    "Entre los máximos goleadores, pese a las ocasiones que falla.",
]

# ============================================================
#  2. RUTAS
# ============================================================
try:
    ROOT = Path(__file__).resolve().parent
except NameError:
    ROOT = Path.cwd()

FONTS_DIR = ROOT / "fonts"
OUTPUT_DIR = ROOT / "output"
PLAYERS_DIR = ROOT / "players"
FONTS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PLAYERS_DIR.mkdir(parents=True, exist_ok=True)

FONT_PRICEDOWN = FONTS_DIR / "pricedown.otf"
FONT_ANTON = FONTS_DIR / "Anton-Regular.ttf"
FONT_INTER = FONTS_DIR / "Inter-Regular.ttf"

HEADERS = {"User-Agent": "Mozilla/5.0 (Reportes-Jugadores-FPL)"}

# ============================================================
#  3. CONFIG DEL JUGADOR
# ============================================================
def cargar_config() -> dict:
    path = PLAYERS_DIR / f"{JUGADOR_BUSQUEDA.lower().replace(' ', '_')}.json"
    datos = {
        "player_name": JUGADOR_NOMBRE,
        "player_search": JUGADOR_BUSQUEDA,
        "player_position": JUGADOR_POSICION,
        "season_label": TEMPORADA_TEXTO,
        "nota": NOTA,
        "fortalezas": FORTALEZAS,
        "debilidades": DEBILIDADES,
        "conclusion": CONCLUSION,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    cfg = datos
    cfg["output_slug"] = cfg["player_search"].lower().replace(" ", "_")
    cfg["position_label"] = {
        1: "PORTEROS", 2: "DEFENSAS", 3: "MEDIOCAMPISTAS", 4: "DELANTEROS"
    }.get(cfg["player_position"], "JUGADORES")
    return cfg

# ============================================================
#  4. FUENTES - DESCARGA
# ============================================================
def _es_fuente_valida(data: bytes) -> bool:
    if len(data) < 4 or data[:1] == b"<":
        return False
    return data[:4] in (b"OTTO", b"\x00\x01\x00\x00", b"true", b"ttcf")

def _guardar_fuente_desde_bytes(data: bytes, destino: Path) -> bool:
    if data[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                candidatos = [n for n in z.namelist() if n.lower().endswith((".otf", ".ttf"))]
                if not candidatos:
                    return False
                elegido = next((n for n in candidatos if "price" in n.lower()), candidatos[0])
                contenido = z.read(elegido)
                if not _es_fuente_valida(contenido):
                    return False
                destino.write_bytes(contenido)
                return True
        except Exception:
            return False
    if not _es_fuente_valida(data):
        return False
    destino.write_bytes(data)
    return True

def _fuente_en_disco_valida(destino: Path) -> bool:
    if not destino.exists() or destino.stat().st_size < 1000:
        return False
    try:
        with open(destino, "rb") as f:
            return _es_fuente_valida(f.read(4))
    except Exception:
        return False

def descargar_fuente(urls: list[str], destino: Path) -> bool:
    if destino.exists() and not _fuente_en_disco_valida(destino):
        try:
            destino.unlink()
        except Exception:
            pass
    if _fuente_en_disco_valida(destino):
        return True
    for url in urls:
        try:
            r = requests.get(url, timeout=30, headers=HEADERS)
            if r.status_code != 200:
                continue
            if _guardar_fuente_desde_bytes(r.content, destino):
                return True
        except Exception:
            continue
    return False

def preparar_fuentes() -> None:
    descargar_fuente([
        "https://cdn.jsdelivr.net/gh/IdreesInc/Font-Collections@main/Pricedown/Pricedown%20Bl.otf",
        "https://github.com/IdreesInc/Font-Collections/raw/main/Pricedown/Pricedown%20Bl.otf",
    ], FONT_PRICEDOWN)
    descargar_fuente(["https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf"], FONT_ANTON)
    descargar_fuente(["https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf"], FONT_INTER)

# ============================================================
#  5. FUENTES - ATAJOS
# ============================================================
def _fuente_segura(ruta: Path, size: int, bold: bool = False):
    try:
        return ImageFont.truetype(str(ruta), size)
    except Exception:
        pass
    for dejavu in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(dejavu, size)
        except Exception:
            continue
    return ImageFont.load_default()

def F_GTA(s: int):
    for p in [FONT_PRICEDOWN, FONT_ANTON]:
        try:
            return ImageFont.truetype(str(p), s)
        except Exception:
            continue
    return _fuente_segura(Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), s, bold=True)

def F_TITULO(s: int):
    return _fuente_segura(FONT_ANTON, s, bold=True)

def F_TEXTO(s: int):
    return _fuente_segura(FONT_INTER, s, bold=False)

def F_TEXTO_BOLD(s: int):
    return _fuente_segura(FONT_INTER, s, bold=True)

def F_NUM(s: int):
    return _fuente_segura(FONT_ANTON, s, bold=True)

# ============================================================
#  6. COLORES Y MEDIDAS
# ============================================================
HUESO = (245, 238, 221)
HUESO_SUAVE = (235, 225, 200)
BEIGE_TITULO = (248, 225, 175)
NARANJA_TEXTO = (245, 125, 35)
NEGRO = (0, 0, 0)
FONDO_BARRA = (52, 48, 58)
FONDO_CIRCULO = HUESO
NARANJA_PILL = (255, 125, 20)
AZUL_DEB = (18, 28, 58)
CREMA_PILL = (245, 238, 221)
COLOR_NOTA = (255, 135, 20)

W = 1080
H_IG = 1350  # FIX IG: altura exacta 4:5

# ============================================================
#  7. COLOR PROGRESIVO DE LAS BARRAS Y DE LA NOTA
# ============================================================
def _interp(c0, c1, t):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))

def color_barra_progresivo(pct: float):
    pct = max(0, min(100, pct))
    if pct < 33.33:
        t = pct / 33.33
        return _interp((225, 225, 230), (165, 165, 175), t)
    elif pct < 66.66:
        t = (pct - 33.33) / 33.33
        return _interp((250, 235, 160), (225, 195, 60), t)
    else:
        t = (pct - 66.66) / 33.34
        return _interp((255, 190, 120), (230, 75, 5), t)

def color_nota(nota: float):
    """Color según la nota: rojo bajo, amarillo medio, naranja alto."""
    nota = max(0, min(10, nota))
    if nota < 5:
        # Rojo -> amarillo
        return _interp((220, 60, 40), (240, 200, 50), nota / 5)
    elif nota < 7.5:
        # Amarillo -> naranja
        return _interp((240, 200, 50), (255, 135, 20), (nota - 5) / 2.5)
    else:
        # Naranja -> naranja rojizo intenso
        return _interp((255, 135, 20), (230, 75, 5), (nota - 7.5) / 2.5)

# ============================================================
#  8. FONDO
# ============================================================
def dibujar_aranazos(d, H: int, esquina: str, cantidad=14, solo_abajo=False, sin_inf_der=False, sin_inf_izq=False):
    rng = random.Random(42 if esquina == 'sup_der' else 7 if esquina == 'inf_izq' else 99)
    for _ in range(cantidad):
        if esquina == 'sup_der':
            x0 = W - rng.randint(10, 180); y0 = rng.randint(0, 140)
            largo = rng.randint(40, 130); grosor = rng.randint(2, 4)
            d.line([(x0, y0), (x0 + largo, y0 + largo * 0.6)], fill=(255, 110, 20, rng.randint(140, 230)), width=grosor)
        elif esquina == 'inf_izq':
            if sin_inf_izq:
                continue
            x0 = rng.randint(0, 80) if solo_abajo else rng.randint(0, 120)
            y0 = H - rng.randint(0, 12) if solo_abajo else H - rng.randint(120, 220)
            largo = rng.randint(40, 110); grosor = rng.randint(1, 3)
            d.line([(x0, y0), (x0 + largo, y0 + largo * 0.6)], fill=(255, 110, 20, rng.randint(110, 210)), width=grosor)
        elif esquina == 'inf_der':
            if sin_inf_der:
                continue
            x0 = W - rng.randint(10, 200); y0 = H - rng.randint(0, 180)
            largo = rng.randint(60, 160); grosor = rng.randint(2, 4)
            d.line([(x0, y0), (x0 + largo, y0 + largo * 0.6)], fill=(255, 110, 20, rng.randint(150, 230)), width=grosor)

def fondo_portada(H: int, solo_abajo=False, sin_inf_der=False, sin_inf_izq=False):
    img = Image.new("RGB", (W, H), (28, 14, 8))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / max(1, H)
        d.line([(0, y), (W, y)], fill=(int(28 + t * 12), int(14 + t * 8), int(8 + t * 4)))
    for i in range(350):
        x = W - int(random.Random(i).random() * 450)
        y = H - int(random.Random(i + 100).random() * 400)
        rr = random.Random(i + 200)
        d.ellipse([x, y, x + rr.randint(40, 120), y + rr.randint(10, 40)], fill=(255, 110, 20, 8))
    dibujar_aranazos(d, H, 'sup_der', 14)
    dibujar_aranazos(d, H, 'inf_izq', 3 if solo_abajo else 8, solo_abajo=solo_abajo, sin_inf_izq=sin_inf_izq)
    dibujar_aranazos(d, H, 'inf_der', 12, sin_inf_der=sin_inf_der)
    rng = random.Random(123)
    for _ in range(900):
        d.point((rng.randint(0, W), rng.randint(0, H)), fill=(255, 180, 120, 6))
    return img

# ============================================================
#  9. AYUDAS PARA DIBUJAR
# ============================================================
def titulo_hueso(draw, xy, texto: str, size=80):
    x, y = xy; f = F_GTA(size)
    for dx, dy in [(-3, 3), (3, 3), (0, 4), (-3, 0), (3, 0)]:
        draw.text((x + dx, y + dy), texto, font=f, fill=(0, 0, 0))
    draw.text((x, y), texto, font=f, fill=BEIGE_TITULO)

def footer(draw, y: int):
    draw.text((50, y), "Fuente: FPL API oficial", font=F_TEXTO(22), fill=HUESO_SUAVE)

def desliza_centrado(draw, y: int, texto: str = "DESLIZA → PARA VER LA VALORACIÓN"):
    # FIX: botón un pelín más grande - fuente 27 en vez de 24, pill 56 en vez de 48
    f = F_TITULO(27)
    tw = draw.textlength(texto, font=f)
    pill_w = int(tw + 64)
    pill_h = 56
    x = (W - pill_w) // 2
    for w, a in [(6, 30), (3, 80)]:
        draw.rounded_rectangle([x - 2, y - 2, x + pill_w + 2, y + pill_h + 2], radius=pill_h // 2, fill=(255, 125, 20, a))
    draw.rounded_rectangle([x, y, x + pill_w, y + pill_h], radius=pill_h // 2, fill=NARANJA_PILL)
    bbox = draw.textbbox((0, 0), texto, font=f)
    th = bbox[3] - bbox[1]
    tx = x + (pill_w - tw) / 2
    ty = y + (pill_h - th) // 2 - bbox[1]
    draw.text((tx, ty), texto, font=f, fill=NEGRO)

def wrap_text(draw, text: str, font, max_w: int):
    words = text.split(); lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

def texto_centrado_vertical(draw, x: int, bar_y: int, bar_h: int, texto: str, font, fill):
    bbox = draw.textbbox((0, 0), texto, font=font); th = bbox[3] - bbox[1]
    draw.text((x, bar_y + (bar_h - th) // 2 - bbox[1]), texto, font=font, fill=fill)

def triangulo_abajo(draw, cx: int, y_top: int, size: int, color):
    draw.polygon([(cx, y_top + size), (cx - size, y_top), (cx + size, y_top)], fill=color)

def linea_naranja_glow(d, y: int, x0=60, x1=1020):
    for w, a in [(6, 25), (3, 60), (1, 180)]:
        d.line([(x0, y), (x1, y)], fill=(255, 110, 20, a), width=w)
    d.line([(x0, y), (x1, y)], fill=(255, 140, 50), width=1)

# ============================================================
#  10. DATOS - FPL API OFICIAL
# ============================================================
def cargar_datos_jugador(cfg: dict) -> dict:
    BASE = "https://fantasy.premierleague.com/api"
    try:
        data = requests.get(f"{BASE}/bootstrap-static/", timeout=20, headers=HEADERS).json()
    except requests.RequestException as e:
        raise RuntimeError(f"No se pudo conectar con la FPL API: {e}") from e
    players = data["elements"]; search = cfg["player_search"].lower()
    player = next((p for p in players if p["web_name"].lower() == search), None) or next((p for p in players if search in p["web_name"].lower()), None)
    if player is None:
        raise ValueError(f"No se encontro {cfg['player_search']} en la FPL API")
    minutes = player["minutes"]

    def per90(v, mins):
        return v / (mins / 90) if mins else 0

    def dc_90_of(p):
        if p.get("defensive_contribution_per_90") is not None:
            try:
                return float(p.get("defensive_contribution_per_90") or 0)
            except Exception:
                pass
        return per90(float(p.get("defensive_contribution", 0) or 0), p["minutes"])

    comparador = [p for p in players if p["element_type"] == cfg["player_position"] and p["minutes"] > 90]

    def pct_lista(valor, lista):
        return max(1, min(99, int(sum(1 for v in lista if v < valor) / len(lista) * 100))) if lista else 50

    xg_90 = per90(float(player.get("expected_goals", 0) or 0), minutes)
    xa_90 = per90(float(player.get("expected_assists", 0) or 0), minutes)
    inf_90 = per90(float(player.get("influence", 0) or 0), minutes)
    crea_90 = per90(float(player.get("creativity", 0) or 0), minutes)
    threat_90 = per90(float(player.get("threat", 0) or 0), minutes)
    dc_90 = dc_90_of(player)
    return {
        "xg_90": xg_90, "xa_90": xa_90, "inf_90": inf_90, "crea_90": crea_90, "threat_90": threat_90, "dc_90": dc_90,
        "yellows": player["yellow_cards"], "reds": player["red_cards"],
        "pct_xg": pct_lista(xg_90, [per90(float(p.get("expected_goals", 0) or 0), p["minutes"]) for p in comparador]),
        "pct_xa": pct_lista(xa_90, [per90(float(p.get("expected_assists", 0) or 0), p["minutes"]) for p in comparador]),
        "pct_inf": pct_lista(inf_90, [per90(float(p.get("influence", 0) or 0), p["minutes"]) for p in comparador]),
        "pct_crea": pct_lista(crea_90, [per90(float(p.get("creativity", 0) or 0), p["minutes"]) for p in comparador]),
        "pct_threat": pct_lista(threat_90, [per90(float(p.get("threat", 0) or 0), p["minutes"]) for p in comparador]),
        "pct_dc": pct_lista(dc_90, [dc_90_of(p) for p in comparador]),
        "pct_amar": 100 - pct_lista(per90(player["yellow_cards"], minutes), [per90(p["yellow_cards"], p["minutes"]) for p in comparador]),
        "pct_rojas": 100 - pct_lista(per90(player["red_cards"], minutes), [per90(p["red_cards"], p["minutes"]) for p in comparador]),
    }

# ============================================================
#  11. IMAGEN 1 - RANKING PERCENTIL - FIX IG 1080x1350 + LEYENDA AJUSTADA
# ============================================================
def imagen_ranking(cfg: dict, datos: dict):
    H = H_IG
    img = fondo_portada(H, solo_abajo=False, sin_inf_izq=True)
    d = ImageDraw.Draw(img, "RGBA")
    titulo_hueso(d, (60, 30), cfg["player_name"], 82)
    d.text((60, 130), "RANKING PERCENTIL", font=F_TITULO(40), fill=HUESO)
    d.text((60, 175), f"VS {cfg['position_label']} PREMIER LEAGUE", font=F_TITULO(19), fill=NARANJA_TEXTO)
    linea_naranja_glow(d, 205)

    BAR_X0 = 360; BAR_X1 = 830; VAL_X = 885; BAR_W = BAR_X1 - BAR_X0
    for label, centro, col in [("POBRE", 25, HUESO), ("MEDIA", 50, (240, 220, 110)), ("EXCELENTE", 75, NARANJA_TEXTO)]:
        lw = d.textlength(label, font=F_TITULO(17))
        d.text((BAR_X0 + int(BAR_W * centro / 100) - lw / 2, 218), label, font=F_TITULO(17), fill=col)
    for pct_div, col_tri in [(25, HUESO), (50, (240, 220, 110)), (75, NARANJA_TEXTO)]:
        triangulo_abajo(d, BAR_X0 + int(BAR_W * pct_div / 100), 240, 8, col_tri)

    grupos = [
        ("GENERAL", [("INFLUENCIA", datos["pct_inf"], f"{datos['inf_90']:.1f}")]),
        ("ATAQUE", [("xG", datos["pct_xg"], f"{datos['xg_90']:.2f}"), ("AMENAZA", datos["pct_threat"], f"{datos['threat_90']:.1f}")]),
        ("CREACIÓN", [("xA", datos["pct_xa"], f"{datos['xa_90']:.2f}"), ("CREATIVIDAD", datos["pct_crea"], f"{datos['crea_90']:.1f}")]),
        ("DEFENSA", [("DC", datos["pct_dc"], f"{datos['dc_90']:.1f}")]),
        ("DISCIPLINA", [("AMARILLAS", datos["pct_amar"], f"{datos['yellows']}"), ("ROJAS", datos["pct_rojas"], f"{datos['reds']}")]),
    ]
    y = 262
    for titulo_grupo, metricas in grupos:
        d.text((60, y), titulo_grupo, font=F_TITULO(22), fill=HUESO)
        if titulo_grupo != "DISCIPLINA":
            w_titulo = d.textlength(titulo_grupo, font=F_TITULO(22))
            d.text((60 + w_titulo + 8, y), "• /90", font=F_TITULO(22), fill=NARANJA_TEXTO)
        y += 30
        for nombre, pct, valor in metricas:
            f = F_TEXTO(19); tw = d.textlength(nombre, font=f); bar_y = y + 2; bar_h = 26
            texto_centrado_vertical(d, BAR_X0 - 20 - tw, bar_y, bar_h, nombre, f, HUESO)
            d.rounded_rectangle([BAR_X0, bar_y, BAR_X1, bar_y + bar_h], radius=13, fill=FONDO_BARRA)
            ancho_visual = int(BAR_W * pct / 100)
            col_barra = color_barra_progresivo(pct)
            if ancho_visual > 0:
                d.rounded_rectangle([BAR_X0, bar_y, BAR_X0 + ancho_visual, bar_y + bar_h], radius=13, fill=col_barra)
            for pct_div in [25, 50, 75]:
                x_div = BAR_X0 + int(BAR_W * pct_div / 100)
                d.line([(x_div, bar_y), (x_div, bar_y + bar_h)], fill=(12, 7, 4), width=3)
            if pct < 10:
                cx = BAR_X0 + 20
            else:
                cx = min(max(BAR_X0 + ancho_visual, BAR_X0 + 20), BAR_X1 - 20)
            d.ellipse([cx - 20, bar_y - 6, cx + 20, bar_y + bar_h + 6], fill=FONDO_CIRCULO, outline=col_barra, width=3)
            pct_txt = str(pct); pw = d.textlength(pct_txt, font=F_NUM(18))
            bbox = d.textbbox((0, 0), pct_txt, font=F_NUM(18)); th = bbox[3] - bbox[1]
            d.text((cx - pw / 2, bar_y + (bar_h - th) // 2 - bbox[1]), pct_txt, font=F_NUM(18), fill=NEGRO)
            texto_centrado_vertical(d, VAL_X, bar_y, bar_h, valor, F_TEXTO_BOLD(21), HUESO)
            y += 40
        y += 6
        if titulo_grupo != grupos[-1][0]:
            linea_naranja_glow(d, y - 2)

    # LEYENDA - FIX: textos recortados como pediste, pero con 2 líneas para que no quede tan seco
    ley_y = y + 8; linea_naranja_glow(d, ley_y); ley_y += 14
    d.text((60, ley_y), "LEYENDA", font=F_TITULO(24), fill=HUESO)
    w_ley = d.textlength("LEYENDA", font=F_TITULO(24))
    d.text((60 + w_ley + 8, ley_y), "• Qué mide cada estadística", font=F_TEXTO_BOLD(20), fill=HUESO)

    def leyenda_item(x, yy, titulo, desc, max_w=440):
        d.text((x, yy), "•", font=F_TITULO(22), fill=NARANJA_TEXTO)
        d.text((x + 18, yy), titulo, font=F_TEXTO_BOLD(20), fill=HUESO)
        # Descripción en 2 líneas máximo, con wrap para que no se salga
        lines = wrap_text(d, desc, F_TEXTO(18), max_w)
        for i, line in enumerate(lines[:2]):
            d.text((x, yy + 26 + i * 22), line, font=F_TEXTO(18), fill=HUESO_SUAVE)
        # Devuelve cuánto ocupa en vertical: título + líneas
        return 26 + len(lines[:2]) * 22 + 12

    ly = ley_y + 38
    # Columna izquierda
    h1 = leyenda_item(60, ly, "xG", "Goles esperados según la calidad de las ocasiones.")
    h2 = leyenda_item(60, ly + h1 + 8, "xA", "Asistencias esperadas según la calidad de los pases.")
    h3 = leyenda_item(60, ly + h1 + h2 + 16, "DC", "Contribuciones Defensivas: despejes + bloqueos + intercepciones + entradas + recuperaciones.")
    h4 = leyenda_item(60, ly + h1 + h2 + h3 + 24, "Disciplina", "Amarillas y rojas. Menos tarjetas, mejor percentil.")
    # Columna derecha - TEXTOS AJUSTADOS COMO PEDISTE
    r1 = leyenda_item(580, ly, "Influencia", "Grado en el que un jugador ha impactado en un partido o en la temporada.")
    r2 = leyenda_item(580, ly + r1 + 8, "Creatividad", "Frecuencia de pases y centros, ubicación y calidad del último pase.")
    r3 = leyenda_item(580, ly + r1 + r2 + 16, "Amenaza", "Intentos y ubicación, con más peso a las mejores ocasiones.")

    # CTA + footer dentro de los 1350 - botón más grande, sin solaparse
    desliza_centrado(d, 1220)
    footer(d, 1305)
    out = OUTPUT_DIR / f"ranking_{cfg['output_slug']}.png"
    img.save(out)
    print(f"Guardado ranking -> {out} ({W}x{H})")
    return img

# ============================================================
#  12. IMAGEN 2 - VALORACIÓN
# ============================================================
def dibujar_pill(d, x: int, y: int, titulo: str, tipo: str):
    f = F_TITULO(21); tw = d.textlength(titulo, font=f); pill_w = int(tw + 36); pill_h = 38
    tx = x + (pill_w - tw) / 2; bbox = d.textbbox((0, 0), titulo, font=f); th = bbox[3] - bbox[1]
    ty = y + (pill_h - th) // 2 - bbox[1]; radius = pill_h // 2
    if tipo == "FORTALEZAS":
        for w, a in [(6, 30), (3, 80)]:
            d.rounded_rectangle([x - 2, y - 2, x + pill_w + 2, y + pill_h + 2], radius=radius, fill=(255, 125, 20, a))
        d.rounded_rectangle([x, y, x + pill_w, y + pill_h], radius=radius, fill=NARANJA_PILL)
        d.text((tx, ty), titulo, font=f, fill=NEGRO)
    elif tipo == "DEBILIDADES":
        for w, a in [(6, 25), (3, 60)]:
            d.rounded_rectangle([x - 2, y - 2, x + pill_w + 2, y + pill_h + 2], radius=radius, fill=(248, 225, 175, a))
        d.rounded_rectangle([x, y, x + pill_w, y + pill_h], radius=radius, fill=AZUL_DEB, outline=BEIGE_TITULO, width=3)
        d.text((tx, ty), titulo, font=f, fill=BEIGE_TITULO)
    else:
        d.rounded_rectangle([x, y, x + pill_w, y + pill_h], radius=radius, fill=CREMA_PILL)
        d.text((tx, ty), titulo, font=f, fill=NEGRO)
    return pill_w

def dibujar_bloque_valoracion(d, y: int, titulo: str, tipo: str, textos: list, color_texto):
    dibujar_pill(d, 80, y, titulo, tipo); y += 52
    for txt in textos:
        d.ellipse([84, y + 10, 94, y + 20], fill=HUESO)
        lines = wrap_text(d, txt, F_TEXTO(22), 820)
        for li, line in enumerate(lines):
            d.text((110, y + li * 30), line, font=F_TEXTO(22), fill=color_texto)
        y += len(lines) * 30 + 10
    return y

def calcular_altura_valoracion(cfg: dict) -> int:
    tmp = Image.new("RGB", (W, 100)); d_tmp = ImageDraw.Draw(tmp); font = F_TEXTO(22); alto = 600 + 18
    def alto_textos(textos):
        h = 0
        for txt in textos:
            h += len(wrap_text(d_tmp, txt, font, 820)) * 30 + 10
        return h
    alto += 52 + alto_textos(cfg["fortalezas"]) + 12 + 18
    alto += 52 + alto_textos(cfg["debilidades"]) + 12 + 18
    alto += 52 + alto_textos(cfg["conclusion"])
    alto += 18 + 50
    return max(1250, alto)

def imagen_valoracion(cfg: dict):
    H = calcular_altura_valoracion(cfg)
    img = fondo_portada(H, solo_abajo=True, sin_inf_der=True)
    d = ImageDraw.Draw(img, "RGBA")
    titulo_hueso(d, (60, 35), cfg["player_name"], 88)
    d.text((60, 143), "VALORACIÓN", font=F_TITULO(44), fill=HUESO)
    d.text((60, 193), cfg["season_label"], font=F_TITULO(20), fill=NARANJA_TEXTO)
    linea_naranja_glow(d, 228)
    cx, cy, r = 540, 410, 155
    for rr, a, w in [(r + 28, 25, 6), (r + 18, 50, 5), (r + 10, 90, 4)]:
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 125, 20, a), width=w)
    d.ellipse([cx - r + 6, cy - r + 8, cx + r + 6, cy + r + 8], fill=(0, 0, 0, 90))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(5, 3, 2), outline=(255, 140, 25), width=8)
    d.arc([cx - r + 15, cy - r + 15, cx + r - 15, cy + r - 15], start=200, end=320, fill=(255, 180, 80, 120), width=3)
    nota_txt = f"{float(cfg['nota']):.1f}".replace(".", ",")
    f_nota = F_NUM(165)
    d.text((cx + 4, cy + 4 + 8), nota_txt, font=f_nota, fill=(0, 0, 0), anchor="mm")
    # FIX: el color de la nota ahora depende de su valor, no es fijo
    d.text((cx, cy + 8), nota_txt, font=f_nota, fill=color_nota(cfg["nota"]), anchor="mm")
    y = 600
    linea_naranja_glow(d, y)
    y += 18
    y = dibujar_bloque_valoracion(d, y, "FORTALEZAS", "FORTALEZAS", cfg["fortalezas"], HUESO)
    linea_naranja_glow(d, y + 8); y += 8 + 18
    y = dibujar_bloque_valoracion(d, y, "DEBILIDADES", "DEBILIDADES", cfg["debilidades"], HUESO)
    linea_naranja_glow(d, y + 8); y += 8 + 18
    y = dibujar_bloque_valoracion(d, y, "CONCLUSIÓN", "CONCLUSION", cfg["conclusion"], HUESO)
    linea_naranja_glow(d, y + 18)
    out = OUTPUT_DIR / f"valoracion_{cfg['output_slug']}.png"
    img.save(out)
    print(f"Guardado valoracion -> {out}")
    return img

# ============================================================
#  13. EJECUCIÓN
# ============================================================
def main() -> None:
    print("LO CONOCÍAS - Generando reporte...")
    preparar_fuentes()
    cfg = cargar_config()
    print(f"Jugador: {cfg['player_name']} | Nota: {cfg['nota']}")
    imagen_ranking(cfg, cargar_datos_jugador(cfg))
    imagen_valoracion(cfg)
    print(f"Listo - revisa {OUTPUT_DIR}")

if __name__ == "__main__":
    main()