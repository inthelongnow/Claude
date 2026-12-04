#!/usr/bin/env bash
# Rebuild the Cayman Quest board from source.
# Needs: python3 (with shapely, fonttools, pymupdf, pypdf), node with playwright + chromium, pdftoppm (poppler).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/../../build}"
A="$HERE/assets"
mkdir -p "$A/fonts" "$A/icons" "$OUT"

# Free fonts (SIL Open Font License): Barlow, Barlow Semi Condensed, Lilita One
if [ ! -f "$A/fonts/LilitaOne-400.ttf" ]; then
  curl -s "https://fonts.googleapis.com/css2?family=Lilita+One&family=Barlow+Semi+Condensed:wght@500;600;700;800&family=Barlow:wght@400;500;600;700;800&display=swap" -o "$A/fonts/fonts.css"
  python3 - "$A/fonts" <<'PY'
import re, subprocess, sys, os
d = sys.argv[1]
css = open(os.path.join(d, 'fonts.css')).read()
for fam, style, wt, url, fmt in re.findall(r"font-family: '([^']+)';\s*font-style: (\w+);\s*font-weight: (\d+);.*?src: url\((\S+?)\) format\('(\w+)'\)", css, re.S):
    subprocess.run(['curl', '-s', '-o', os.path.join(d, f"{fam.replace(' ', '')}-{wt}.ttf"), url], check=True)
PY
fi
# Lucide icons (ISC licence)
if [ ! -d "$A/icons/package" ]; then
  (cd "$A/icons" && npm pack lucide-static@0.460.0 --silent >/dev/null && tar -xzf lucide-static-0.460.0.tgz)
fi

cd "$HERE"
python3 -c "
import sys; sys.path.insert(0, '.')
import cq_board as B, cq_render as R
B.build('data/grand_cayman.json', '$OUT/board.svg', proof=False); R.write_html('$OUT/board.svg', '$OUT/board.html')
B.build('data/grand_cayman.json', '$OUT/proof.svg', proof=True); R.write_html('$OUT/proof.svg', '$OUT/proof.html')
"
node render.js "$OUT/board.html" "$OUT/board_raw.pdf" -
node render.js "$OUT/proof.html" "$OUT/proof.pdf" -
python3 cq_pdfpost.py "$OUT/board_raw.pdf" "$OUT/board_PRINT-27x18in.pdf" "$OUT/board_print-at-home_Letter.pdf"
pdftoppm -r 300 -png -singlefile "$OUT/board_raw.pdf" "$OUT/board_8175x5475"
python3 -c "import sys; sys.path.insert(0, '.'); import cq_sim; cq_sim.boat_study(500)"
echo "Done: $OUT"
