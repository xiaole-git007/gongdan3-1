from src.detection import model as pcb
from src.classification import model as cast
from src.anomaly import model as patch
from src.prepare import dump, json, Path
from src.metrics import match, mask, metrics, np, cv2
import sys

samples = [
    json.loads(a) for a in Path("tests/golden/manifest.jsonl").read_text().splitlines()
]


def run(d, opt):
    folder = Path("outputs") / (d + str(int(opt)))
    folder.mkdir(exist_ok=True)
    rows = [dict(a) for a in samples if a["dataset_id"] == d]
    for i in range(0, len(rows), 8):
        chunk = rows[i : i + 8]
        images = [cv2.imread(a["input_path"]) for a in chunk]
        if d == "D01":
            for a, b in zip(chunk, pcb.predict(images, opt)):
                a.update(boxes=b, threshold=0.25)
        elif d == "D02":
            bank, t, pix = patch.load(opt)
            for a, h in zip(chunk, patch.heatmaps(images, bank, opt)):
                path = folder / (a["case_id"] + ".npy")
                np.save(path, h)
                gt = mask(a)
                iou = (gt & (h >= pix)).sum() / max(1, (gt | (h >= pix)).sum())
                a.update(
                    heat=str(path),
                    score=float(h.max()),
                    pred=int(h.max() >= t),
                    threshold=t,
                    mask_iou=float(iou),
                )
        else:
            for a, q in zip(chunk, cast.predict(images, opt)[0]):
                a.update(
                    score=float(q),
                    pred=int(q >= cast.threshold(opt)),
                    threshold=cast.threshold(opt),
                )
    dump(folder / "pred.json", rows)
    return rows


def summarize(d, rows):
    m = metrics(rows)
    bad = []
    small = hit = normal = fp = 0
    cm = [[0, 0], [0, 0]]
    for a in rows:
        g = a["ground_truth"]
        reason = ""
        if d == "D01":
            gt = g["boxes"]
            pred = [b for b in a["boxes"] if b[5] >= a["threshold"]]
            pairs, miss = match(gt, pred)
            for j, (x, y, X, Y, k) in enumerate(gt):
                if (X - x) * (Y - y) < 1024:
                    small += 1
                    hit += int(j not in miss)
            if not gt:
                normal += 1
                fp += bool(pred)
            errors = sum(j < 0 for b, v, j in pairs)
            if errors or miss:
                reason = f"误检 {errors} / 漏检 {len(miss)}"
        else:
            cm[g["y"]][a["pred"]] += 1
            if a["pred"] != g["y"]:
                reason = "漏检" if g["y"] else "误报"
            elif d == "D02" and g["y"] and a["mask_iou"] < 0.1:
                reason = "定位偏差"
        if reason:
            bad.append(
                dict(
                    id=a["case_id"],
                    reason=reason,
                    score=a.get("score"),
                    iou=a.get("mask_iou"),
                    type=g.get("type"),
                )
            )
    if d == "D01":
        m.update(
            small_N=small, small_recall=hit / max(1, small), template_FPR=fp / normal
        )
    else:
        m["matrix"] = cm
    return dict(metrics=m, bad=bad, n=len(rows))


if __name__ == "__main__":
    report = {}
    for d in ["D01", "D02", "D03"]:
        report[d] = []
        for opt in [False, True]:
            rows = (
                json.loads(Path(f"outputs/{d}{int(opt)}/pred.json").read_text("utf8"))
                if "--cached" in sys.argv
                else run(d, opt)
            )
            summary = summarize(d, rows)
            print(d, opt, summary["metrics"], flush=True)
            report[d].append(summary)
            dump(Path("docs/report.json"), report)
