# GVM Media Automation Toolkit 1.0.0

Windows edition • Good Vibes Media

Turn a soundtrack and an ordered selection of clips into a frame-checked OpenTimelineIO rough cut. Review a 720p proxy locally and click the shot strip to check timing. Runs offline after installation. No accounts, editor connection or model downloads required.

## Quick start (Windows PowerShell, Python 3.12 x64)

Install FFmpeg and FFprobe on PATH with libx264 and AAC. Use a writable folder. From the extracted directory:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements-win.lock
    .\.venv\Scripts\python -m pip install --no-build-isolation --no-deps .
    .\.venv\Scripts\python demo.py Trial
    Start-Process Trial\result\index.html
    .\.venv\Scripts\gvm-ui

## First edit

    .\.venv\Scripts\gvm-cut audio.wav A.mp4 B.mp4 --duration 12 --fps 25 --smart --review --output Edit01

Use a new folder. One video per slot in supplied order, up to 32. Audio starts at zero. Default 60 seconds, max 600, limited by decoded audio. Use integer project rates 1–120 and constant frame rate footage. Match source and project rates for accurate relinking. No camera audio. Minimum slot length defaults to one second (--minimum). Beat estimates are optional. Each boundary snaps to the nearest feasible beat or falls back to an equal division. If any selected source is too short, reorder or shorten the edit. --smart scores luma spread, motion and exposure at 4 Hz over the first 90 seconds and penalizes abrupt changes. It cannot identify subjects or story moments.

--srt captions.srt validates UTF-8 SRT timestamps and ranges only. --review creates an H.264/AAC proxy. The proxy is not a master. Keep original media in place. cut.otio references absolute source URLs. plan.json records half-open frame intervals, rhythm.json includes a source hash. Treat all outputs as private. No direct writes to Resolve. Test OTIO import in a disposable timeline before production. Fractional FPS, variable frame rate, multi-angle sync, speed effects, HDR grading and source timecode offsets are outside this build.

## Automation

Configure an MCP client to launch the absolute path of .venv/Scripts/gvm-mcp.exe over stdio. The single tool cut_frames accepts beats in seconds, frames, fps, count and optional minimum. It never accesses files. Example input:

    {"beats":[2.2],"frames":100,"fps":25,"count":2}

Expected boundaries [0,55,100]. The CLI performs media operations separately.

## Verification

    .\.venv\Scripts\python -m unittest -v test_kit
    .\.venv\Scripts\python desktop_check.py Trial
    .\.venv\Scripts\python -m pip check

See GUIDE_RU.md for Russian instructions. MIT license. Dependencies and FFmpeg retain their own licenses.
