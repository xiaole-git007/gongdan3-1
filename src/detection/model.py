from src.backbone import np, cv2, device, lru_cache
from src.metrics import iou
import os

os.environ["YOLO_OFFLINE"] = "true"
os.environ["YOLO_CONFIG_DIR"] = os.path.abspath("outputs/ultra")
names = ["open", "short", "mousebite", "spur", "copper", "pin-hole"]


@lru_cache(None)
def detector(strict=False):
    from ultralytics import YOLO

    return YOLO("models/pcb_strict.pt" if strict else "models/pcb.pt")


def fuse(views):
    clusters = []
    for q, v, b in sorted(
        [(b[5], v, b) for v, boxes in enumerate(views) for b in boxes], reverse=True
    ):
        for anchor, members in clusters:
            if anchor[4] == b[4] and iou(anchor, b) >= 0.5:
                members.setdefault(v, b)
                break
        else:
            clusters.append((b, {v: b}))
    result = []
    for anchor, members in clusters:
        a = np.array(list(members.values()))
        xy = np.average(a[:, :4], weights=a[:, 5], axis=0)
        result.append([*xy.tolist(), anchor[4], float(a[:, 5].sum() / len(views))])
    return sorted(result, key=lambda b: -b[5])


def predict(images, opt, strict=False):
    views = [[] for x in images]
    for size, flip in (
        [(640, False), (800, False), (640, True)] if opt else [(640, False)]
    ):
        batch = [cv2.flip(x, 1) for x in images] if flip else images
        for img, v, out in zip(
            images,
            views,
            detector(strict).predict(
                batch, imgsz=size, conf=0.001, iou=0.7, device=device, verbose=False
            ),
        ):
            boxes = []
            for x, y, X, Y, q, k in out.boxes.data.cpu().tolist():
                if flip:
                    x, X = img.shape[1] - X, img.shape[1] - x
                boxes.append([x, y, X, Y, int(k) + 1, q])
            v.append(boxes)
    return [fuse(v) if opt else v[0] for v in views]
