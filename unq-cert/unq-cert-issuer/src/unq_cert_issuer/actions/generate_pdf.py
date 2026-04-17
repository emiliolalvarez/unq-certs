from __future__ import annotations

import base64
import io
import json
import subprocess
import urllib.parse
import zlib

from ..pipeline.context import PipelineContext, PipelineError

try:
    import qrcode
except ImportError:
    qrcode = None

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
    .qr-container img {{ width: 480px; height: auto; }}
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
  <p>Calificación final: <strong>{grade}</strong>.</p>
  <div class="qr-container">
    <div class="qr-caption">
      Escaneá este código para abrir el certificado firmado en el verificador:
    </div>
    {qr_img_tag}
  </div>
</body>
</html>
"""


def _build_verifier_url(cert_json: dict, base_url: str) -> str:
    compact = json.dumps(cert_json, ensure_ascii=True, separators=(",", ":"))
    compressed = zlib.compress(compact.encode("utf-8"), level=9)
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii")
    return f"{base_url}?cert={urllib.parse.quote_plus(b64)}"


def _build_qr_img_tag(url: str) -> str:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=4,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f'<img src="data:image/png;base64,{png_b64}" alt="QR certificado" />'


class GeneratePdfAction:
    @property
    def name(self) -> str:
        return "generate_pdf"

    def execute(self, context: PipelineContext) -> PipelineContext:
        if qrcode is None:
            context.errors.append(
                PipelineError(action=self.name, message="qrcode package not installed")
            )
            return context

        base_url = context.config.verifier_base_url
        output_dir = context.config.signed_certs_dir

        for cert_data in context.certificates:
            cert = cert_data.signed_certificate
            if cert is None:
                continue

            subj = cert.get("credentialSubject", {})
            verifier_url = _build_verifier_url(cert, base_url)
            qr_tag = _build_qr_img_tag(verifier_url)

            html = HTML_TEMPLATE.format(
                name=subj.get("name", ""),
                degree=subj.get("educationalCredentialAwarded", ""),
                alumni=subj.get("alumniOf", {}).get("id", ""),
                grade=subj.get("finalGrade", ""),
                qr_img_tag=qr_tag,
            )

            pdf_path = f"{output_dir}/{cert_data.uid}.pdf"
            subprocess.run(
                ["wkhtmltopdf", "-", pdf_path],
                input=html.encode("utf-8"),
                check=True,
                capture_output=True,
            )

        return context
