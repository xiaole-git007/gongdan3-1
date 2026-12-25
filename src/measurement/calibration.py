import cv2, numpy as np


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def corners(im, cols, rows):
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    check(gray.std() > 12, "画面对比度不足，请调整光照")
    ok, p = cv2.findChessboardCornersSB(gray, (cols, rows))
    check(ok, "未识别完整棋盘，请检查角度、光照和内角点数")
    return p.reshape(-1, 2)


def grid(cols, rows, step):
    return np.float32(np.mgrid[:cols, :rows].T.reshape(-1, 2) * step)


def calibrate(images, cols, rows, step, source):
    check(
        3 <= cols <= 30 and 3 <= rows <= 30 and 0 < step < 1000 and source.strip(),
        "请填写棋盘参数及标准件来源",
    )
    check(6 <= len(images) <= 30, "需 6–30 张不同姿态的标定图")
    size = images[0].shape[1::-1]
    check(all(a.shape[1::-1] == size for a in images), "标定图分辨率不一致")
    views = [corners(a, cols, rows) for a in images]
    obj = np.column_stack([grid(cols, rows, step), np.zeros(cols * rows, np.float32)])
    check(
        len({tuple(np.round(p.ravel() / 3)) for p in views}) >= 6,
        "重复视角，请重新采集",
    )
    rms, k, d, rot, _ = cv2.calibrateCamera(
        [obj] * len(images), views, size, None, None
    )
    normals = np.array([cv2.Rodrigues(r)[0][:, 2] for r in rot])
    check(
        rms <= 0.5
        and np.ptp(normals[:, :2], axis=0).max() > 0.15
        and np.isfinite(d).all(),
        "重投影误差过大或姿态覆盖不足，请重新标定",
    )
    return dict(
        K=k.tolist(),
        dist=d.ravel().tolist(),
        rms_px=rms,
        size=list(size),
        cols=cols,
        rows=rows,
        step=step,
        source=source,
    )


def plane(im, c):
    check(list(im.shape[1::-1]) == c["size"], "分辨率变化，请重新标定")
    k = np.array(c["K"])
    corrected = cv2.undistort(im, k, np.array(c["dist"]))
    p = corners(corrected, c["cols"], c["rows"])
    xy = grid(c["cols"], c["rows"], c["step"])
    h, _ = cv2.findHomography(p, xy)
    check(h is not None, "无法建立测量平面")
    reproj = cv2.perspectiveTransform(xy[:, None], np.linalg.inv(h))[:, 0]
    check(
        np.linalg.norm(reproj - p, axis=1).max() < 1.2,
        "测量平面偏移或畸变异常，请重新标定",
    )
    return corrected, h
