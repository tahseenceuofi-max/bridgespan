import re, sys, html
for f in sys.argv[1:]:
    s = open(f, encoding="utf-8", errors="replace").read()
    links = re.findall(r'href="([^"]+)"', s)
    keep = [html.unescape(l) for l in links if re.search(r'\.(zip|json|xlsx?|csv|txt|pdf)|disclaim|nbi_data|ascii\d|snbi', l, re.I)]
    print("==", f, len(keep))
    for l in dict.fromkeys(keep):
        print("  ", l)
