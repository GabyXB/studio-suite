"""Cuts people out of the pictures along hand-drawn lines (videos/<slug>/cuts.json) -> videos/<slug>/art/<name>.png, and draws cuts.jpg to look at. cut.py videos/<slug> [name ...]
Needs OpenCV: run with analysis/editing/venv/Scripts/python.exe."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

H = Path(sys.argv[1])
(H / 'art').mkdir(exist_ok=True)
C = json.loads((H / 'cuts.json').read_text(encoding='utf8'))
sheet = []
for name in sys.argv[2:] or C:
    q = C[name]
    a = cv2.imread(str(H / f"pictures/{q['src']}.jpg"))
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(q['line'], np.int32)], 255)
    for h in q.get('holes', []):
        cv2.fillPoly(m, [np.array(h, np.int32)], 0)
    r = q.get('band', 12)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    x, y, w, h = cv2.boundingRect(m)
    p = 3 * r
    x0, y0, x1, y1 = max(0, x - p), max(0, y - p), min(a.shape[1], x + w + p), min(a.shape[0], y + h + p)
    a, m = a[y0:y1, x0:x1], m[y0:y1, x0:x1]
    # the hand-drawn line is right to about the band; inside the band the picture itself decides
    sure, maybe = cv2.erode(m, k), cv2.dilate(m, k)
    g = np.where(sure > 0, cv2.GC_FGD, np.where(maybe == 0, cv2.GC_BGD, np.where(m > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD))).astype(np.uint8)
    cv2.grabCut(a, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    f = np.where((g == 1) | (g == 3), 255, 0).astype(np.uint8)
    f = cv2.morphologyEx(cv2.medianBlur(f, 9), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(f)
    f = np.where(np.isin(lab, [i for i in range(1, n) if st[i, 4] > 4000]), 255, 0).astype(np.uint8)
    f = cv2.GaussianBlur(cv2.erode(f, np.ones((3, 3), np.uint8)), (5, 5), 0)
    cv2.imwrite(str(H / f'art/{name}.png'), np.dstack([a, f]))
    print(name, a.shape[1], a.shape[0], 'from', x0, y0)
    z = a * (f[..., None] / 255) + np.array([200, 60, 200]) * (1 - f[..., None] / 255)
    s = 1100 / z.shape[0]
    sheet.append(cv2.resize(z.astype(np.uint8), None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
cv2.imwrite(str(H / 'cuts.jpg'), np.hstack(sheet))
