import sys
import pandas as pd

def suma(d, col):
    return d[col].sum() if col in d.columns else 0

def analizar(ruta_csv, temporada=None):
    df = pd.read_csv(ruta_csv)

    # Si no le pasas temporada, usa la más reciente del CSV
    if temporada is None:
        temporada = sorted(df["season"].unique())[-1]

    d = df[df["season"] == temporada]
    if d.empty:
        print(f"No hay datos de la temporada {temporada}")
        return

    partidos = len(d)
    minutos = suma(d, "minutesPlayed")
    noventas = minutos / 90

    def p90(col):
        return suma(d, col) / noventas if noventas else 0

    def pct(num, den):
        return 100 * suma(d, num) / suma(d, den) if suma(d, den) else 0

    # --- Métricas por 90 y porcentajes ---
    m = {
        "grandes_creadas_90": p90("bigChanceCreated"),
        "pases_clave_90": p90("keyPass"),
        "xa_90": p90("expectedAssists"),
        "centros_90": p90("totalCross"),
        "centros_pct": pct("accurateCross", "totalCross"),
        "regates_90": p90("totalContest"),
        "regates_pct": pct("wonContest", "totalContest"),
        "xg_90": p90("expectedGoals"),
        "toques_90": p90("touches"),
        "recuperaciones_90": p90("ballRecovery"),
        "pase_pct": pct("accuratePass", "totalPass"),
        "pase_campo_rival_pct": pct("accurateOppositionHalfPasses",
                                    "totalOppositionHalfPasses"),
        "perdidas_90": p90("possessionLostCtrl"),
        "controles_fallidos_90": p90("unsuccessfulTouch"),
        "duelos_pct": 100 * suma(d, "duelWon") /
                      max(1, suma(d, "duelWon") + suma(d, "duelLost")),
        "aereos_pct": 100 * suma(d, "aerialWon") /
                      max(1, suma(d, "aerialWon") + suma(d, "aerialLost")),
        "goles": suma(d, "goals"),
        "xg": suma(d, "expectedGoals"),
        "grandes_falladas": suma(d, "bigChanceMissed"),
        "entradas_pct": pct("wonTackle", "totalTackle"),
    }
    m["goles_menos_xg"] = m["goles"] - m["xg"]

    # --- Totales (para acompañar al dato por 90) ---
    t = {
        "grandes_creadas": suma(d, "bigChanceCreated"),
        "pases_clave": suma(d, "keyPass"),
        "centros": suma(d, "totalCross"),
        "regates": suma(d, "totalContest"),
        "regates_ok": suma(d, "wonContest"),
        "toques": suma(d, "touches"),
        "recuperaciones": suma(d, "ballRecovery"),
        "perdidas": suma(d, "possessionLostCtrl"),
        "controles_fallidos": suma(d, "unsuccessfulTouch"),
        "duelos_ok": suma(d, "duelWon"),
        "duelos": suma(d, "duelWon") + suma(d, "duelLost"),
        "aereos_ok": suma(d, "aerialWon"),
        "aereos": suma(d, "aerialWon") + suma(d, "aerialLost"),
    }

    # --- Reglas: (puntos, texto con el dato) ---
    # Los umbrales están pensados para un jugador ofensivo de Premier.
    fortalezas = []
    debilidades = []

    if m["grandes_creadas_90"] >= 0.50:
        fortalezas.append((3, f"Creación: {t['grandes_creadas']:.0f} grandes ocasiones "
                              f"creadas ({m['grandes_creadas_90']:.2f} por 90)"))
    if m["pases_clave_90"] >= 2.0:
        fortalezas.append((2, f"Pases clave: {t['pases_clave']:.0f} "
                              f"({m['pases_clave_90']:.2f} por 90)"))
    if m["centros_90"] >= 3.0:
        fortalezas.append((2, f"Centros: {t['centros']:.0f} "
                              f"({m['centros_90']:.2f} por 90)"))
    if m["regates_90"] >= 2.0 and m["regates_pct"] >= 50:
        fortalezas.append((2, f"Regate: {t['regates_ok']:.0f} de {t['regates']:.0f} "
                              f"({m['regates_90']:.2f} por 90, {m['regates_pct']:.0f}% éxito)"))
    if m["xg_90"] >= 0.30:
        fortalezas.append((2, f"Llegada: {m['xg']:.2f} xG ({m['xg_90']:.2f} por 90)"))
    if m["toques_90"] >= 55:
        fortalezas.append((1, f"Participación: {t['toques']:.0f} toques "
                              f"({m['toques_90']:.0f} por 90)"))
    if m["recuperaciones_90"] >= 3.0:
        fortalezas.append((1, f"Recuperación: {t['recuperaciones']:.0f} "
                              f"({m['recuperaciones_90']:.2f} por 90)"))
    if m["pase_pct"] >= 85:
        fortalezas.append((2, f"Precisión de pase: {m['pase_pct']:.0f}%"))

    if m["perdidas_90"] >= 15:
        debilidades.append((3, f"Pérdidas: {t['perdidas']:.0f} "
                               f"({m['perdidas_90']:.1f} por 90)"))
    if m["controles_fallidos_90"] >= 2.0:
        debilidades.append((2, f"Controles fallidos: {t['controles_fallidos']:.0f} "
                               f"({m['controles_fallidos_90']:.1f} por 90)"))
    if m["duelos_pct"] < 45:
        debilidades.append((2, f"Duelos: gana {t['duelos_ok']:.0f} de {t['duelos']:.0f} "
                               f"({m['duelos_pct']:.0f}%)"))
    if m["aereos_pct"] < 40:
        debilidades.append((2, f"Juego aéreo: gana {t['aereos_ok']:.0f} de "
                               f"{t['aereos']:.0f} ({m['aereos_pct']:.0f}%)"))
    if m["goles_menos_xg"] <= -2:
        debilidades.append((3, f"Definición: {m['goles']:.0f} goles con "
                               f"{m['xg']:.2f} xG ({m['goles_menos_xg']:.2f})"))
    if m["grandes_falladas"] >= 5:
        debilidades.append((2, f"Grandes ocasiones falladas: "
                               f"{m['grandes_falladas']:.0f}"))
    if m["pase_campo_rival_pct"] < 75:
        debilidades.append((1, f"Pase en campo rival: "
                               f"{m['pase_campo_rival_pct']:.0f}% de acierto"))
    if m["centros_90"] >= 3.0 and m["centros_pct"] < 32:
        debilidades.append((1, f"Precisión de centro: {m['centros_pct']:.0f}%"))
    if m["entradas_pct"] < 45 and suma(d, "totalTackle") >= 15:
        debilidades.append((1, f"Entradas: solo gana el {m['entradas_pct']:.0f}%"))

    print(f"\n{df['player'].iloc[0]} | {temporada} | "
          f"{partidos} partidos | {minutos:.0f} minutos\n")

    print("FORTALEZAS")
    for _, texto in sorted(fortalezas, key=lambda x: x[0], reverse=True):
        print(f"  + {texto}")
    if not fortalezas:
        print("  (ninguna supera el umbral)")

    print("\nDEBILIDADES")
    for _, texto in sorted(debilidades, key=lambda x: x[0], reverse=True):
        print(f"  - {texto}")
    if not debilidades:
        print("  (ninguna supera el umbral)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Uso: python forta_debi.py "ruta/al/csv" [temporada]')
        sys.exit(1)
    analizar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)