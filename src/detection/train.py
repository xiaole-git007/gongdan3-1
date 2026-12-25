from pathlib import Path
from ultralytics import YOLO
import shutil, yaml, torch, sys, json

if __name__ == "__main__":
    enhanced = "--enhanced" in sys.argv
    options = (
        json.loads(Path("configs/pcb/enhanced.json").read_text())
        if enhanced
        else dict(imgsz=640, epochs=18, batch=12)
    )
    if enhanced:
        import scripts.groups
    cfg = dict(
        path=Path("datasets/D01").resolve().as_posix(),
        train=Path("outputs/train.txt").resolve().as_posix()
        if enhanced
        else "images/train",
        val=Path("outputs/val.txt").resolve().as_posix() if enhanced else "images/val",
        names=["open", "short", "mousebite", "spur", "copper", "pin-hole"],
    )
    Path("outputs/pcb.yaml").write_text(yaml.safe_dump(cfg))
    model = YOLO("models/yolo11n.pt")
    model.train(
        data=str(Path("outputs/pcb.yaml").resolve()),
        **options,
        workers=0,
        device=0 if torch.cuda.is_available() else "cpu",
        seed=42,
        plots=False,
        project=str(Path("outputs").resolve()),
        name="pcb_strict" if enhanced else "pcb",
        exist_ok=True,
        amp=False,
        cache="ram" if enhanced else False,
        optimizer="AdamW",
        lr0=0.001,
        close_mosaic=4,
        verbose=False,
    )
    shutil.copy(
        model.trainer.best, "models/pcb_strict.pt" if enhanced else "models/pcb.pt"
    )
