"""Rebuild the combined Markdown and the PDF from frontend/guide/*.md.

Usage (from the repo root):  python3 frontend/build/build.py
Needs: pandoc, Node.js and Playwright with Chromium (used to print the PDF).
"""
import glob, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # frontend/
OUT_MD = os.path.join(ROOT, 'Real-World-Frontend-Engineering.md')
OUT_PDF = os.path.join(ROOT, 'Real-World-Frontend-Engineering.pdf')
TMP_MD = os.path.join(HERE, 'pdf.md')
TMP_HTML = os.path.join(HERE, 'guide.html')

parts = sorted(glob.glob(os.path.join(ROOT, 'guide', '*.md')))
txt = "\n\n".join(open(p, encoding='utf-8').read() for p in parts)

# 1) Combined Markdown: drop the YAML front matter, turn page breaks into rules
md = re.sub(r'\A---\n.*?\n---\n', '', txt, flags=re.S)
md = ("# Real-World Frontend Engineering\n"
      "### React + Next.js In Depth: Internals, Performance, Security, Machine Coding & System Design\n\n" + md)
open(OUT_MD, 'w', encoding='utf-8').write(md.replace('\\newpage', '---'))

# 2) PDF: HTML via pandoc, then print with Chromium. Emoji swapped for glyphs DejaVu fonts have.
pdf = txt.replace('\\newpage', '<div class="pb"></div>')
for a, b in {'✅': '✔', '❌': '✘', '💥': '(crash)', '🪙': '●', '⚠️': '(!)', '❗': '!'}.items():
    pdf = pdf.replace(a, b)
open(TMP_MD, 'w', encoding='utf-8').write(pdf)
subprocess.run(['pandoc', TMP_MD, '-s', '--toc', '--toc-depth=1', '--highlight-style=tango',
                '--metadata', 'toc-title=Contents', '-c', os.path.join(HERE, 'style.css'),
                '--embed-resources', '-o', TMP_HTML], check=True)
subprocess.run(['node', os.path.join(HERE, 'pdf.js'), TMP_HTML, OUT_PDF], check=True)
os.remove(TMP_MD); os.remove(TMP_HTML)
print('Wrote', OUT_MD, 'and', OUT_PDF)
