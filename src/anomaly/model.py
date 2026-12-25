from src.backbone import network, layers, tensor, F, np, torch, cv2, lru_cache, device
from src.prepare import cases, json, Path

config = json.loads(Path("configs/anomaly/patch.json").read_text())
assert config["input"] == 320


def patches(images, opt):
    a, b = layers(
        network("D02" if opt else "base"), tensor(images, 320 if opt else 224)
    )
    pool = lambda x: F.avg_pool2d(x, 3, 1, 1)
    x = torch.cat(
        [
            pool(a),
            F.interpolate(
                pool(b), scale_factor=2, mode="bilinear", align_corners=False
            ),
        ],
        1,
    )
    return F.normalize(x, dim=1).permute(0, 2, 3, 1).flatten(0, 2)


@torch.no_grad()
def heatmaps(images, bank, opt):
    side = 40 if opt else 28
    f = patches(images, opt)
    dist = torch.cat(
        [(2 - 2 * (a @ bank.T).amax(1)).clamp(min=0).sqrt() for a in f.split(512)]
    )
    return np.stack(
        [
            cv2.GaussianBlur(cv2.resize(x, (128, 128)), (9, 9), 2)
            for x in dist.view(-1, side, side).cpu().numpy()
        ]
    )


@lru_cache(None)
def load(opt):
    with np.load("models/patch.npz" if opt else "models/D02.npz") as z:
        return (
            torch.tensor(z["bank"], device=device),
            float(z["threshold"]),
            float(z["pixel"]),
        )


@torch.no_grad()
def train():
    torch.manual_seed(config["seed"])

    def batches(split):
        rows = [r for r in cases("D02") if r["split"] == split]
        assert all(r["ground_truth"]["y"] == 0 for r in rows)
        for i in range(0, len(rows), 8):
            yield [cv2.imread(r["input_path"]) for r in rows[i : i + 8]]

    # Stratify by normal image so every view contributes.
    chunks = []
    for images in batches("train"):
        for f in patches(images, True).split(1600):
            chunks.append(f[torch.randperm(len(f))[: config["bank_per_view"]]])
    bank = torch.cat(chunks)
    heat = np.concatenate([heatmaps(x, bank, True) for x in batches("val")])
    print(bank.shape, len(heat))
    np.savez(
        "models/patch.npz",
        bank=bank.cpu().numpy(),
        threshold=np.quantile(heat.max((1, 2)), config["image_quantile"]),
        pixel=np.quantile(heat, config["pixel_quantile"]),
    )


if __name__ == "__main__":
    train()
