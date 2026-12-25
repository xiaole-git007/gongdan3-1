from .calibration import plane, check, cv2, np


def edges(gray, roi, h, dark):
    x, y, w, t = map(int, roi)
    check(
        x >= 0
        and y >= 0
        and w > 12
        and t > 12
        and x + w <= gray.shape[1]
        and y + t <= gray.shape[0],
        "测量框越界或过小",
    )
    crop = cv2.GaussianBlur(gray[y : y + t, x : x + w], (5, 5), 1)
    check(crop.std() > 10, "目标边缘对比度不足")
    mode = cv2.THRESH_BINARY_INV if dark else cv2.THRESH_BINARY
    _, bw = cv2.threshold(crop, 0, 255, mode | cv2.THRESH_OTSU)
    contours = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[-2]
    gx = cv2.Sobel(crop, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(crop, cv2.CV_32F, 0, 1)
    mag = cv2.magnitude(gx, gy)
    shapes = []
    for a in contours:
        if cv2.contourArea(a) < 50:
            continue
        i, j = a[:, 0].T
        check(
            min(i.min(), j.min(), w - i.max(), t - j.max()) > 2,
            "目标触边，请扩大测量框或检查前景颜色",
        )
        normal = np.column_stack([gx[j, i], gy[j, i]]) / np.maximum(
            mag[j, i, None], 1e-6
        )
        p = a[:, 0].astype("float32")
        l, m, r = [
            cv2.remap(mag, (p + k * normal)[:, None, :], None, cv2.INTER_LINEAR).ravel()
            for k in (-1, 0, 1)
        ]
        delta = np.clip(0.5 * (r - l) / np.maximum(2 * m - l - r, 1e-5), -1, 1)
        sub = p + normal * delta[:, None] + np.float32([x, y])
        shapes.append(cv2.perspectiveTransform(sub[:, None], h)[:, 0])
    return shapes


def circle(p):
    x, y = p.T
    a, b, c = np.linalg.lstsq(
        np.column_stack([2 * x, 2 * y, np.ones(len(p))]), x * x + y * y, rcond=None
    )[0]
    radius = np.sqrt(c + a * a + b * b)
    check(np.std(np.hypot(x - a, y - b)) < radius * 0.05, "圆拟合残差过大")
    return np.array([a, b]), radius


def judge(item, value, ref, lo, hi):
    check(0 < ref < 1e6 and 0 <= lo < hi < 1e6 and 0 < value < 1e6, "尺寸或公差无效")
    return dict(
        item=item,
        measured_mm=float(value),
        reference_mm=ref,
        tolerance_min_mm=lo,
        tolerance_max_mm=hi,
        absolute_error_mm=float(abs(value - ref)),
        relative_error_pct=float(abs(value - ref) * 100 / ref),
        over_limit_mm=float(max(lo - value, 0, value - hi)),
        status="OK" if lo <= value <= hi else "NG",
    )


def measure(im, c, item, roi, dark, ref, lo, hi):
    corrected, h = plane(im, c)
    shapes = edges(cv2.cvtColor(corrected, cv2.COLOR_BGR2GRAY), roi, h, dark)
    check(
        len(shapes) == (2 if item == "spacing" else 1),
        "请框选一个完整目标，中心距需两个圆",
    )
    if item == "length":
        v = max(cv2.minAreaRect(shapes[0])[1])
    elif item == "spacing":
        v = np.linalg.norm(circle(shapes[0])[0] - circle(shapes[1])[0])
    else:
        v = 2 * circle(shapes[0])[1]
    for shape in shapes:
        pts = cv2.perspectiveTransform(shape[:, None], np.linalg.inv(h))
        cv2.polylines(
            corrected, [np.rint(pts).astype("int32")], True, (20, 215, 255), 2
        )
    result = judge(item, v, ref, lo, hi)
    x, y, width, height = map(float, roi)
    center = np.array([x + width / 2, y + height / 2])
    points = center + np.array([[0, 0], [1, 0], [0, 1]])
    world = cv2.perspectiveTransform(points[:, None], h)[:, 0]
    scale = np.linalg.norm(world[1:] - world[0], axis=1).max()
    proxy = float(scale * c["rms_px"])
    check(np.isfinite(proxy) and scale > 0, "局部标定无效")
    result.update(
        calibration_proxy_mm=proxy,
        manual_review=bool(proxy >= min((hi - lo) / 2, abs(v - lo), abs(v - hi))),
    )
    return result, corrected
