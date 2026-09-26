#!/usr/bin/env bash
# Construye el informe final en PDF.
#
#   ./build.sh            → resources/tesina/Tesina.pdf
#   ./build.sh salida.pdf → ruta explícita
#
# Requiere pandoc y typst. Las fuentes vienen embebidas en typst, así que no
# hace falta instalar ninguna.

set -euo pipefail
cd "$(dirname "$0")"

salida="${1:-Tesina.pdf}"

# El orden de los capítulos es el orden alfabético de los archivos, que por eso
# van numerados. Ver README.md.
# `mapfile` no existe en el bash 3.2 que trae macOS; esto es portable.
capitulos=()
while IFS= read -r f; do capitulos+=("$f"); done < <(find cuerpo -name '*.md' | sort)

if [ ${#capitulos[@]} -eq 0 ]; then
  echo "No hay capítulos en cuerpo/" >&2
  exit 1
fi

pandoc metadata.yaml "${capitulos[@]}" \
  --from markdown+raw_attribute \
  --to typst \
  --template plantilla.typ \
  --pdf-engine typst \
  --resource-path .:figuras \
  --output "$salida"

echo "→ $salida  ($(du -h "$salida" | cut -f1), $(pdfinfo "$salida" 2>/dev/null | awk '/^Pages/{print $2" págs."}'))"
