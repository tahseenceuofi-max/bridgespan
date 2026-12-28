"""Resolve FHWA's real download URL of the single-file, highway-bridges-only, fixed-width NBI zip for each year."""
import re, html, json, subprocess, sys
BASE = "https://www.fhwa.dot.gov/bridge/nbi/"
def get(url):
    return subprocess.run(["curl", "-sL", "--max-time", "90", url], capture_output=True, text=True, errors="replace").stdout
out = {}
for y in range(1992, 2026):
    page = get(f"{BASE}ascii{y}.cfm")
    links = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', page) if "disclaim" in h]
    cand = [l for l in links if "onefile" in l and "zip" in l and "del" not in l.split("nbiYear=")[1].split("&")[0].replace("nodel", "")]
    if not cand:
        out[y] = {"error": "no candidate", "links": links[:6]}; continue
    disc = get(BASE + cand[0])
    files = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', disc) if h.lower().endswith(".zip")]
    out[y] = {"disclaim": cand[0], "file": files[0] if files else None}
    print(y, cand[0], "->", out[y]["file"], flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
with open(sys.argv[1].replace("cg_urls.json", "cg_url_list.txt"), "w") as fh:
    for y, d in sorted(out.items()):
        if d.get("file"):
            fh.write(f"{y} {d['file'].split('/')[-1]}\n")
