from scripts.evaluate import samples, Path, json, summarize
from collections import Counter

assert len(set(r["case_id"] for r in samples)) == 459
for d in ["D01", "D02", "D03"]:
    a, b = json.loads(Path("docs/report.json").read_text("utf8"))[d]
    for opt, item in enumerate([a, b]):
        rows = json.loads(Path(f"outputs/{d}{opt}/pred.json").read_text("utf8"))
        assert [r["case_id"] for r in rows] == [
            r["case_id"] for r in samples if r["dataset_id"] == d
        ]
        assert summarize(d, rows) == item
    for key in {
        "D01": ["mAP50", "recall", "small_recall"],
        "D02": ["AUROC", "pixel_AUROC", "AUPRO"],
        "D03": ["recall", "F1"],
    }[d]:
        assert b["metrics"][key] >= a["metrics"][key], key
    if d == "D01":
        assert all(b["metrics"][f"AP{i}"] > 0 for i in range(1, 7))
    print(d, "OK")
