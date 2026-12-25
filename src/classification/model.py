from src.backbone import network, layers, tensor, np, cv2, torch, device
from src.prepare import cases, Counter
from sklearn.linear_model import LogisticRegression
from scipy.special import expit


def features(images, opt):
    m = network("D03" if opt else "base")
    return m.layer4(layers(m, tensor(images, 224))[1])


def train():
    data = [r for r in cases("D03") if r["split"] == "train"]
    y = [r["ground_truth"]["y"] for r in data]
    print(Counter(y), flush=True)
    feats = []
    for i in range(0, len(y), 24):
        a = [cv2.imread(r["input_path"]) for r in data[i : i + 24]]
        f = features(a + [cv2.flip(x, 1) for x in a], True).mean((2, 3))
        feats.append(f.cpu().numpy().reshape(2, len(a), -1))
    X = np.concatenate(feats, axis=1)
    clf = LogisticRegression(C=0.5, class_weight="balanced", max_iter=1500).fit(
        np.vstack(X), y + y
    )
    np.savez("models/cast.npz", w=clf.coef_[0], bias=clf.intercept_[0], threshold=0.5)


@torch.no_grad()
def predict(images, opt):
    with np.load("models/cast.npz" if opt else "models/D03.npz") as f:
        w, b = f["w"], f["bias"]
    a = features(images, opt)
    scores = expit(a.mean((2, 3)).cpu().numpy() @ w + b)
    # For GAP + linear logit the channel gradient is w / (H*W).
    cam = (a * torch.tensor(w, device=device, dtype=a.dtype)[None, :, None, None]).mean(
        1
    )
    sign = torch.tensor(np.where(scores >= threshold(opt), 1.0, -1.0), device=device)
    return scores, (cam * sign[:, None, None]).relu().cpu().numpy()


if __name__ == "__main__":
    train()


def threshold(opt):
    from src.prepare import json, Path

    return (
        json.loads(Path("configs/casting/threshold.json").read_text())["threshold"]
        if opt
        else 0.5
    )
