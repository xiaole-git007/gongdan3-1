"""Check byte duplicates, paired templates, source groups and held-out IDs."""

from src.prepare import Path, Counter, cases, hashlib, json

gold = [
    json.loads(a)
    for a in Path("tests/golden/manifest.jsonl").read_text("utf8").splitlines()
]
for d in ["D01", "D02", "D03"]:
    seen = {}
    templates = {}
    counts = Counter()
    labels = Counter()
    test = set()
    protected = {r["source"].split("/")[0] for r in gold if r["dataset_id"] == d}
    for r in cases(d):
        s = r["split"]
        counts[s] += 1
        key = hashlib.sha256(Path(r["input_path"]).read_bytes()).hexdigest()
        assert seen.setdefault(key, s) == s, (key, s)
        if s == "test":
            test.add(r["case_id"])
        if d == "D01":
            group = r["source"].split("/")[0]
            template = hashlib.sha256(
                Path(r["ground_truth"]["template"]).read_bytes()
            ).hexdigest()
            assert templates.setdefault(template, group) == group
            assert group not in protected or s == "test"
            if s == "train":
                labels.update(x[4] for x in r["ground_truth"]["boxes"])
        elif s == "train":
            labels.update([r["ground_truth"]["y"]])
    assert all(
        r["case_id"].removesuffix("_ref") in test for r in gold if r["dataset_id"] == d
    )
    print(d, counts, labels)
