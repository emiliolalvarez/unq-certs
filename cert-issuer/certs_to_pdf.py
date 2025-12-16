#!/usr/bin/env python3
import json
import pathlib
import subprocess
import io
import base64
import os
import urllib.parse

import qrcode

# Directorio de certificados FIRMADOS
CERT_DIR = pathlib.Path("data/blockchain_certificates")

# Base URL del verifier (se toma de una variable de entorno)
# Ejemplo: VERIFIER_BASE_URL="https://www.example.com"
BASE_URL = os.environ.get("VERIFIER_BASE_URL", "https://localhost:8002")

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Certificado UNQ</title>
  <style>
    body {{ font-family: sans-serif; margin: 40px; }}
    h1 {{ font-size: 24px; margin-bottom: 0; }}
    h2 {{ font-size: 18px; margin-top: 5px; color: #555; }}
    p  {{ font-size: 14px; line-height: 1.4; }}
    .qr-container {{ margin-top: 40px; text-align: left; }}
    .qr-container img {{ width: 140px; height: auto; }}
    .qr-caption {{ font-size: 12px; margin-bottom: 4px; color: #555; }}
  </style>
</head>
<body>
  <h1>Universidad Nacional de Quilmes</h1>
  <h2>Certificado de aprobación</h2>
  <p>
    Se certifica que <strong>{name}</strong> ha obtenido el título de
    <strong>{degree}</strong> en <strong>{alumni}</strong>.
  </p>
  <p>
    Calificación final: <strong>{grade}</strong>.
  </p>

  <div class="qr-container">
    <div class="qr-caption">
      Escaneá este código para abrir el certificado firmado en el verificador:
    </div>
    {qr_img_tag}
  </div>
</body>
</html>
"""

def build_verifier_url(json_compact: str) -> str:
    """
    Construye la URL:
      BASE_URL?cert=<base64_url(json_compact)>
    usando base64 URL-safe y escapando para query string.
    """
    # Base64 URL-safe del JSON (sin saltos, sin espacios)
    b64 = base64.urlsafe_b64encode(json_compact.encode("utf-8")).decode("ascii")
    # Opcional: quitar padding '=' para acortar un poco
    b64_stripped = b64.rstrip("=")
    # Escapar para usar como valor de query param
    cert_param = urllib.parse.quote_plus(b64_stripped)
    # Armar la URL final
    return f"{BASE_URL}?cert={cert_param}"

def build_qr_img_tag(verifier_url: str) -> str:
    """Genera un PNG con la URL del verifier y devuelve un <img> embebido en base64."""
    qr = qrcode.QRCode(
        version=None,  # que la librería elija versión adecuada
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4,
        border=2,
    )
    qr.add_data(verifier_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    return f'<img src="data:image/png;base64,{png_b64}" alt="QR certificado" />'

def build_html_from_cert(cert: dict, json_compact: str) -> str:
    subj = cert.get("credentialSubject", {})
    name = subj.get("name", "")
    degree = subj.get("educationalCredentialAwarded", "")
    alumni = subj.get("alumniOf", {}).get("id", "")
    grade = subj.get("finalGrade", "")

    verifier_url = build_verifier_url(json_compact)
    qr_img_tag = build_qr_img_tag(verifier_url)

    return HTML_TEMPLATE.format(
        name=name,
        degree=degree,
        alumni=alumni,
        grade=grade,
        qr_img_tag=qr_img_tag,
    )

def generate_pdf_for_cert(json_path: pathlib.Path):
    # Leer JSON firmado tal cual
    raw = json_path.read_text(encoding="utf-8")
    data = json.loads(raw)

    # Minificar JSON para el parámetro (sin espacios ni saltos de línea)
    json_compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    # Construir HTML con datos + QR (que ahora apunta al verifier)
    html = build_html_from_cert(data, json_compact)

    # Generar PDF en el mismo directorio, mismo nombre base
    pdf_path = json_path.with_suffix(".pdf")

    # wkhtmltopdf lee HTML por stdin
    subprocess.run(
        ["wkhtmltopdf", "-", str(pdf_path)],
        input=html.encode("utf-8"),
        check=True
    )
    print(f"Generado PDF: {pdf_path}")

def main():
    print(f"Usando VERIFIER_BASE_URL = {BASE_URL}")
    for json_file in CERT_DIR.glob("*.json"):
        print(f"Procesando {json_file}...")
        generate_pdf_for_cert(json_file)

if __name__ == "__main__":
    main()
