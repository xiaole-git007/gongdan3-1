"""Run external photo checks separately from the mathematical camera fixture."""

from src.measurement.geometry import measure, cv2, np
from src.measurement.calibration import calibrate, grid, corners
from src.prepare import Path, csv, dump

root = Path("datasets/measurement")
source = "saksunger/object_dimension_measurement@9e3adc7, nominal 25 mm"


def build():
    ids = [11, 12, 14, 13, 2, 15]
    imgs = [
        cv2.imread(str(root / "calibration_images" / f"calib_{i:02}.jpg")) for i in ids
    ]
    c = calibrate(imgs, 9, 6, 25, source)
    c["views"] = ids
    return c


rois = [
    [148, 107, 55, 75],
    [103, 29, 60, 73],
    [6, 145, 100, 65],
    [54, 18, 133, 74],
    [6, 132, 111, 87],
    [56, 17, 142, 98],
    [6, 119, 116, 94],
    [55, 18, 145, 109],
]


def read(p):
    a = cv2.imread(str(p))
    return a if a.shape[0] > a.shape[1] else cv2.rotate(a, cv2.ROTATE_90_CLOCKWISE)


if __name__ == "__main__":
    c = build()
    print(c)
    dump(Path("docs/public_camera.json"), c)
    results = []
    for row, roi in zip(csv.DictReader((root / "ground_truth.csv").open()), rois):
        a = read(root / "test_images" / row["filename"])
        ref = float(row["actual_width_mm"])
        box = [5 * x for x in roi]
        row.update(roi=box)
        try:
            m, view = measure(a, c, "length", box, True, ref, ref - 0.1, ref + 0.1)
            row.update(m)
            cv2.imwrite("outputs/" + row["filename"], view)
        except ValueError as e:
            row.update(error=str(e))
        print(row["filename"], row.get("measured_mm"), row.get("error"))
        results.append(row)
    dump(Path("docs/public_results.json"), results)
