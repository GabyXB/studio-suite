"""grid.py videos/<slug> <picture> <x0> <y0> <x1> <y1> : crop with a coordinate grid (full-picture pixels), to draw a cut-out line by hand -> videos/<slug>/grid.jpg. Same python as cut.py."""
import sys

import cv2

d, s, x0, y0, x1, y1 = *sys.argv[1:3], *map(int, sys.argv[3:7])
a = cv2.imread(f'{d}/pictures/{s}.jpg')
print(a.shape)
x1, y1 = min(x1, a.shape[1]), min(y1, a.shape[0])
c = a[y0:y1, x0:x1].copy()
k = 1500 / max(c.shape[:2])
c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
step = 100
for v in range((x0 // step + 1) * step, x1, step):
    cv2.line(c, (int((v - x0) * k), 0), (int((v - x0) * k), c.shape[0]), (255, 0, 255), 1)
    cv2.putText(c, str(v), (int((v - x0) * k) + 2, 14), 0, .45, (0, 0, 255), 1)
for v in range((y0 // step + 1) * step, y1, step):
    cv2.line(c, (0, int((v - y0) * k)), (c.shape[1], int((v - y0) * k)), (255, 0, 255), 1)
    cv2.putText(c, str(v), (2, int((v - y0) * k) - 2), 0, .45, (0, 0, 255), 1)
cv2.imwrite(f'{d}/grid.jpg', c)
