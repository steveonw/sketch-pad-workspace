"""Measure a finished explainer video the same way v1, v2 and the merged-skill slice were measured.

    python measure.py video.mp4 [frames-folder]

Prints: length, streams (is there a caption track?), chapters, loudness (LUFS) and peak, the quiet gap at
every scene change (chapter start) next to the typical gap between sentences, and the longest gaps (a quiz
pause should be one of them). With a frames folder it also saves the last frame of every chapter, so the
finished boards can be looked at side by side. Needs ffmpeg/ffprobe only.

Baselines (Riemann Sums the Long Way):
    v2 (board-explainer-video, joined by hand):  7:40, -22.5 LUFS, about 3.3 s quiet at every scene change
    merged test slice (4 scenes):                2:44, -16.1 LUFS, about 1.65 s at a scene change vs 1.2 s between sentences
"""
import json, re, statistics, subprocess, sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main(video, frames=None):
    info = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-show_chapters", "-of", "json", video]).stdout)
    dur = float(info["format"]["duration"])
    kinds = [s["codec_type"] for s in info["streams"]]
    chapters = [(float(c["start_time"]), float(c["end_time"]), c.get("tags", {}).get("title", "")) for c in info.get("chapters", [])]
    m, s = divmod(dur, 60)
    print(f"{Path(video).name}: {int(m)}:{s:04.1f}  streams: {', '.join(kinds)}  "
          f"caption track: {'yes' if 'subtitle' in kinds else 'NO'}  chapters: {len(chapters) or 'NONE'}")

    err = run(["ffmpeg", "-hide_banner", "-i", video, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    summ = err[err.rfind("Summary:"):]
    I = re.search(r"I:\s+(-?[\d.]+) LUFS", summ); P = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ)
    if I: print(f"loudness {float(I.group(1)):.1f} LUFS (aim about -16), peak {float(P.group(1)) if P else float('nan'):.1f} dBFS (aim below -1)")

    err = run(["ffmpeg", "-hide_banner", "-i", video, "-map", "0:a", "-af", "silencedetect=n=-45dB:d=0.3", "-f", "null", "-"]).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    gaps = [(a, b) for a, b in zip(starts, ends) if b - a < 30]
    if gaps:
        print(f"quiet gaps: {len(gaps)}, typical {statistics.median(b - a for a, b in gaps):.2f} s "
              f"(between sentences), longest: " + ", ".join(f"{b - a:.1f} s at {a:.0f}s" for a, b in sorted(gaps, key=lambda g: g[0] - g[1])[:3]))
    for k, (c0, c1, title) in enumerate(chapters):
        if k == 0: continue
        near = [(a, b) for a, b in gaps if a - 3 <= c0 <= b + 3]
        g = max(near, key=lambda g: g[1] - g[0]) if near else None
        print(f"  scene change {k + 1:2d} at {c0:6.1f}s  {title[:40]:40s}  quiet {g[1] - g[0]:.2f} s" if g else
              f"  scene change {k + 1:2d} at {c0:6.1f}s  {title[:40]:40s}  no quiet gap found")

    if frames:
        out = Path(frames); out.mkdir(parents=True, exist_ok=True)
        for k, (c0, c1, title) in enumerate(chapters or [(0, dur, "whole")]):
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, c1 - 0.3):.2f}", "-i", video, "-frames:v", "1", str(out / f"scene{k + 1:02d}_end.png")])
        print(f"saved the last frame of {len(chapters) or 1} scenes to {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
