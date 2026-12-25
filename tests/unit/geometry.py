import numpy as np, cv2
from src.measurement.geometry import circle, edges, judge

for v in [9.9, 10, 10.1]:
    assert judge("length", v, 10, 9.9, 10.1)["status"] == "OK"
assert judge("length", 10.2, 10, 9.9, 10.1)["status"] == "NG"
for dark in [True, False]:
    im = np.full((200, 320), 255 if dark else 0, np.uint8)
    for x in [90, 240]:
        cv2.circle(im, (x, 100), 40, 0 if dark else 255, -1)
    a, b = edges(im, [0, 0, 320, 200], np.diag([0.1, 0.1, 1]), dark)
    assert abs(circle(a)[1] * 2 - 8) < 0.15
    assert abs(np.linalg.norm(circle(a)[0] - circle(b)[0]) - 15) < 0.02
print("diameter, hole, spacing and tolerance OK")
