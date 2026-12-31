import json
import subprocess
import sys
import tempfile
from pathlib import Path

from gvm import build, plan, probe


def synth(spec, path):
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-f",
            "lavfi",
            "-i",
            spec,
            "-t",
            "6",
            str(path),
        ],
        check=True,
    )


def test(root):
    root.mkdir(exist_ok=False)
    audio = root / "pulse.wav"
    synth(r"aevalsrc=if(lt(mod(t\,0.5)\,0.015)\,0.6*sin(2*PI*800*t)\,0):s=48000", audio)
    clips = []
    for i, pattern in enumerate(["testsrc2", "smptebars", "rgbtestsrc"]):
        path = root / f"clip{i}.mp4"
        synth(pattern + "=size=320x180:rate=25", path)
        clips.append(path)
    srt = root / "qc.srt"
    srt.write_bytes(b"1\n00:00:00,000 --> 00:00:01,000\nGVM\n")
    out = root / "result"
    info = build(audio, clips, out, srt=srt, smart=True, review=True)
    assert info["frames"] == 150 and len(info["shots"]) == 3
    report = json.loads((out / "rhythm.json").read_text())
    print("BPM", report["tempo_candidate_bpm"])
    assert 115 < report["tempo_candidate_bpm"] < 125
    assert plan([], 150, 25, 3, 1) == [0, 50, 100, 150]
    assert plan([2.2], 100, 25, 2, 1) == [0, 55, 100]
    try:
        build(audio, clips, out)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Overwrite allowed")
    bad = root / "overlap.srt"
    bad.write_bytes(srt.read_bytes() + b"\n2\n00:00:00,500 --> 00:00:02,000\nOverlap\n")
    status = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("qc.py")), str(bad)],
        capture_output=True,
    )
    assert status.returncode == 1 and not status.stderr
    assert (out / "index.html").is_file()
    assert float(probe(out / "review.mp4")["format"]["duration"]) == 6
    print("PASS synthetic E2E")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        test(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as folder:
            test(Path(folder) / "demo")
