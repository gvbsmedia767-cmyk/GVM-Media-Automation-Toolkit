"""GVM Media Automation Toolkit • 1.0.0"""

import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

import opentimelineio as ot

import media
import qc
from rhythm import analyze


def probe(path):
    args = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,width,height,avg_frame_rate,duration:format=duration",
        "-of",
        "json",
        str(path.resolve(strict=True)),
    ]
    return json.loads(subprocess.check_output(args, timeout=45))


def plan(beats, frames, fps, count, minimum):
    gap = math.ceil(minimum * fps)
    if gap < 1 or frames < count * gap:
        raise ValueError("Too little audio for this number of shots")
    if count < 1:
        raise ValueError("No shots")
    cuts = [0]
    for i in range(1, count):
        target = round(frames * i / count)
        lo, hi = cuts[-1] + gap, frames - (count - i) * gap
        options = [round(b * fps) for b in beats if lo <= round(b * fps) <= hi]
        cuts.append(
            min(
                options,
                key=lambda f: (abs(f - target), f),
                default=max(lo, min(hi, target)),
            )
        )
    return cuts + [frames]


def build(
    audio,
    clips,
    output,
    fps=25,
    minimum=1,
    duration=60,
    srt=None,
    smart=False,
    review=False,
):
    output = Path(output).absolute()
    if output.exists():
        raise FileExistsError(output)
    if not clips or len(clips) > 32 or not isinstance(fps, int):
        raise ValueError("Require 1..32 clips and integer fps")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        tmp = Path(folder) / "work"
        result = _build(audio, clips, tmp, fps, minimum, duration, srt, smart, review)
        if output.exists():raise FileExistsError(output)
        tmp.rename(output)
    return result


def _build(audio, clips, output, fps, minimum, duration, srt, smart, review):
    if not clips or not 0 < duration <= 600 or not 1 <= fps <= 120:
        raise ValueError("Check clips, frame rate and analysis duration")
    output.mkdir(parents=True, exist_ok=False)
    info = analyze(audio, output / "rhythm.json", duration=duration)
    frames = int(info["range"]["duration_seconds"] * fps)
    cuts = plan(
        info["beat_candidates_seconds_in_range"], frames, fps, len(clips), minimum
    )
    cues = qc.verify(srt, frames / fps) if srt else 0

    def span(n):
        return ot.opentime.TimeRange(
            ot.opentime.RationalTime(0, fps), ot.opentime.RationalTime(n, fps)
        )

    def shot(path, n, offset=0):
        ref = ot.schema.ExternalReference(target_url=path.resolve().as_uri())
        return ot.schema.Clip(
            name=path.name,
            media_reference=ref,
            source_range=ot.opentime.TimeRange(
                ot.opentime.RationalTime(offset, fps), span(n).duration
            ),
        )

    timeline = ot.schema.Timeline(name="GVM Rough Cut")
    video = ot.schema.Track(name="V1", kind="Video")
    sound = ot.schema.Track(name="A1", kind="Audio")
    rows = []
    for path, start, end in zip(clips, cuts, cuts[1:]):
        meta = probe(path)
        stream = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
        if (
            not stream
            or float(stream.get("duration") or meta["format"]["duration"]) * fps + 1e-6
            < end - start
        ):
            raise ValueError("Missing or short video: " + path.name)
        total = float(stream.get("duration") or meta["format"]["duration"])
        offset, metrics = (
            media.choose(path, total, end - start, fps) if smart else (0, {})
        )
        video.append(shot(path, end - start, offset))
        rows.append(
            dict(
                file=path.name,
                start=start,
                end_exclusive=end,
                video=stream,
                in_frame=offset,
                available=int(total * fps + 1e-6),
                metrics=metrics,
            )
        )
    sound.append(shot(audio, frames))
    timeline.tracks.extend([video, sound])
    media.validate(rows, frames)
    data = dict(
        version=1,
        bpm=round(info["tempo_candidate_bpm"] or 0, 2),
        subtitles=cues,
        fps=fps,
        frames=frames,
        shots=rows,
    )
    (output / "plan.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    dest = str(output / "cut.otio")
    ot.adapters.write_to_file(timeline, dest)
    check = ot.adapters.read_from_file(dest)
    if len(check.tracks) != 2 or any(
        t.duration().value != frames for t in check.tracks
    ):
        raise RuntimeError("OTIO readback failed")
    for clip, row in zip(check.tracks[0], rows, strict=True):
        if (
            clip.source_range.start_time.value != row["in_frame"]
            or clip.duration().value != row["end_exclusive"] - row["start"]
        ):
            raise ValueError("Clip readback failed")
    if review:
        media.render(clips, audio, data, output)
    media.page(data, output)
    print("Verified OTIO:", frames, "frames / cuts", cuts)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", type=Path)
    p.add_argument("clips", nargs="+", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--fps", type=int, default=25)
    p.add_argument("--minimum", type=float, default=1)
    p.add_argument("--duration", type=float, default=60)
    p.add_argument("--srt", type=Path)
    p.add_argument("--smart", action="store_true")
    p.add_argument("--review", action="store_true")
    build(**vars(p.parse_args()))


if __name__ == "__main__":
    main()
