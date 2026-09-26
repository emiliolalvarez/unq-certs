#!/usr/bin/env python3
"""Genera las figuras del capítulo 17 a partir de las mediciones de E2.

    python3 scripts/e2_figuras.py

Escribe SVG en `resources/tesina/figuras/`. Solo biblioteca estándar, igual que
`e2_measure.py`: las figuras se regeneran en cualquier máquina sin instalar nada,
y salen vectoriales, como pide `resources/tesina/ESTILO.md`.

Las cifras no se escriben a mano en ninguna parte: se derivan de los CSV, de modo
que si una medición cambia, la figura cambia con ella.
"""

import csv
import math
import os
import statistics as st

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "resources", "e2")
SALIDA = os.path.join(RAIZ, "resources", "tesina", "figuras")

SERIES = [
    ("BFA — nodo UNQ", "mediciones.csv"),
    ("Sepolia — publicnode", "mediciones_sepolia.csv"),
    ("Sepolia — Infura", "mediciones_sepolia_infura.csv"),
]

TIPOGRAFIA = "DejaVu Sans, Helvetica, sans-serif"
TINTA = "#1a1a1a"
GRIS = "#8a8a8a"
SUAVE = "#d8d8d8"


def leer(archivo):
    with open(os.path.join(DATOS, archivo)) as fh:
        return list(csv.DictReader(fh))


def cuantil(xs, p):
    """Interpolación lineal entre órdenes, el método que usa el capítulo."""
    xs = sorted(xs)
    if len(xs) == 1:
        return xs[0]
    i = p * (len(xs) - 1)
    bajo = int(i)
    return xs[bajo] + (xs[min(bajo + 1, len(xs) - 1)] - xs[bajo]) * (i - bajo)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def texto(x, y, s, tam=11, ancla="middle", peso="normal", color=TINTA):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{TIPOGRAFIA}" '
        f'font-size="{tam}" font-weight="{peso}" fill="{color}" '
        f'text-anchor="{ancla}">{esc(s)}</text>'
    )


def envolver(ancho, alto, cuerpo):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" '
        f'viewBox="0 0 {ancho} {alto}">\n'
        f'<rect width="{ancho}" height="{alto}" fill="#ffffff"/>\n'
        + "\n".join(cuerpo)
        + "\n</svg>\n"
    )


def guardar(nombre, svg):
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, nombre)
    with open(ruta, "w") as fh:
        fh.write(svg)
    print(f"→ {os.path.relpath(ruta, RAIZ)}")


# ───────────────────────── Figura: costo por credencial ─────────────────────────


