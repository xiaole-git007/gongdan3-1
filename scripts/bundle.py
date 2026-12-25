"""Package local source and a runnable model snapshot, excluding user uploads."""

from pathlib import Path
import zipfile, subprocess, sys, json, html

dest = Path(sys.argv[1]).resolve()
dest.mkdir(exist_ok=True, parents=True)
files = [
    Path(s)
    for s in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    if s
]


def pack(name, paths):
    with zipfile.ZipFile(
        dest / name, "w", compression=zipfile.ZIP_STORED, allowZip64=True
    ) as z:
        for p in sorted(set(paths)):
            z.write(
                p,
                "vision-inspection/" + p.as_posix(),
                compress_type=zipfile.ZIP_DEFLATED
                if p.suffix
                in [
                    ".js",
                    ".html",
                    ".css",
                    ".py",
                    ".json",
                    ".jsonl",
                    ".md",
                    ".csv",
                    ".txt",
                ]
                else zipfile.ZIP_STORED,
            )
    with zipfile.ZipFile(dest / name) as z:
        assert z.testzip() is None
        print(name, len(z.namelist()))


pack(
    "frontend.zip",
    [
        p
        for p in files
        if p.parts[0] == "web" or p.name in ["前端接入.md", "schema.json"]
    ],
)
pack("source.zip", files)
code = [
    p
    for p in files
    if p.suffix in {".js", ".html", ".css", ".py", ".md", ".txt"} and p.stat().st_size
]
code.sort(key=lambda p: (p.parts[0] != "web", p.name != "index.html", p.as_posix()))
viewer = """<!doctype html><html lang=zh-CN><meta charset=utf-8><title>视衡 · 源码浏览</title>
<style>body{margin:0;background:#0f1a2f;color:#cee1f9;font:14px/1.65 system-ui;display:flex}nav{width:300px;flex-shrink:0;padding:18px;background:#152540;height:100vh;box-sizing:border-box;overflow:auto}button{border:none;color:#c0d6ef;background:none;text-align:left;padding:8px;cursor:pointer;display:block;width:100%;font:14px Consolas}button:hover,button.on{background:#3169da;color:white}main{flex:1;overflow:auto;height:100vh}pre{tab-size:4;padding:8px 26px;font:15px/1.6 Consolas,monospace}header{position:sticky;top:0;padding:18px 26px;background:#11203b;color:#70dcff}</style>
<nav><h2>视衡 · 源码浏览</h2></nav><main><header></header><pre></pre></main>
<script>const files=SOURCE;for(let [p,s] of Object.entries(files)){let b=document.createElement('button');b.textContent=p;b.onclick=()=>{document.querySelector('.on')?.classList.remove('on');b.className='on';document.querySelector('header').textContent=p;document.querySelector('pre').textContent=s;document.querySelector('main').scrollTop=0};document.querySelector('nav').append(b)}document.querySelector('button').click()</script></html>"""
content = json.dumps(
    {p.as_posix(): p.read_text("utf8") for p in code}, ensure_ascii=False
).replace("<", "\\u003c")
(dest / "code.html").write_text(viewer.replace("SOURCE", content), "utf8")
assets = (
    list(Path("models").glob("*.*"))
    + list(Path("datasets/measurement").rglob("*.jpg"))
    + [Path("datasets/measurement/ground_truth.csv")]
)
for line in Path("tests/golden/manifest.jsonl").read_text("utf8").splitlines():
    row = json.loads(line)
    assets.append(Path(row["input_path"]))
    for k in ["mask", "template"]:
        if k in row["ground_truth"]:
            assets.append(Path(row["ground_truth"][k]))
for folder in ["D010", "D011", "D020", "D021", "D030", "D031", "strict"]:
    assets.extend(p for p in (Path("outputs") / folder).iterdir() if p.is_file())
pack("vision-inspection.zip", files + assets)

if Path("datasets/raw/pcb.zip").exists():
    pack(
        "training-data.zip",
        [Path("datasets/split_v1.csv")]
        + [Path("datasets/raw") / name for name in ("pcb.zip", "screw.tar.xz", "cast")],
    )
