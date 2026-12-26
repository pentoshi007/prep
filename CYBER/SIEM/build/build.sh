#!/usr/bin/env bash
# Build the combined Markdown and the PDF of the SIEM guide.
# Needs: pandoc, Node.js with Playwright (Chromium).   Usage: ./build/build.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$HERE")"
OUT_MD="$ROOT/SIEM-SOC-Analyst-Guide.md"
OUT_PDF="$ROOT/SIEM-SOC-Analyst-Guide.pdf"
TMP_HTML="$HERE/guide.html"

{
  echo "# SIEM for SOC Analysts: Splunk, Elastic and Microsoft Sentinel"
  echo
  echo "*A hands-on interview guide built on one fabricated company dataset (NovaTech Solutions).*"
  echo
  for f in "$ROOT"/guide/[0-9][0-9]-*.md; do
    echo; echo '<div style="page-break-before: always"></div>'; echo
    cat "$f"; echo
  done
} > "$OUT_MD"
echo "Wrote $OUT_MD ($(wc -l < "$OUT_MD") lines)"

# HTML: cover page + table of contents (chapters and sections) + chapters
pandoc "$ROOT"/guide/[0-9][0-9]-*.md \
  --from gfm --to html5 --standalone --toc --toc-depth=2 \
  --metadata title="SIEM for SOC Analysts" --metadata pagetitle="SIEM for SOC Analysts" \
  --css "$HERE/style.css" --embed-resources \
  --template "$HERE/template.html" -o "$TMP_HTML"

node "$HERE/render_pdf.js" "$TMP_HTML" "$OUT_PDF"
rm -f "$TMP_HTML"
echo "Wrote $OUT_PDF"
