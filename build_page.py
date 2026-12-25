"""Put the data, the text, the script and the chart style files into one page.  usage: build_page.py <folder with page.src.html, page.js, page.json> <chart style folder>
{{T:name}} in page.src.html is filled from "text" in page.json; <!--IF:name--> ... <!--/IF:name--> is left out when that text is empty."""
import sys, pathlib, re, json, html
d, k = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); s = (d / "page.src.html").read_text("utf8"); raw = (d / "page.json").read_text("utf8"); T = json.loads(raw)["text"]
while "<!--IF:" in s: s = re.sub(r"(?s)<!--IF:([\w-]+)-->(.*?)<!--/IF:\1-->", lambda m: m[2] if T[m[1]] else "", s)  # again for sections inside sections
s = re.sub(r"\{\{T:([\w-]+)\}\}", lambda m: html.escape(T[m[1]]), s)
s = re.sub(r'<link rel="stylesheet" href="\{\{SKILL\}\}/([^"]+)">', lambda m: "<style>" + (k / m[1]).read_text("utf8") + "</style>", s)
s = re.sub(r'<script src="\{\{SKILL\}\}/([^"]+)"></script>', lambda m: "<script>" + (k / m[1]).read_text("utf8").replace("</script", "<\\/script") + "</script>", s)
s = s.replace("{{JS}}", (d / "page.js").read_text("utf8")).replace("{{DATA}}", raw.replace("</", "<\\/")); assert "{{" not in re.sub(r"(?s)<script.*?</script>", "", s) and "<!--IF" not in s
(d / "out").mkdir(exist_ok=True); (d / "out/index.html").write_text(s, "utf8"); print("built", T["title"], len(s))
