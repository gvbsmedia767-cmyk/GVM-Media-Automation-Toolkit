import sys
import tempfile
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from unittest.mock import patch

from desktop import window

root = tk.Tk()
root.withdraw()
vals, button, status = window(root)
button.invoke()
assert "Выберите" in status.get()
folder = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as d, patch.object(webbrowser, "open") as opened:
    target = Path(d) / "result"
    for v, x in zip(
        vals,
        [
            folder / "pulse.wav",
            "|".join(str(i) for i in sorted(folder.glob("clip*.mp4"))),
            folder / "qc.srt",
            target,
        ],
    ):
        v.set(str(x))
    button.invoke()
    deadline = time.monotonic() + 120
    while button.instate(["disabled"]) and time.monotonic() < deadline:
        root.update()
        time.sleep(0.05)
    assert opened.called and (target / "review.mp4").exists(), status.get()
    print("PASS desktop E2E")
root.destroy()
