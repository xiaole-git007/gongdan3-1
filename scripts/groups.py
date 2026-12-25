from src.prepare import Path, json, cases, Counter

train, val, test = [], [], []
gold = {
    json.loads(a)["source"].split("/")[0]
    for a in Path("tests/golden/manifest.jsonl").read_text().splitlines()
    if "D01_" in a
}
for r in cases("D01"):
    group = r["source"].split("/")[0]
    if group in gold:
        assert r["split"] == "test"
        test.append(r)
    elif r["split"] == "test":
        continue
    elif group in ["group77000", "group92000"]:
        val.append(r)
    else:
        train.append(r)
print("Golden groups", sorted(gold), "strict split", len(train), len(val), len(test))
for name, data in [("train", train), ("val", val), ("test", test)]:
    paths = [str(Path(x["input_path"]).resolve()) for x in data]
    if name == "train":
        counts = Counter(b[4] for x in data for b in x["ground_truth"]["boxes"])
        rare = min(counts, key=counts.get)
        paths.extend(
            str(Path(x["input_path"]).resolve())
            for x in data
            if any(b[4] == rare for b in x["ground_truth"]["boxes"])
        )
    Path("outputs/" + name + ".txt").write_text("\n".join(paths))
