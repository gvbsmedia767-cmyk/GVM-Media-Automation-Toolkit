"""Decode an audio excerpt and estimate beats locally."""
import hashlib
import json
import subprocess
import librosa
import numpy as np


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def analyze(source, output, duration=60):
    if not 0 < duration <= 600:
        raise ValueError("Invalid duration")
    path = source.resolve(strict=True)
    signature = fingerprint(path)
    rate = 22050
    command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-protocol_whitelist",
               "file,pipe", "-i", str(path), "-t", str(duration), "-vn", "-ac", "1",
               "-ar", str(rate), "-f", "f32le", "-"]
    samples = np.frombuffer(subprocess.check_output(command, timeout=180), dtype="<f4")
    if not samples.size or not np.isfinite(samples).all():
        raise ValueError("No usable audio")
    tempo, beats = librosa.beat.beat_track(y=samples, sr=rate, units="time", trim=False, hop_length=256)
    if fingerprint(path) != signature:
        raise ValueError("Audio changed while reading")
    result = dict(source_sha256=signature, range=dict(duration_seconds=samples.size/rate),
                  tempo_candidate_bpm=float(np.ravel(tempo)[0]),
                  beat_candidates_seconds_in_range=beats.tolist())
    with output.open("x", encoding="utf8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    return result
