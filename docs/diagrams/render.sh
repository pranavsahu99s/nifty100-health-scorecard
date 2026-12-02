#!/usr/bin/env bash
# Re-render every Mermaid diagram in src/ to PNG (3x, for print) and SVG.
# Needs Node.js. First run downloads @mermaid-js/mermaid-cli via npx.
# To use an installed Chrome instead of puppeteer's download, point PUPPETEER_CONFIG
# at a JSON file such as {"executablePath": "/usr/bin/google-chrome-stable"}.
set -euo pipefail
cd "$(dirname "$0")/src"
extra=()
[ -n "${PUPPETEER_CONFIG:-}" ] && extra=(-p "$PUPPETEER_CONFIG")
for f in *.mmd; do
  n="${f%.mmd}"
  w=1400
  [ "$n" = 11_gantt_timeline ] && w=860  # narrower canvas keeps the Gantt labels large in print
  npx -y -p @mermaid-js/mermaid-cli@11.4.2 mmdc -q "${extra[@]}" -i "$f" -o "../$n.png" -c mermaid-config.json -b white -s 3 -w $w
  npx -y -p @mermaid-js/mermaid-cli@11.4.2 mmdc -q "${extra[@]}" -i "$f" -o "../$n.svg" -c mermaid-config.json -b white
  echo "rendered $n"
done
