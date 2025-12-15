#!/usr/bin/env python3
import json
import pathlib
import subprocess
import io
import base64

import qrcode

# Directorio de certificados FIRMADOS
CERT_DIR = pathlib.Path("data/blockchain_certificates")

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
    .row {{ display: flex; justify-content: space-between; align-items: flex-start; }}
    .qr {{ margin-left: 40px; }}
  </style>
</head>
<body>
  <div class="row">
    <div class="text">
      <h1>Universidad Nacional de Quilmes</h1>
      <h2>Certificado de aprobación</h2>
      <p>
        Se certifica que <strong>{name}</strong> ha obtenido el título de
        <strong>{degree}</strong> en <strong>{alumni}</strong>.
      </p>
      <p>
        Calificación final: <strong>{grade}</strong>.
      </p>
    </div>
    <div class="qr">
      <p style="font-size:12px;margin-bottom:4px;">Certificado firmado (JSON):</p>
      {qr_img_tag}
    </div>
  </div>
</body>
</html>
"""

def build_qr_img_tag(json_compact: str) -> str:
    """Genera un PNG con el JSON minificado y devuelve un <img> embebido en base64."""
    qr = qrcode.QRCode(
        version=None,            # que el lib elija versión adecuada
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4,
        border=2,
    )
    qr.add_data(json_compact)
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

    qr_img_tag = build_qr_img_tag(json_compact)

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

    # Minificar JSON para el QR (sin espacios ni saltos de línea)
    json_compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    # Construir HTML con datos + QR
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
    for json_file in CERT_DIR.glob("*.json"):
        print(f"Procesando {json_file}...")
        generate_pdf_for_cert(json_file)

if __name__ == "__main__":
    main()
