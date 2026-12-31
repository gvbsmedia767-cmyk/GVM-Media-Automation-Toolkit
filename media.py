"""Bounded visual sampling, timeline checks and local review export."""

import html
import json
import subprocess

import numpy as np


def choose(path, total, length, fps):
    seconds = min(total, 90)
    if seconds <= length / fps:
        return 0, {}
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path.resolve()),
            "-t",
            str(seconds),
            "-vf",
            "fps=4,scale=80:45,format=gray",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        timeout=120,
    )
    a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 45, 80).astype(float)
    size = max(1, round(length * 4 / fps))
    if len(a) < size:
        return 0, {}
    motion = np.r_[0, np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))]
    clarity = a.std(axis=(1, 2))
    light = a.mean(axis=(1, 2))
    score = (
        clarity * 0.5
        + np.minimum(motion, 15)
        - 80 * (motion > 45)
        - 60 * ((light < 15) | (light > 240))
    )
    candidates = np.convolve(score, np.ones(size) / size, "valid")
    i = int(np.argmax(candidates))
    return max(0, min(int(total * fps) - length, round(i * fps / 4))), dict(
        sample_count=len(a),
        scene_changes=int((motion > 45).sum()),
        score=round(float(candidates[i]), 2),
    )


def validate(rows, frames):
    pos = 0
    for row in rows:
        end = row["end_exclusive"]
        if (
            row["start"] != pos
            or end <= pos
            or row["in_frame"] < 0
            or row["in_frame"] + end - pos > row["available"]
        ):
            raise ValueError("Invalid source or record range")
        pos = end
    if pos != frames:
        raise ValueError("Wrong timeline length")


def render(paths, audio, data, out):
    fps = data["fps"]
    args = ["ffmpeg", "-nostdin", "-v", "error", "-n"]
    filters = []
    for i, (path, row) in enumerate(zip(paths, data["shots"])):
        args += ["-i", str(path.resolve())]
        a = row["in_frame"]
        b = a + row["end_exclusive"] - row["start"]
        filters.append(
            f"[{i}:v:0]setpts=PTS-STARTPTS,fps={fps},trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v{i}]"
        )
    n = len(paths)
    filters.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[out]")
    target = out / "review.mp4"
    subprocess.run(
        args
        + [
            "-i",
            str(audio.resolve()),
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-map",
            f"{n}:a:0",
            "-t",
            str(data["frames"] / fps),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            str(target),
        ],
        check=True,
        timeout=1800,
    )
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_entries",
                "stream=codec_type,nb_read_frames",
                "-of",
                "json",
                str(target),
            ],
            timeout=300,
        )
    )
    if (
        not any(s["codec_type"] == "audio" for s in meta["streams"])
        or int(meta["streams"][0]["nb_read_frames"]) != data["frames"]
    ):
        raise ValueError("Review QC failed")


def page(data, out):
    tags = "".join(
        f"""<button style="flex:{r["end_exclusive"] - r["start"]}" onclick="seek({r["start"]})">{i + 1:02}</button>"""
        for i, r in enumerate(data["shots"])
    )
    rows = "".join(
        f"""<tr><td>{i + 1:02}</td><td>{html.escape(r["file"])}</td><td>{r["in_frame"]}</td><td>{r["start"]} – {r["end_exclusive"]}</td></tr>"""
        for i, r in enumerate(data["shots"])
    )
    player = (
        '<video id="v" controls preload="metadata" src="review.mp4"></video>'
        if (out / "review.mp4").exists()
        else ""
    )
    (out / "index.html").write_text(
        f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>GVM · Review</title>
<style>body{{background:#10161b;color:#f3f7fa;margin:4vw auto;padding:0 4%;max-width:920px;font:16px system-ui}}small,a{{color:#bcf380}}h1{{letter-spacing:-.04em}}video,table{{width:100%}}nav{{display:flex;gap:3px;overflow:auto;margin:15px 0}}button{{padding:15px 0;border:0;background:#bdf388;cursor:pointer}}button:nth-child(even){{background:#80d3e8}}button:hover{{background:white}}td,th{{padding:12px 4px;border-bottom:1px solid #32414a;text-align:left;overflow-wrap:anywhere}}</style>
<small>GOOD VIBES MEDIA　 /　 TOOLKIT 1.0</small><h1>Черновой монтаж</h1><p>{data["frames"]} кадров　·　{data["fps"]} fps　·　{data["bpm"] or "—"} BPM</p>{player}<nav>{tags}</nav>
<table><tr><th>№</th><th>Файл</th><th>Вход</th><th>Монтаж [от, до)</th></tr>{rows}</table><p id="pos"></p><a href="plan.json">План</a>　<a href="cut.otio">OTIO</a>
<script>function seek(f){{let v=document.querySelector('video');if(v)v.currentTime=f/{data["fps"]};document.querySelector('#pos').textContent='Кадр '+f}}</script></html>""",
        encoding="utf8",
    )
