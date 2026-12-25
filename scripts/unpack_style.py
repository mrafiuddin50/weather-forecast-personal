"""Get the chart style files back out of a page that was already built, so they do not have to be kept in the repository.
usage: unpack_style.py <built index.html> <page.src.html> <new style folder>"""
import sys, re, base64, io, pathlib
page, src, out = pathlib.Path(sys.argv[1]).read_text("utf8"), pathlib.Path(sys.argv[2]).read_text("utf8"), pathlib.Path(sys.argv[3])
TAG = re.compile(r'<link rel="stylesheet" href="\{\{SKILL\}\}/([^"]+)">|<script src="\{\{SKILL\}\}/([^"]+)"></script>'); i = 0
for m in TAG.finditer(src):  # the files were put in whole, in this order
    css = bool(m[1]); a, b = ("<style>", "</style>") if css else ("<script>", "</script>"); i = page.index(a, i) + len(a); j = page.index(b, i); t = page[i:j]; i = j
    f = out / (m[1] or m[2]); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t if css else t.replace("<\\/script", "</script"), "utf8"); print(f.name, len(t))
from fontTools.ttLib import TTFont
fonts = out / "assets/fonts"; fonts.mkdir(parents=True, exist_ok=True); n = 0
for f in out.rglob("*.css"):  # the drawing program needs the fonts as .ttf
    for face in re.findall(r"@font-face\s*\{(.*?)\}", f.read_text("utf8"), re.S):
        d = re.search(r"base64,([A-Za-z0-9+/=]+)", face); w = re.search(r"font-weight:\s*(\w+)", face); s = re.search(r"font-style:\s*(\w+)", face)
        if d: t = TTFont(io.BytesIO(base64.b64decode(d[1]))); t.flavor = None; t.save(fonts / f"FamiljenGrotesk-{w[1] if w else 400}{'-italic' if s and s[1] == 'italic' else ''}.ttf"); n += 1
print(n, "fonts"); assert n >= 2, "fonts not found in the page"
