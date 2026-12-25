"""Run V08–V11 on the public photographs through the same HTTP endpoints."""

import json, statistics
from pathlib import Path
import httpx

root = Path("datasets/measurement")
with httpx.Client(base_url="http://127.0.0.1:8311", timeout=60) as client:
    data = client.get("/api/standards").json()
    c = data["camera"]
    files = [
        (
            "files",
            (
                "board.jpg",
                (root / "calibration_images" / f"calib_{i:02}.jpg").read_bytes(),
                "image/jpeg",
            ),
        )
        for i in c["views"]
    ]
    r = client.post(
        "/api/calibrate",
        files=files,
        data=dict(cols=9, rows=6, step=25, source=c["source"]),
    )
    assert r.status_code == 200, r.text
    print("V08 RMS", r.json()["rms_px"])
    values = []
    for row in data["rows"]:
        ref = float(row["actual_width_mm"])
        resp = client.post(
            "/api/inspect",
            data=dict(
                dataset_id="MEASURE",
                sample_id=row["filename"],
                roi=",".join(map(str, row["roi"])),
                low=ref - 0.10,
                high=ref + 0.10,
            ),
        )
        if "error" in row:
            assert resp.status_code == 422, resp.text
            print("V11", row["filename"], resp.json()["detail"])
        else:
            assert resp.status_code == 200, resp.text
            m = resp.json()["inspection_result"]["measurements"][0]
            assert abs(m["measured_mm"] - row["measured_mm"]) < 0.01
            values.append(m["absolute_error_mm"])
            print(
                "V09/V10",
                row["filename"],
                m["status"],
                m["measured_mm"],
                m["over_limit_mm"],
            )
    print("valid", len(values), "MAE", statistics.mean(values))
    file = root / "test_images/object_02_a.jpg"
    resp = client.post(
        "/api/inspect",
        files={"file": ("landscape.jpg", file.read_bytes(), "image/jpeg")},
        data=dict(
            dataset_id="MEASURE",
            cid=r.json()["calibration_id"],
            reference=161,
            low=160.9,
            high=161.1,
            roi="30,725,500,325",
            source="public",
        ),
    )
    assert resp.status_code == 422
    print("V11", resp.json()["detail"])
