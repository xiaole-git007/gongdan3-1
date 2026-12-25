import json, logging, uuid, time, threading
from pathlib import Path
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .schema import Response
from typing import List, Literal
from .measurement.calibration import calibrate, plane, check, cv2, np
from .measurement.geometry import measure
from .detection import model as pcb
from .anomaly import model as patch
from .classification import model as cast
from .prepare import dump

app = FastAPI(title="视衡 · 工单03-1", version="0.5")
lock = threading.Lock()
out = Path("outputs/results")
out.mkdir(exist_ok=True, parents=True)
logging.basicConfig(
    filename="outputs/service.log", level=logging.INFO, format="%(asctime)s %(message)s"
)
samples = {
    x["case_id"]: x
    for x in map(
        json.loads, Path("tests/golden/manifest.jsonl").read_text("utf8").splitlines()
    )
}
app.mount("/results", StaticFiles(directory=out), name="results")
app.mount("/web", StaticFiles(directory="web"), name="web")


@app.exception_handler(ValueError)
@app.exception_handler(cv2.error)
def invalid(req, exc):
    logging.warning("E_IMAGE %s %s", req.url.path, exc)
    return JSONResponse(
        {
            "code": "E_IMAGE",
            "detail": str(exc)
            if isinstance(exc, ValueError)
            else "图像处理失败，请检查输入和标定条件",
        },
        422,
    )


@app.get("/")
def index():
    return FileResponse("web/index.html")


@app.get("/api/report")
def report():
    return FileResponse("docs/report.json")


@app.get("/api/samples")
def catalog():
    return list(samples)


from scripts.public_measure import read as read_photo

public_rows = json.loads(Path("docs/public_results.json").read_text("utf8"))
public = {row["filename"]: row for row in public_rows}
public_root = Path("datasets/measurement/test_images")


def public_image(sid):
    check(sid in public and (public_root / sid).is_file(), "请先下载公开实拍数据")
    return read_photo(public_root / sid)


def public_camera():
    return json.loads(Path("docs/public_camera.json").read_text("utf8"))


@app.get("/api/standards")
def standards():
    return dict(
        rows=public_rows if public_root.exists() else [], camera=public_camera()
    )


@app.get("/api/image/{sid}")
def original(sid: str):
    if sid in public:
        from fastapi.responses import Response as Binary

        return Binary(
            cv2.imencode(".png", public_image(sid))[1].tobytes(), media_type="image/png"
        )
    if sid not in samples:
        raise HTTPException(404, "样本不存在")
    return FileResponse(samples[sid]["input_path"])


def decode(file):
    b = file.file.read(16 * 1024**2 + 1)
    check(0 < len(b) <= 16 * 1024**2, "图片为空或超过16 MB")
    a = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    check(
        a is not None and min(a.shape[:2]) >= 32 and a.size <= 48000000,
        "图片损坏、格式异常或尺寸不支持",
    )
    return a


def write_image(name, a):
    check(cv2.imwrite(str(out / name), a), "图像写入失败")
    return "/results/" + name


def calibration(cid):
    check(len(cid) == 32 and cid.isalnum(), "请先完成相机标定")
    p = Path("outputs") / (cid + ".json")
    check(p.exists(), "找不到标定记录")
    return json.loads(p.read_text("utf8"))


@app.post("/api/calibrate")
def setup(
    files: List[UploadFile] = File(...),
    cols: int = Form(...),
    rows: int = Form(...),
    step: float = Form(...),
    source: str = Form(...),
):
    check(6 <= len(files) <= 30, "需要 6–30 张标定图")
    c = calibrate([decode(f) for f in files], cols, rows, step, source)
    cid = uuid.uuid4().hex
    dump(Path("outputs") / (cid + ".json"), c)
    return dict(calibration_id=cid, **c)


@app.post("/api/preview")
def preview(
    file: UploadFile = File(None), cid: str = Form(""), sample_id: str = Form("")
):
    if file:
        corrected, _ = plane(decode(file), calibration(cid))
    else:
        corrected, _ = plane(public_image(sample_id), public_camera())
    return dict(url=write_image(uuid.uuid4().hex + ".png", corrected))


