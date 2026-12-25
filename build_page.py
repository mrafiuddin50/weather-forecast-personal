"""Put the data, the script and the chart style files into one page.  usage: build_page.py <folder with page.src.html, page.js, page.json> <chart style folder>"""
import sys, pathlib, re
d, k = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); s = (d / "page.src.html").read_text("utf8")
s = re.sub(r'<link rel="stylesheet" href="\{\{SKILL\}\}/([^"]+)">', lambda m: "<style>" + (k / m[1]).read_text("utf8") + "</style>", s)
s = re.sub(r'<script src="\{\{SKILL\}\}/([^"]+)"></script>', lambda m: "<script>" + (k / m[1]).read_text("utf8").replace("</script", "<\\/script") + "</script>", s)
s = s.replace("{{JS}}", (d / "page.js").read_text("utf8")).replace("{{DATA}}", (d / "page.json").read_text("utf8").replace("</", "<\\/")); assert "{{" not in re.sub(r"(?s)<script.*?</script>", "", s)
(d / "out").mkdir(exist_ok=True); (d / "out/index.html").write_text(s, "utf8"); print(len(s))
