#!/usr/bin/env python3
"""Genera los diagramas de la Parte II del informe.

    python3 scripts/arquitectura_figuras.py

Escribe SVG en `resources/tesina/figuras/`. Solo biblioteca estándar, igual que
`e2_figuras.py`: se regeneran en cualquier máquina y salen vectoriales, como pide
`resources/tesina/ESTILO.md`.

Los diagramas en texto del repositorio sirven para leer en una terminal; estos
son su equivalente para una hoja A4.
"""

import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "resources", "tesina", "figuras")

TIPO = "DejaVu Sans, Helvetica, sans-serif"
MONO = "DejaVu Sans Mono, monospace"
TINTA = "#1a1a1a"
GRIS = "#7a7a7a"
SUAVE = "#c9c9c9"
FONDO = "#f4f4f4"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def txt(x, y, s, tam=10, ancla="middle", peso="normal", color=TINTA, fuente=TIPO):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fuente}" font-size="{tam}" '
        f'font-weight="{peso}" fill="{color}" text-anchor="{ancla}">{esc(s)}</text>'
    )


def caja(x, y, w, h, titulo, sub=None, relleno="#ffffff", borde=TINTA, grosor=1.2, r=3):
    o = [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
        f'fill="{relleno}" stroke="{borde}" stroke-width="{grosor}"/>'
    ]
    if sub:
        o.append(txt(x + w / 2, y + h / 2 - 2, titulo, 10, peso="bold", fuente=MONO))
        o.append(txt(x + w / 2, y + h / 2 + 11, sub, 8.5, color=GRIS))
    else:
        o.append(txt(x + w / 2, y + h / 2 + 3.5, titulo, 10, peso="bold"))
    return o


def flecha(x1, y1, x2, y2, guion=None, color=TINTA):
    d = f' stroke-dasharray="{guion}"' if guion else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{color}" stroke-width="1"{d} marker-end="url(#punta)"/>'
    )


def envolver(w, h, cuerpo):
    defs = (
        '<defs><marker id="punta" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{TINTA}"/></marker></defs>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">\n{defs}\n'
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>\n'
        + "\n".join(cuerpo)
        + "\n</svg>\n"
    )


def guardar(nombre, svg):
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, nombre)
    with open(ruta, "w") as fh:
        fh.write(svg)
    print(f"→ {os.path.relpath(ruta, RAIZ)}")


# ──────────────────────────── Arquitectura ────────────────────────────


def figura_arquitectura():
    """Los siete servicios, el perímetro TLS y las dos dependencias de estado."""
    W, H = 560, 430
    c = []

    c.append(txt(W / 2, 20, "Navegador", 10, peso="bold"))
    c.append(flecha(W / 2, 26, W / 2, 46))
    c.append(txt(W / 2 + 52, 40, "HTTPS", 8, color=GRIS))

    # Perímetro: todo lo de adentro es red interna.
    c.append(
        f'<rect x="20" y="52" width="{W-40}" height="248" rx="5" fill="none" '
        f'stroke="{SUAVE}" stroke-width="1" stroke-dasharray="5 4"/>'
    )
    c.append(txt(W - 26, 292, "red interna", 8, ancla="end", color=GRIS))

    # El microsite es el único expuesto: termina TLS y enruta.
    c += caja(60, 62, W - 120, 40, "unq-cert-microsite",
              "nginx · SPA · terminación TLS · auth_request", relleno=FONDO)

    servicios = [
        ("unq-cert-auth", "sesión y usuarios"),
        ("unq-cert-tools", "credencial sin firmar"),
        ("unq-cert-email", "envío al titular"),
        ("unq-cert-issuer", "anclaje y revocación"),
        ("unq-cert-verifier", "verificación"),
        ("unq-did-resolver", "identidad del emisor"),
    ]
    cw, ch, sep = 168, 40, 8
    x0 = (W - (3 * cw + 2 * sep)) / 2
    for i, (n, s) in enumerate(servicios):
        col, fil = i % 3, i // 3
        x = x0 + col * (cw + sep)
        y = 128 + fil * (ch + 16)
        c += caja(x, y, cw, ch, n, s)
        if fil == 0:
            c.append(flecha(x + cw / 2, 102, x + cw / 2, y - 4, guion="3 3", color=GRIS))

    # El verificador resuelve identidad contra el resolvedor propio.
    c.append(flecha(x0 + 2 * (cw + sep) + cw / 2, 224, x0 + 2 * (cw + sep) + cw / 2, 240))

    # Estado compartido.
    c += caja(x0, 316, cw, 36, "MySQL", "estado de emisión y revocación", relleno=FONDO)
    c += caja(x0 + cw + sep, 316, cw, 36, "RabbitMQ", "cola de emisión y de correo", relleno=FONDO)
    c += caja(x0 + 2 * (cw + sep), 316, cw, 36, "Red de anclaje", "Ethereum · BFA", relleno=FONDO)

    for i in (0, 1, 2):
        c.append(flecha(x0 + i * (cw + sep) + cw / 2, 224, x0 + i * (cw + sep) + cw / 2, 312,
                        guion="3 3", color=SUAVE))

    c.append(txt(W / 2, 380,
                 "Flecha llena: dependencia directa. Flecha punteada: enrutamiento o estado compartido.",
                 8.5, color=GRIS))
    c.append(txt(W / 2, 396,
                 "El microsite es el único servicio expuesto; el resto no sale de la red interna.",
                 8.5, color=GRIS))

    guardar("arquitectura-servicios.svg", envolver(W, H, c))