@app.post("/api/inspect", response_model=Response)
def inspect(
    dataset_id: Literal["D01", "D02", "D03", "MEASURE"] = Form(...),
    sample_id: str = Form(""),
    file: UploadFile = File(None),
    optimized: bool = Form(True),
    strict: bool = Form(False),
    cid: str = Form(""),
    item: Literal["length", "diameter", "hole", "spacing"] = Form("length"),
    roi: str = Form(""),
    dark: bool = Form(True),
    reference: float = Form(0),
    low: float = Form(0),
    high: float = Form(0),
    source: str = Form(""),
):
    start = time.perf_counter()
    d = dataset_id
    uid = uuid.uuid4().hex
    if file:
        a = decode(file)
        sample_id = sample_id or file.filename or uid
    elif d == "MEASURE" and sample_id in public:
        a = public_image(sample_id)
        cid = "public_9e3adc7"
        reference = float(public[sample_id]["actual_width_mm"])
        source = "公开实拍参考值，未提供计量证书"
        check(item == "length", "公开样例仅提供长边演示")
    else:
        check(
            sample_id in samples and samples[sample_id]["dataset_id"] == d,
            "请选择对应样本或上传图片",
        )
        a = cv2.imread(samples[sample_id]["input_path"])
        check(a is not None, "本地样本缺失")
    v = a.copy()
    opt = optimized
    r = {}
    version = "vision_v0.5" if opt else "wo02"
    with lock:
        if d == "D01":
            if strict:
                check(Path("models/pcb_strict.pt").is_file(), "分组训练尚未完成")
                version = "pcb_grouped_v1"
                opt = True
            defects = []
            for x, y, X, Y, k, q in pcb.predict([a], opt, strict)[0]:
                if q < 0.25:
                    continue
                name = pcb.names[k - 1]
                defects.append(dict(class_name=name, bbox=[x, y, X, Y], confidence=q))
                color = [
                    (75, 96, 255),
                    (46, 190, 255),
                    (255, 189, 45),
                    (193, 94, 255),
                    (80, 235, 140),
                    (240, 115, 84),
                ][k - 1]
                cv2.rectangle(v, (int(x), int(y)), (int(X), int(Y)), color, 2)
                cv2.putText(
                    v,
                    f"{len(defects):02}",
                    (int(x), max(16, int(y) - 4)),
                    0,
                    0.55,
                    color,
                    2,
                    cv2.LINE_AA,
                )
            r.update(defects=defects, status="NG" if defects else "OK", threshold=0.25)
        elif d in ("D02", "D03"):
            if d == "D02":
                bank, t, pix = patch.load(opt)
                if opt:
                    version = "patch-screen-v2"
                    t = json.loads(Path("configs/anomaly/screen.json").read_text("utf8"))["threshold"]
                raw = patch.heatmaps([a], bank, opt)[0]
                q = float(raw.max())
                heat = np.clip(raw / (pix * 1.25), 0, 1)
                np.save(out / (uid + ".npy"), raw)
                r.update(anomaly_score=q, explanation="高敏初筛，阳性需复核。历史回归漏检 18/118，误报 10/41" if opt else "PatchCore 异常响应，非人工标注")
            else:
                scores, maps = cast.predict([a], opt)
                q = float(scores[0])
                t = cast.threshold(opt)
                heat = maps[0] / max(float(maps[0].max()), 1e-8)
                r.update(
                    confidence=q if q >= t else 1 - q,
                    explanation="Grad-CAM 仅解释模型关注区域，非缺陷分割",
                )
            color = cv2.applyColorMap(
                np.uint8(cv2.resize(heat, a.shape[1::-1]) * 255), cv2.COLORMAP_TURBO
            )
            v = cv2.addWeighted(a, 0.55, color, 0.45, 0)
            r.update(
                status="NG" if q >= t else "OK",
                threshold=t,
                heatmap=write_image(uid + "-heat.png", color),
            )
        else:
            version = "geometry_v1"
            check(source.strip(), "请填写真值依据")
            box = roi.split(",")
            check(len(box) == 4, "请填写去畸变图上的 x,y,宽,高")
            m, v = measure(
                a,
                public_camera()
                if not file and sample_id in public
                else calibration(cid),
                item,
                box,
                dark,
                reference,
                low,
                high,
            )
            r.update(
                status=m["status"],
                measurements=[m],
                calibration_id=cid,
                reference_source=source,
            )
    r["visualization"] = write_image(uid + ".png", v)
    resp = Response(
        sample_id=sample_id,
        dataset_id=d,
        model_version=version,
        inspection_result=r,
        elapsed_ms=round((time.perf_counter() - start) * 1000, 1),
    )
    dump(out / (uid + ".json"), resp.model_dump())
    return resp


@app.get("/api/training")
def training():
    import csv

    path = Path("outputs/pcb_strict/results.csv")
    if not path.exists():
        path = Path("docs/epochs.csv")
    epochs = []
    if path.exists():
        with path.open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                try:
                    epochs.append({k.strip(): float(v) for k, v in row.items()})
                except (TypeError, ValueError):
                    continue
    p = Path("docs/strict.json")
    return dict(
        epochs=epochs,
        ready=Path("models/pcb_strict.pt").is_file(),
        report=json.loads(p.read_text("utf8")) if p.exists() else None,
    )
