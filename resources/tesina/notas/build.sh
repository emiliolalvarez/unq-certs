#!/usr/bin/env bash
# Construye las dos notas del Artículo 35 en un PDF.
#
#   ./build.sh   → Notas_presentacion.pdf
#
# Van aparte del informe: no forman parte de él, lo acompañan.

set -euo pipefail
cd "$(dirname "$0")"

pandoc Notas_presentacion.md \
  --from markdown+raw_attribute \
  --pdf-engine typst \
  -V papersize=a4 \
  -V margin-x=2.5cm \
  -V margin-y=2.5cm \
  -V mainfont="Libertinus Serif" \
  --output Notas_presentacion.pdf

echo "→ Notas_presentacion.pdf"
