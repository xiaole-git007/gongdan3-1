import csv, sys, statistics, math
from collections import defaultdict

parts = defaultdict(list)
for row in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")):
    key = row["part_id"], float(row["reference_mm"]), row["certificate"]
    v = float(row["measured_mm"])
    assert key[0] and key[2] and 0 < key[1] < 1e6 and 0 < v < 1e6
    parts[key].append(v)
if not parts:
    raise SystemExit("没有标准件数据，不能验收")
for (part, ref, cert), values in parts.items():
    if len(values) < 2:
        raise SystemExit("需重复测量 " + part)
    mae = statistics.mean(abs(v - ref) for v in values)
    sd = statistics.stdev(values)
    print(
        part,
        cert,
        len(values),
        "MAE mm",
        mae,
        "SD mm",
        sd,
        "教学目标",
        mae <= 0.10 and sd <= 0.05,
    )
