"""Evaluate the independent group-split checkpoint; never select from test scores."""

from scripts.evaluate import samples, Path, pcb, cv2, dump, summarize
import shutil

folder = Path("outputs/strict")
folder.mkdir(exist_ok=True)
rows = [dict(r) for r in samples if r["dataset_id"] == "D01"]
for i in range(0, len(rows), 8):
    batch = rows[i : i + 8]
    for a, b in zip(
        batch, pcb.predict([cv2.imread(r["input_path"]) for r in batch], True, True)
    ):
        a.update(boxes=b, threshold=0.25)
dump(folder / "pred.json", rows)
s = summarize("D01", rows)
dump(Path("docs/strict.json"), s)
shutil.copyfile("outputs/pcb_strict/results.csv", "docs/epochs.csv")
print(s["metrics"])
