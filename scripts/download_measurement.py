from pathlib import Path
import urllib.request, zipfile, io, hashlib

rev = "9e3adc731cb7e58a859fe1f96d7f3af10eb9b2c6"
url = "https://codeload.github.com/saksunger/object_dimension_measurement/zip/" + rev
data = urllib.request.urlopen(url, timeout=90).read()
if (
    hashlib.sha256(data).hexdigest()
    != "16e35fe3f4090ed511767ac7e2c3ca9f14ff81acda0ff030d9124d61c3230e78"
):
    raise ValueError("公开压缩包已变化，请核实版本")
archive = zipfile.ZipFile(io.BytesIO(data))
root = Path("datasets/measurement")
for name in archive.namelist():
    parts = name.split("/")
    if len(parts) < 3 or parts[1] != "data" or not name.endswith((".jpg", ".csv")):
        continue
    p = root.joinpath(*parts[2:])
    assert root.resolve() in p.resolve().parents
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_bytes(archive.read(name))
print(len(list(root.rglob("*.jpg"))), hashlib.sha256(data).hexdigest())