# ──────────────────────── Pipeline de emisión ────────────────────────


def figura_pipeline():
    """Las trece acciones, agrupadas por dónde se va el tiempo (capítulo 17)."""
    W, H = 560, 300
    c = []

    bandas = [
        ("Preparación local", ["Canonicalizar", "Hashear", "Construir el árbol"],
         "≤ 1,4 % del tiempo"),
        ("Interacción con la red", ["Comprobar saldo", "Crear la transacción", "Firmar",
                                    "Difundir", "Esperar confirmación"],
         "≈ 98,6 % del tiempo"),
        ("Cierre", ["Generar pruebas", "Insertarlas", "Persistir", "Guardar", "PDF con QR"],
         None),
    ]

    y = 34
    c.append(txt(W / 2, 18, "Una sola transacción por lote, cualquiera sea su tamaño", 9, color=GRIS))

    for nombre, pasos, nota in bandas:
        alto = 30
        ancho_util = W - 150
        pw = (ancho_util - (len(pasos) - 1) * 6) / len(pasos)
        c.append(txt(20, y + alto / 2 + 3.5, nombre, 9.5, ancla="start", peso="bold"))
        for i, p in enumerate(pasos):
            x = 130 + i * (pw + 6)
            relleno = FONDO if nombre.startswith("Interacción") else "#ffffff"
            c.append(
                f'<rect x="{x:.1f}" y="{y}" width="{pw:.1f}" height="{alto}" rx="3" '
                f'fill="{relleno}" stroke="{TINTA}" stroke-width="1"/>'
            )
            c.append(txt(x + pw / 2, y + alto / 2 + 3, p, 7.5))
            if i < len(pasos) - 1:
                c.append(flecha(x + pw, y + alto / 2, x + pw + 5, y + alto / 2))
        if nota:
            c.append(txt(W - 20, y + alto + 14, nota, 8.5, ancla="end", color=GRIS))
        y += alto + (30 if nota else 22)
        if nombre != bandas[-1][0]:
            c.append(flecha(W / 2, y - 16, W / 2, y - 4, color=GRIS))

    c.append(txt(W / 2, y + 16,
                 "El trabajo local no crece de forma apreciable con el tamaño del lote:",
                 8.5, color=GRIS))
    c.append(txt(W / 2, y + 30,
                 "lo que se espera es que la red produzca un bloque.", 8.5, color=GRIS))

    guardar("pipeline-emision.svg", envolver(W, H, c))


# ──────────────── Grafo de pasos de verificación ────────────────


def figura_verificacion():
    """Los quince pasos y sus dependencias, por niveles."""
    W, H = 560, 340
    c = []

    niveles = [
        ["s01"],
        ["s02", "s03", "s08", "s13", "s14"],
        ["s04", "s06", "s09", "s12"],
        ["s05", "s10", "s15"],
        ["s07"],
        ["s11"],
    ]
    dep = {
        "s02": ["s01"], "s03": ["s01"], "s08": ["s01"], "s13": ["s01"], "s14": ["s01"],
        "s04": ["s02", "s03"], "s06": ["s02"], "s09": ["s08"], "s12": ["s08"],
        "s05": ["s02", "s04"], "s10": ["s09"], "s15": ["s08", "s09"],
        "s07": ["s05", "s06"], "s11": ["s07", "s10"],
    }
    etiqueta = {
        "s01": "parsear", "s02": "decodificar", "s03": "hash local", "s04": "comparar",
        "s05": "Merkle", "s06": "transacción", "s07": "ancla", "s08": "resolver DID",
        "s09": "clave", "s10": "dirección", "s11": "emisor", "s12": "revocación",
        "s13": "expiración", "s14": "vigencia", "s15": "método",
    }

    bw, bh = 74, 26
    pos = {}
    for fila, nivel in enumerate(niveles):
        y = 28 + fila * 48
        ancho = len(nivel) * bw + (len(nivel) - 1) * 8
        x0 = (W - ancho) / 2
        for i, n in enumerate(nivel):
            x = x0 + i * (bw + 8)
            pos[n] = (x + bw / 2, y, x + bw / 2, y + bh)

    for n, padres in dep.items():
        cx, cy, _, _ = pos[n]
        for p in padres:
            _, _, px, py = pos[p]
            c.append(
                f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{cx:.1f}" y2="{cy-2:.1f}" '
                f'stroke="{SUAVE}" stroke-width="1"/>'
            )

    for n, (cx, y, _, _) in pos.items():
        destacado = n in ("s04", "s05", "s07", "s11")
        c.append(
            f'<rect x="{cx-bw/2:.1f}" y="{y}" width="{bw}" height="{bh}" rx="3" '
            f'fill="{"#eeeeee" if destacado else "#ffffff"}" stroke="{TINTA}" '
            f'stroke-width="{1.6 if destacado else 1}"/>'
        )
        c.append(txt(cx, y + 11, n, 8, peso="bold", fuente=MONO))
        c.append(txt(cx, y + 21, etiqueta[n], 7.5, color=GRIS))

    c.append(txt(W / 2, H - 26,
                 "Sombreados: el núcleo criptográfico. Un paso corre si sus dependencias se satisfacen,",
                 8.5, color=GRIS))
    c.append(txt(W / 2, H - 13,
                 "de modo que un fallo no impide diagnosticar las ramas independientes.", 8.5, color=GRIS))

    guardar("verificacion-grafo.svg", envolver(W, H, c))


if __name__ == "__main__":
    figura_arquitectura()
    figura_pipeline()
    figura_verificacion()
