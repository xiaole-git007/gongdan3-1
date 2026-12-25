from src.vision import net, device, torch, F, np, cv2
from torchvision.models import wide_resnet50_2, resnet50
from functools import lru_cache


@lru_cache(None)
def network(kind):
    if kind == "base":
        return net()
    ctor, file = {
        "D02": (wide_resnet50_2, "wide_resnet50_2-95faca4d"),
        "D03": (resnet50, "resnet50-11ad3fa6"),
    }[kind]
    m = ctor()
    m.load_state_dict(
        torch.load("models/" + file + ".pth", map_location="cpu", weights_only=True)
    )
    return m.eval().to(device).requires_grad_(False)


def tensor(images, size):
    arr = np.stack(
        [
            cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)[:, :, ::-1]
            for a in images
        ]
    )
    x = (arr.astype("float32") / 255 - np.float32([0.485, 0.456, 0.406])) / np.float32(
        [0.229, 0.224, 0.225]
    )
    return torch.tensor(x, device=device).permute(0, 3, 1, 2)


def layers(m, x):
    a = m.layer2(m.layer1(m.maxpool(m.relu(m.bn1(m.conv1(x))))))
    return a, m.layer3(a)
