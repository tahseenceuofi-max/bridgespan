"""Parse FHWA's Detailed Code Mapping page into {item heading: [rows]} (document order)."""
import re, html, json, sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8", errors="replace").read()
s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
tokens = [(m.start(), "h", m.group(1)) for m in re.finditer(r"<h[2-4][^>]*>(.*?)</h[2-4]>", s, re.S)]
tokens += [(m.start(), "t", m.group(0)) for m in re.finditer(r"<table.*?</table>", s, re.S)]
tokens.sort()
clean = lambda x: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
res, main, sub = [], None, None
for _, kind, body in tokens:
    if kind == "h":
        h = clean(body)
        if re.match(r"B\.[A-Z]+\.\d", h):
            main, sub = h, "mapping"
        elif main:
            sub = h
        continue
    if not main:
        continue
    rows = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if cells:
            rows.append(cells)
    res.append({"item": main, "part": sub, "rows": rows})
json.dump(res, open(out, "w"), indent=1)
for r in res:
    print(f"{r['item'][:70]:70s} | {r['part'][:28]:28s} | {len(r['rows'])} rows | {r['rows'][0] if r['rows'] else ''}")