def figura_costo():
    """Gas por credencial según el tamaño del lote, en ejes logarítmicos.

    En log-log el decaimiento hiperbólico es una recta de pendiente −1, que es
    exactamente el argumento del anclaje por lotes.
    """
    puntos = {}
    for fila in leer("mediciones.csv"):
        lote = int(fila["batch_size"])
        puntos.setdefault(lote, []).append(
            int(fila["gas_used"]) / int(fila["certs_requested"])
        )
    serie = [(k, st.median(v)) for k, v in sorted(puntos.items())]

    A, H = 560, 300
    ix, dx, sy, iy = 62, 20, 28, 56
    px, py = A - ix - dx, H - sy - iy

    def X(lote):
        return ix + (math.log10(lote) / math.log10(100)) * px

    lo, hi = 100, 100000

    def Y(gas):
        t = (math.log10(gas) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
        return sy + (1 - t) * py

    c = []
    for gas in (100, 1000, 10000, 100000):
        y = Y(gas)
        c.append(f'<line x1="{ix}" y1="{y:.1f}" x2="{ix+px}" y2="{y:.1f}" stroke="{SUAVE}" stroke-width="1"/>')
        etiqueta = f"{gas:,}".replace(",", ".")
        c.append(texto(ix - 10, y + 4, etiqueta, 10, "end", color=GRIS))
    for lote in (1, 10, 50, 100):
        x = X(lote)
        c.append(f'<line x1="{x:.1f}" y1="{sy}" x2="{x:.1f}" y2="{sy+py}" stroke="{SUAVE}" stroke-width="1"/>')
        c.append(texto(x, sy + py + 18, str(lote), 10, color=GRIS))

    # Recta de pendiente −1 anclada en el primer punto: el decaimiento ideal.
    l0, g0 = serie[0]
    c.append(
        f'<line x1="{X(l0):.1f}" y1="{Y(g0):.1f}" x2="{X(100):.1f}" y2="{Y(g0/100):.1f}" '
        f'stroke="{GRIS}" stroke-width="1" stroke-dasharray="4 3"/>'
    )

    d = " ".join(("M" if i == 0 else "L") + f"{X(l):.1f},{Y(g):.1f}" for i, (l, g) in enumerate(serie))
    c.append(f'<path d="{d}" fill="none" stroke="{TINTA}" stroke-width="1.8"/>')
    for lote, gas in serie:
        c.append(f'<circle cx="{X(lote):.1f}" cy="{Y(gas):.1f}" r="4" fill="{TINTA}"/>')
        v = f"{gas:,.0f}".replace(",", ".") if gas >= 1000 else f"{gas:.0f}"
        c.append(texto(X(lote), Y(gas) - 12, v, 10, peso="bold"))

    c.append(f'<line x1="{ix}" y1="{sy+py}" x2="{ix+px}" y2="{sy+py}" stroke="{TINTA}" stroke-width="1"/>')
    c.append(f'<line x1="{ix}" y1="{sy}" x2="{ix}" y2="{sy+py}" stroke="{TINTA}" stroke-width="1"/>')
    c.append(texto(ix + px / 2, H - 16, "Certificados por lote", 11))
    c.append(
        f'<text x="16" y="{sy+py/2:.1f}" font-family="{TIPOGRAFIA}" font-size="11" '
        f'fill="{TINTA}" text-anchor="middle" transform="rotate(-90 16 {sy+py/2:.1f})">'
        f"Gas por credencial</text>"
    )
    c.append(texto(X(100) - 8, Y(serie[0][1] / 100) + 22, "pendiente −1", 9, "end", color=GRIS))

    guardar("e2-costo-por-credencial.svg", envolver(A, H, c))
    return serie


# ───────────────────────── Figura: distribución de latencias ─────────────────────────


def figura_latencias():
    """Caja y bigotes con todos los puntos, en eje logarítmico.

    El informe de E2 advierte que con 16-20 muestras un percentil aislado no es
    sólido —en la serie de Infura el p90 salta de 11 s a 70 s según cómo se
    redondee el índice— y recomienda publicar la serie completa. Eso se hace acá:
    la caja resume, y los puntos muestran cada corrida.
    """
    datos = []
    for nombre, archivo in SERIES:
        xs = [
            float(f["submit_to_block_s"])
            for f in leer(archivo)
            if f.get("submit_to_block_s")
        ]
        datos.append((nombre, sorted(xs)))

    A, H = 560, 260
    ix, dx, sy, iy = 150, 28, 26, 52
    px, py = A - ix - dx, H - sy - iy
    lo, hi = 2.0, 120.0

    def X(s):
        t = (math.log10(s) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
        return ix + t * px

    c = []
    for s in (2, 5, 10, 20, 50, 100):
        x = X(s)
        c.append(f'<line x1="{x:.1f}" y1="{sy}" x2="{x:.1f}" y2="{sy+py}" stroke="{SUAVE}" stroke-width="1"/>')
        c.append(texto(x, sy + py + 18, f"{s} s", 10, color=GRIS))

    paso = py / len(datos)
    for i, (nombre, xs) in enumerate(datos):
        cy = sy + paso * (i + 0.5)
        q1, med, q3 = cuantil(xs, 0.25), st.median(xs), cuantil(xs, 0.75)
        alto = 20

        c.append(
            f'<line x1="{X(min(xs)):.1f}" y1="{cy:.1f}" x2="{X(max(xs)):.1f}" y2="{cy:.1f}" '
            f'stroke="{GRIS}" stroke-width="1"/>'
        )
        for extremo in (min(xs), max(xs)):
            c.append(
                f'<line x1="{X(extremo):.1f}" y1="{cy-6:.1f}" x2="{X(extremo):.1f}" '
                f'y2="{cy+6:.1f}" stroke="{GRIS}" stroke-width="1"/>'
            )
        c.append(
            f'<rect x="{X(q1):.1f}" y="{cy-alto/2:.1f}" width="{X(q3)-X(q1):.1f}" '
            f'height="{alto}" fill="#ffffff" stroke="{TINTA}" stroke-width="1.2"/>'
        )
        c.append(
            f'<line x1="{X(med):.1f}" y1="{cy-alto/2:.1f}" x2="{X(med):.1f}" '
            f'y2="{cy+alto/2:.1f}" stroke="{TINTA}" stroke-width="2.4"/>'
        )
        for j, v in enumerate(xs):
            desplazamiento = ((j % 3) - 1) * 4.0
            c.append(
                f'<circle cx="{X(v):.1f}" cy="{cy+desplazamiento:.1f}" r="1.9" '
                f'fill="{TINTA}" fill-opacity="0.45"/>'
            )

        c.append(texto(ix - 14, cy - 1, nombre, 10.5, "end", peso="bold"))
        c.append(
            texto(ix - 14, cy + 12, f"n = {len(xs)}   máx/mediana = {max(xs)/med:.1f}×",
                  9, "end", color=GRIS)
        )

    c.append(f'<line x1="{ix}" y1="{sy+py}" x2="{ix+px}" y2="{sy+py}" stroke="{TINTA}" stroke-width="1"/>')
    c.append(texto(ix + px / 2, H - 14, "Tiempo entre el envío del lote y su inclusión en bloque", 11))

    guardar("e2-latencias.svg", envolver(A, H, c))
    return datos


if __name__ == "__main__":
    costo = figura_costo()
    lat = figura_latencias()
    print()
    print("Costo por credencial (mediana):")
    for lote, gas in costo:
        print(f"  lote {lote:>3}: {gas:>9.1f} gas/cert")
    print("Latencias submit→block:")
    for nombre, xs in lat:
        print(
            f"  {nombre:24} n={len(xs):>3} mín={min(xs):>6.2f} Q1={cuantil(xs,.25):>6.2f} "
            f"med={st.median(xs):>6.2f} Q3={cuantil(xs,.75):>6.2f} máx={max(xs):>6.2f} "
            f"({max(xs)/st.median(xs):.1f}×)"
        )
