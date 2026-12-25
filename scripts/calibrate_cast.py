from src.classification.model import predict, cases, cv2, np
from sklearn.metrics import precision_recall_curve
from src.prepare import dump, Path

data = [a for a in cases("D03") if a["split"] == "val"]
y = [r["ground_truth"]["y"] for r in data]
s = np.concatenate(
    [
        predict([cv2.imread(r["input_path"]) for r in data[i : i + 16]], True)[0]
        for i in range(0, len(data), 16)
    ]
)
p, r, t = precision_recall_curve(y, s)
f = 5 * p * r / np.maximum(4 * p + r, 1e-12)
idx = f[:-1].argmax()
dump(
    Path("configs/casting/threshold.json"),
    dict(split="val", n=len(y), threshold=float(t[idx]), F2=float(f[idx])),
)
