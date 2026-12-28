"""State bounding boxes from FHWA's 2025 file (Items 16/17 as DMS), 0.2th-99.8th percentiles plus 0.3 degrees."""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbi_parse as P
root = sys.argv[1]
pts = collections.defaultdict(lambda: ([], []))
with open(os.path.join(root, "raw", "cg_txt", "2025.txt"), encoding="latin-1") as fh:
    for line in fh:
        line = line.rstrip("\r\n").ljust(445)
        st = int(P.field(line, "1")[:2])
        a, b = P.dms(P.field(line, "16"), 2), P.dms(P.field(line, "17"), 3)
        if a is None or b is None:
            continue
        if st not in (64, 66, 68, 69, 70):
            b = -b
        pts[st][0].append(a); pts[st][1].append(b)
def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, max(0, int(p * len(v))))]
boxes = {}
for st, (la, lo) in pts.items():
    boxes[st] = [round(q(la, .002) - .3, 3), round(q(la, .998) + .3, 3), round(q(lo, .002) - .3, 3), round(q(lo, .998) + .3, 3)]
json.dump(boxes, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "state_boxes.json"), "w"))
print(len(boxes), boxes.get(17), boxes.get(2), boxes.get(66), boxes.get(72))
