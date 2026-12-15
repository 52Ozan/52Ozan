import csv, re, sys
sys.path.insert(0, '/tmp/claude-0/s/681120446231/scratchpad/oi_tools')
from poi_terms import T
R = [(pid, re.compile(rx, re.I), re.compile(m, re.I) if m else None) for pid, (c, rx, m) in T.items()]
r = csv.reader(sys.stdin); w = csv.writer(sys.stdout); h = next(r); w.writerow(['poi'] + h)
for row in r:
    if len(row) < 8: continue
    t = row[7]
    for pid, a, m in R:
        if a.search(t) and (m is None or m.search(t)): w.writerow([pid] + row)
