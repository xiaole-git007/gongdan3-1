from fastapi.testclient import TestClient
from src.api import app, samples
from src.schema import Response
from src.measurement.geometry import judge
from src.metrics import match
import jsonschema, cv2, numpy as np
from pathlib import Path
import json

client = TestClient(app)


def verify(r):
    assert r.status_code == 200, r.text
    jsonschema.validate(r.json(), Response.model_json_schema())
    return r.json()["inspection_result"]


def case(d, y):
    sid = next(
        k
        for k, v in samples.items()
        if v["dataset_id"] == d and v["expected_output"]["y"] == y
    )
    return verify(client.post("/api/inspect", data=dict(dataset_id=d, sample_id=sid)))


r = case("D01", 1)
assert r["defects"] and r["measurements"] == []
print("V01 API", len(r["defects"]))
report = json.load(open("docs/report.json", encoding="utf8"))
a, b = [v["metrics"] for v in report["D01"]]
assert b["small_N"] > 0 and b["small_recall"] >= a["small_recall"]
print("V02 small recall", b["small_recall"])
print("V03 templates", case("D01", 0)["status"], "FPR", b["template_FPR"])
print("V04 good screw", case("D02", 0)["status"])
r = case("D02", 1)
assert client.get(r["heatmap"]).status_code == 200
print(
    "V05 anomaly",
    r["anomaly_score"],
    r["status"],
    report["D02"][1]["metrics"]["pixel_AUROC"],
)
for i in [0, 1]:
    r = case("D03", i)
    assert r["status"] == ["OK", "NG"][i]
    print("V0" + str(i + 6), r["status"])


# Numerical camera fixture: 10 mm checker pitch and a coplanar 30 mm by 20 mm target.
def photo(rx, ry):
    k = np.array([[900.0, 0, 480], [0, 900.0, 360], [0, 0, 1]])
    im = np.full((1440, 1920), 210, np.uint8)
    for i in range(10):
        for j in range(7):
            x, y = i * 10 - 75, j * 10 - 35
            pts = np.float32(
                [[x, y, 0], [x + 10, y, 0], [x + 10, y + 10, 0], [x, y + 10, 0]]
            )
            pix = cv2.projectPoints(
                pts, np.array([rx, ry, 0.0]), np.array([0.0, 0, 190.0]), k, None
            )[0]
            cv2.fillConvexPoly(
                im, np.rint(2 * pix).astype("int32"), 255 if (i + j) % 2 else 0
            )
    cv2.rectangle(im, (1340, 620), (1624, 810), 10, -1)
    return cv2.imencode(
        ".png", cv2.resize(im, (960, 720), interpolation=cv2.INTER_AREA)
    )[1].tobytes()


files = [
    ("files", ("board.png", photo(a, b), "image/png"))
    for a, b in [
        (0.2, 0.1),
        (-0.2, 0.1),
        (0.1, -0.25),
        (0.3, -0.15),
        (-0.3, -0.2),
        (0.15, 0.3),
        (-0.1, 0.25),
        (0.0, 0.0),
    ]
]
resp = client.post(
    "/api/calibrate",
    data=dict(cols=9, rows=6, step=10, source="synthetic"),
    files=files,
)
assert resp.status_code == 200, resp.text
c = resp.json()
print("V08 synthetic RMS", c["rms_px"])
args = dict(
    dataset_id="MEASURE",
    cid=c["calibration_id"],
    item="length",
    reference=30,
    low=29.5,
    high=30.5,
    source="synthetic",
    roi="640,260,210,190",
)


def measure(data):
    return client.post(
        "/api/inspect", data=args, files={"file": ("target.png", data, "image/png")}
    )


m = verify(measure(photo(0.0, 0.0)))["measurements"][0]
assert m["status"] == "OK", m
print("V09 synthetic length", m["measured_mm"])
args.update(low=27, high=29)
m = verify(measure(photo(0.0, 0.0)))["measurements"][0]
assert m["status"] == "NG"
print("V10 synthetic over", m["over_limit_mm"])
assert (
    measure(
        cv2.imencode(".png", np.zeros((720, 960), np.uint8))[1].tobytes()
    ).status_code
    == 422
)
print("V11 synthetic dark blocked")
assert (
    measure(b"bad").status_code == 422 and client.get("/api/samples").status_code == 200
)
print("V12 corrupt blocked; service alive")
