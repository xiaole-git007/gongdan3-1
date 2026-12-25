import os, sys, webbrowser, threading, time, urllib.request
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
os.environ["YOLO_OFFLINE"] = "true"
Path("outputs/ultra").mkdir(exist_ok=True, parents=True)


def launch():
    for _ in range(90):
        try:
            with urllib.request.urlopen(
                "http://127.0.0.1:8311/api/samples", timeout=1
            ) as r:
                if b"D01_" in r.read():
                    webbrowser.open("http://127.0.0.1:8311/")
                    return
        except OSError:
            pass
        time.sleep(1)


if __name__ == "__main__":
    import uvicorn

    if "--silent" not in sys.argv:
        threading.Thread(target=launch, daemon=True).start()
    uvicorn.run("src.api:app", host="127.0.0.1", port=8311)
