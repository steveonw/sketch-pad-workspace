"""
lesson.py: a longer narrated explainer made of scenes. Each scene is its own Board and script (board.py);
one narration runs through all of them.

    from board import Board
    from lesson import Lesson
    L = Lesson("Riemann sums: area the long way")
    L.scene("Area under a curve", board1, SCRIPT1)                 # drawn: builds up as she talks
    L.scene("Recap", board9, SCRIPT9, still=True)                  # still: whole board at once, cues point
    L.narrate("path/to/kokoro", workdir="out")                     # one narration, word timing
    L.check()                                                      # script, board and highlight problems
    L.contact_sheets("out/sheets")                                 # one page per scene: open every page
    L.clip(95, 125, "out/clip.mp4")                                # quick check across a scene change
    L.render("out/final.mp4")                                      # chapters, caption track, levelled sound

Scene changes (from narrated-explainer-video): the next board fades in during the pause before its first
sentence, at most 1.2 s early, and has finished fading before she speaks. A long pause (quiz think time)
keeps the old board up. Each scene is encoded to its own file; render(only=[k]) redoes just scene k when
the narration has not changed.
"""
import json, math, re, subprocess, sys, time, wave
from pathlib import Path

import skia

from board import Video, ease, HERE, LW, LH

QUIZ = re.compile(r"quiz|test yourself|question|your turn|pause|think|try it", re.I)
SCENE_LEAD, FADE, HOLD_AFTER = 1.2, 0.6, 0.15
LOUDNESS = -16.0                       # LUFS: normal level for online video and lessons (YouTube -14, mono podcast -19)
CEILING = -2.0                         # dBFS: the loudest peak allowed after levelling
MAX_LIMIT = 7.0                        # dB: the most peak limiting allowed; by ear, 7.6 dB was clean and 9.8 dB sounded
                                       # rough on Kokoro, so past this the sound lands a little quieter instead


def clock(t):
    m, s = divmod(round(max(0.0, t), 1), 60); return f"{int(m)}:{s:04.1f}"


def cue_span(v, ln, c):
    """(start, end) of what a cue does on screen."""
    t, a, op = v.cue_time(ln, c), c["args"], c["op"]
    d = (_dur(a[1:], max(0.8, min(3.0, ln.end - t))) if op == "draw" else _dur(a[1:], 0.4) if op in ("show", "hide")
         else _dur(a[2:], 0.8) if op == "go" and not ("ending" in a or "end" in a[2:]) else 0.7 if op == "trace"
         else 0.4 if op in ("ring", "box", "underline") else 0.0)
    return t, t + d


NEW_THOUGHT = ("so ", "now ", "next", "then ", "but ", "because", "this time", "here", "let's", "watch out", "to get",
               "for a", "quick", "using more", "plotting", "notice", "remember", "finally", "in symbols")
CARRY_ON = ("and ", "which", "that ", "their ", "its ", "each ", "with ", "or ", "then multiply")


def natural_gap(ln, nxt, base=0.45):
    """The pause after a sentence, the way a teacher would leave it: a quick hand-off when the next line carries
    straight on, a breath after a long sentence, a beat when a result lands (a highlight) or before a new thought."""
    t, n, words = ln.text.rstrip(), nxt.text.lstrip().lower(), len(ln.text.split())
    if t.endswith((",", ";", ":")): return round(base * 0.55, 3)             # mid-thought
    g = base * 0.65 + 0.02 * words                                             # longer sentence, longer breath (8 words: 0.45 s)
    if t.endswith("?"): g += 0.4                                               # a beat to think
    if any(c["op"] in ("ring", "box", "underline", "trace") for c in ln.cues): g += 0.3   # let the result land
    if n.startswith(NEW_THOUGHT): g += 0.25                                    # a new step is coming
    elif n.startswith(CARRY_ON) or nxt.text.lstrip()[:1].islower(): g -= 0.12  # the next line carries on
    return round(min(1.0, max(0.25, g)), 3)


def tail_need(ln):
    """Seconds of animation that start at the very end of a sentence (cues after its last word)."""
    need = 0.0
    for c in ln.cues:
        if c["pos"] < len(ln.text) - 1: continue
        a, op = c["args"], c["op"]
        need = max(need, _dur(a[1:], 0.8) if op == "draw" else _dur(a[1:], 0.4) if op == "show"
                   else _dur(a[2:], 0.8) if op == "go" and not ("ending" in a or "end" in a[2:]) else 0.0)
    return need


def srt_time(s):
    ms = round(s * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


class Lesson:
    def __init__(self, title="", fps=30, width=1920, tail=1.2, gap=0.45, cast=None, loudness=LOUDNESS,
                 pauses="even"):
        """cast = {"narrator": "af_heart", "student": "am_adam"}: voices for [voice NAME] cues (optional).
        loudness: target LUFS for the final sound (-16 default; -14 for YouTube, about -19 for a mono podcast).
        pauses: "even" (the same gap after every sentence; preferred in a listening test) or "natural" (each gap
            varies with sentence length, a highlighted result, or a new step starting; see natural_gap)."""
        self.title, self.fps, self.width, self.tail, self.gap, self.loudness = title, fps, width, tail, gap, loudness
        self.pauses = pauses
        self.asr = None
        self.cast, self.scenes, self.audio, self.workdir = cast or {}, [], None, Path(".")
        self.timing = "estimate (no narration)"

    # ---------------------------------------------------------------- building
    def scene(self, title, board, script, still=False, speaker=None):
        """Add a scene. still=True shows the finished board from the start; its cues only point at things."""
        v = Video(board, script, self.fps, self.width, still=still)
        v.early = ("title",)                       # the part named "title" starts writing as the scene fades in
        self.scenes.append(dict(title=title, v=v, still=still, speaker=speaker))
        self.estimate()
        return v

    def sentences(self):
        """Every spoken sentence, in order: for validate.py (with spoken.says)."""
        return [ln.text for _, ln in self._lines()]

    def _lines(self):
        return [(k, ln) for k, sc in enumerate(self.scenes) for ln in sc["v"].lines]

    def _speaker(self, k, ln):
        for c in ln.cues:
            if c["op"] == "voice" and c["args"]: return c["args"][0]
        return self.scenes[k]["speaker"]

    # ---------------------------------------------------------------- timing
    def _pause(self, k, i, ln):
        """Pause after sentence i of scene k (None = the normal gap). On a scene's last sentence, [wait N] keeps
        that board fully up for N seconds before the scene change, and drawing cued after the last word gets
        time to finish before the next board fades in."""
        last = i == len(self.scenes[k]["v"].lines) - 1 and k < len(self.scenes) - 1
        if ln.pause is not None: return ln.pause + (self.gap + 0.4 if last else 0.0)
        need = tail_need(ln) if last else 0.0
        if need and need + HOLD_AFTER + FADE + 0.1 > self.gap + 0.4: return need + HOLD_AFTER + FADE + 0.1
        lines = self.scenes[k]["v"].lines
        if self.pauses == "natural" and not last and i < len(lines) - 1:
            return natural_gap(ln, lines[i + 1], self.gap)
        return None

    def _stretch_notes(self):
        """Scene-end pauses lengthened so a drawing cued after the last word can finish (said out loud)."""
        out = []
        for k, sc in enumerate(self.scenes[:-1]):
            ln = sc["v"].lines[-1]
            need = tail_need(ln)
            if ln.pause is None and need and need + HOLD_AFTER + FADE + 0.1 > self.gap + 0.4:
                out.append(f"S{k + 1}: the pause after its last sentence is {need + HOLD_AFTER + FADE + 0.1:.2f}s "
                           f"(not {self.gap + 0.4:.2f}s) so the drawing cued after its last word finishes before the next board")
        return out

    def estimate(self, wpm=165):
        """Timing without narration (first contact sheets): about 165 spoken words per minute plus the real pauses."""
        rows, t, prev = [], 0.3, None
        for k, sc in enumerate(self.scenes):
            for i, ln in enumerate(sc["v"].lines):
                if prev is not None: t += prev if prev >= 0 else self.gap + (0.4 if i == 0 else 0)
                d = max(0.8, len(ln.text.split()) * 60 / wpm); rows.append((t, t + d, None)); t += d
                p = self._pause(k, i, ln); prev = p if p is not None else -1
        if rows: self._layout(rows, rows[-1][1] + max(prev, 0) + self.tail, "estimate (no narration)")

    def _layout(self, rows, total, timing):
        """Give every scene its lines' times and its time on screen."""
        self.total, self.timing, i, spans = total, timing, 0, []
        per = []
        for sc in self.scenes:
            n = len(sc["v"].lines); per.append(rows[i:i + n]); i += n
        begins = [0.0]
        for k in range(1, len(self.scenes)):
            s_k, prev_end, last = per[k][0][0], per[k - 1][-1][1], self.scenes[k - 1]["v"].lines[-1]
            hold = last.pause if last.pause is not None else HOLD_AFTER + tail_need(last)
            b = max(prev_end + hold, s_k - SCENE_LEAD)
            begins.append(min(b, s_k - 0.2))
        self.begins = begins
        self.fades = [0.0] + [max(0.2, min(FADE, per[k][0][0] - 0.05 - begins[k])) for k in range(1, len(self.scenes))]
        for k, sc in enumerate(self.scenes):
            end = begins[k + 1] if k + 1 < len(self.scenes) else total
            sc["v"].set_times(per[k], begins[k], end, timing)

    def narrate(self, model_dir, voice=None, speed=1.0, workdir="out", words=True, asr=None):
        """Voice every scene with Kokoro (scripts/narrate.py, sentence cache), then time everything from it."""
        wd = Path(workdir); wd.mkdir(parents=True, exist_ok=True); self.workdir = wd
        plan = self._plan()
        (wd / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        cmd = [sys.executable, str(HERE / "narrate.py"), str(wd / "plan.json"), "--model-dir", str(model_dir),
               "--speed", str(speed), "--gap", str(self.gap)] + (["--voice", voice] if voice else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
        keep = [l for l in r.stdout.splitlines() if re.match(r"\s*(wrote|pace|warn|WARNING|PROBLEM)", l, re.I)]
        print("\n".join(keep + ["note: " + n for n in self._stretch_notes()]) if keep else r.stderr[-800:])
        if r.returncode: sys.exit("narration failed:\n" + r.stderr[-1500:])
        plan.update(audio="narration.wav", timestamps="labels.txt")       # so check_audio.py can read it
        (wd / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        self.use_labels(wd / "labels.txt", wd / "narration.wav", words=words, asr=asr, model_dir=model_dir)

    def _plan(self):
        scenes = []
        for k, sc in enumerate(self.scenes):
            lines = []
            for i, ln in enumerate(sc["v"].lines):
                d = {"text": ln.text}
                p = self._pause(k, i, ln)
                if p is not None: d["pause_after"] = round(p, 3)
                spk = self._speaker(k, ln)
                if spk: d["speaker"] = spk
                lines.append(d)
            scenes.append({"title": sc["title"], "lines": lines})
        plan = {"title": self.title, "scenes": scenes}
        if self.cast: plan["cast"] = self.cast
        return plan

    def use_labels(self, labels_path, audio_path, words=True, asr=None, model_dir=None):
        """Timing from a narration with one label per sentence (Audacity labels: start, end, text): our own
        narrate.py, the Read Aloud app, or any recording you labelled."""
        rows = [l.rstrip("\n").split("\t") for l in open(labels_path, encoding="utf-8") if l.strip()]
        lines = self._lines()
        if len(rows) != len(lines): sys.exit(f"labels have {len(rows)} sentences, the script has {len(lines)}")
        for (k, ln), (a, b, txt) in zip(lines, rows):
            if re.sub(r"\W+", "", txt.lower()) != re.sub(r"\W+", "", ln.text.lower()):
                sys.exit(f'narration is out of date for scene {k + 1}: "{ln.text[:60]}" (narrate again)')
        with wave.open(str(audio_path)) as w: dur = w.getnframes() / w.getframerate()
        self.audio, self.workdir = Path(audio_path), Path(audio_path).parent
        plan = self._plan(); plan.update(audio=str(Path(audio_path).resolve()), timestamps=str(Path(labels_path).resolve()))
        (self.workdir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        wst, timing = [None] * len(rows), "sentence estimate"
        if words:
            try:
                sys.path.insert(0, str(HERE)); import align
                m = align.find_model(asr, near=[model_dir, Path(labels_path).parent])
                if not m: raise RuntimeError(f"speech model {align.MODEL} not found (pass asr=..., or set BOARD_VIDEO_ASR)")
                self.asr = m
                import sherpa_onnx  # noqa: F401
                res = align.align_cached(audio_path, align.read_labels(labels_path), m, Path(labels_path).parent / "words.json")
                wst = [r["starts"] for r in res]; timing = "word timing"
                heard = sum(r["matched"] for r in res); total = sum(len(r["words"]) for r in res)
                print(f"word timing: {heard}/{total} words heard clearly" + (", the rest placed between their neighbours" if heard < total else ""))
            except Exception as e:
                print(f"WARNING word timing off ({e}); cues use the sentence estimate (up to ~0.4 s late)")
        self._layout([(float(a), float(b), w) for (a, b, _), w in zip(rows, wst)], dur + self.tail, timing)

    # ---------------------------------------------------------------- checks
    def check(self):
        """Every problem in the script, the boards and the highlights. Fix them all before rendering."""
        out, prev = [], ""
        for k, sc in enumerate(self.scenes):
            for p in sc["v"].check(quiet=True): out.append(f"S{k + 1} {sc['title']}: {p}")
            for i, ln in enumerate(sc["v"].lines):
                if ln.text.rstrip().endswith("?") and (QUIZ.search(ln.text) or QUIZ.search(prev)) and (ln.pause or 0) < 4:
                    out.append(f"S{k + 1}.{i + 1}: quiz question needs [wait 4] or more after it: \"{ln.text[:50]}\"")
                spk = self._speaker(k, ln)
                if spk and spk not in self.cast: out.append(f'S{k + 1}.{i + 1}: speaker "{spk}" is not in the cast')
                prev = ln.text
            if not sc["title"]: out.append(f"S{k + 1}: no title (titles become chapters)")
            v, end = sc["v"], sc["v"].total
            for i, ln in enumerate(v.lines):
                for c in ln.cues:
                    if c["op"] not in ("draw", "show", "go"): continue
                    t0, t1 = cue_span(v, ln, c)
                    if t1 > end + 0.05:
                        out.append(f'S{k + 1}.{i + 1}: [{c["op"]} {" ".join(c["args"])}] is still running when the scene ends '
                                   f'({t1 - end:.1f}s cut off): move the cue earlier in the sentence or shorten it')
        for p in out: print("PROBLEM:", p)
        n = len(self._lines()); cues = sum(len(ln.cues) for _, ln in self._lines())
        print(f"check: {len(self.scenes)} scenes, {n} sentences, {cues} cues, {clock(self.total)} long, "
              f"timing: {self.timing}, {len(out)} problems")
        if not self.audio:
            print("NOTE: this check used estimated timing. Each new Python run starts that way: call L.narrate(...) "
                  "(instant from its cache) or L.use_labels(...) first for the real check.")
        return out

    def check_audio(self, asr=None):
        """The narration check from narrated-explainer-video: listens back to every sentence and compares it with
        the script, and reports silences, clipping, pauses and quiz think time."""
        asr = asr or self.asr
        if not asr: sys.exit("check_audio needs the speech model folder: L.check_audio(asr=...)")
        r = subprocess.run([sys.executable, str(HERE / "check_audio.py"), str(self.workdir / "plan.json"), "--asr-dir", str(asr)],
                           capture_output=True, text=True)
        print(r.stdout[-3000:] + r.stderr[-1500:]); return r.returncode == 0

    # ---------------------------------------------------------------- pictures
    def scene_at(self, t):
        k = 0
        while k + 1 < len(self.scenes) and t >= self.begins[k + 1]: k += 1
        return k

    def _frame(self, t, surf, tmp, caches):
        k = self.scene_at(t); v = self.scenes[k]["v"]; c = surf.getCanvas()
        if k and t < self.begins[k] + self.fades[k]:                    # cross-fade from the previous board
            self.scenes[k - 1]["v"].frame(t, c, caches[k - 1])
            v.frame(t, tmp.getCanvas(), caches[k])
            p = skia.Paint(Alphaf=ease((t - self.begins[k]) / self.fades[k]))
            c.drawImage(tmp.makeImageSnapshot(), 0, 0, skia.SamplingOptions(), p)
        else:
            v.frame(t, c, caches[k])

    def still(self, t, path=None):
        v = self.scenes[0]["v"]; surf, tmp = skia.Surface(v.W, v.H), skia.Surface(v.W, v.H)
        self._frame(t, surf, tmp, [{} for _ in self.scenes]); img = surf.makeImageSnapshot()
        if path: img.save(str(path), skia.kPNG)
        return img

    def _settle_times(self, k):
        """(time, sentence index) for contact-sheet frames: a moment after each group of cues finishes, moved to just
        before the next animation starts if that comes sooner, so no frame catches an item half drawn. A group still
        moving when the next one starts has no clean moment and gets no frame of its own."""
        v = self.scenes[k]["v"]; spans, groups = [], {}
        for i, ln in enumerate(v.lines):
            for c in ln.cues:
                a, z = cue_span(v, ln, c); spans.append((a, z))
                key = round(a, 1); groups[key] = (max(groups.get(key, (0, 0))[0], z), i)
            if not ln.cues: m = (ln.start + ln.end) / 2; groups[round(m, 1)] = (m, i)
        shots = []
        for g0 in sorted(groups):
            z, i = groups[g0]
            t = min(z + 0.15, v.lines[i + 1].start - 0.05 if i + 1 < len(v.lines) else v.total - 0.05)
            busy = [a for a, e in spans if a > g0 + 0.05 and a < t < e]          # another item mid-animation at t
            if busy:
                t = min(busy) - 0.03
                if t < z - 0.02: continue                                         # overlapping: no clean frame
            if not shots or t - shots[-1][0] > 0.3: shots.append((t, i))
        return shots

    def contact_sheets(self, folder, cols=3, tw=600):
        """One page per scene: the finished board large, then a frame after every group of cues settles,
        labelled with scene.sentence, video time, time into the scene and the sentence. Also all pages as a PDF."""
        from PIL import Image, ImageDraw, ImageFont
        folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
        def font(sz, bold=False):
            for n in (["Inter-Bold.otf", "DejaVuSans-Bold.ttf"] if bold else ["Inter-Regular.otf", "DejaVuSans.ttf"]):
                try: return ImageFont.truetype(n, sz)
                except OSError: pass
            return ImageFont.load_default()
        fh, fc = font(30, True), font(15)
        pil = lambda img, w: Image.fromarray(img.toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3]).resize((w, w * 9 // 16), Image.LANCZOS)
        pages = []
        for k, sc in enumerate(self.scenes):
            v = sc["v"]; shots = self._settle_times(k); th = tw * 9 // 16; W = cols * tw
            big_w = W - 200; big_h = big_w * 9 // 16; rows = math.ceil(len(shots) / cols); CH = 22 + 18 * 3
            page = Image.new("RGB", (W, 70 + big_h + 50 + rows * (th + CH)), (22, 22, 22)); d = ImageDraw.Draw(page)
            d.rectangle([0, 0, W, 64], fill=(52, 44, 24))
            d.text((20, 14), f"Scene {k + 1}: {sc['title']}" + ("  (still)" if sc["still"] else ""), font=fh, fill=(255, 210, 110))
            d.text((W - 20, 24), f"starts at {clock(v.begin)} in the video, {v.total - v.begin:.1f} s long", font=fc, fill="white", anchor="ra")
            page.paste(pil(self.still(v.total - 0.08), big_w), (100, 70))
            d.text((100, 70 + big_h + 12), f"end of scene ({clock(v.total - 0.08)}): every frame below is a moment after its cues finish",
                   font=fc, fill=(200, 200, 200))
            y0 = 70 + big_h + 50
            for j, (t, i) in enumerate(shots):
                x, y = (j % cols) * tw, y0 + (j // cols) * (th + CH)
                page.paste(pil(self.still(t), tw), (x, y))
                d.text((x + 6, y + th + 4), f"S{k + 1}.{i + 1}  {clock(t)}  (+{t - v.begin:.1f}s)", font=fc, fill=(255, 210, 110))
                lines, cur = [], ""                      # the whole sentence, wrapped: the words a cue sits on matter
                for w in v.lines[i].text.split():
                    if cur and d.textlength(cur + " " + w, font=fc) > tw - 14: lines.append(cur); cur = w
                    else: cur = (cur + " " + w).strip()
                lines.append(cur)
                for n, l in enumerate(lines[:3]): d.text((x + 6, y + th + 22 + 18 * n), l + (" …" if n == 2 and len(lines) > 3 else ""), font=fc, fill="white")
            p = folder / f"scene{k + 1:02d}.png"; page.save(p); pages.append(page)
        pages[0].save(folder / "contact_sheets.pdf", save_all=True, append_images=pages[1:], resolution=100)
        print(f"wrote {len(pages)} scene pages to {folder} (and contact_sheets.pdf)")

    # ---------------------------------------------------------------- sound, captions, chapters
    def _measure(self, path):
        """(integrated loudness LUFS, true peak dBTP) of an audio file, from ffmpeg's ebur128."""
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        summ = r[r.rfind("Summary:"):]
        I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1)); P = float(re.search(r"Peak:\s+(-?[\d.inf]+) dBFS", summ).group(1))
        return I, P

    def _levelled(self):
        """The narration at the target loudness (default -16 LUFS), peaks no higher than -1.5 dBFS, padded to the
        video length. Kokoro's loudest peaks sit about 20 dB above its average, so reaching -16 usually needs a
        peak limiter first: a fast limiter trims only the loudest peaks, then one plain gain raises everything.
        It prints how much limiting it did, so nothing happens silently."""
        out = self.workdir / "narration_levelled.wav"
        key = f"{self.audio.stat().st_mtime_ns}-{self.total:.3f}-{self.loudness}"
        kf = out.with_suffix(".key")
        if out.exists() and kf.exists() and kf.read_text() == key and out.with_suffix(".lufs").exists(): return out
        I0, P0 = self._measure(self.audio)
        gain = self.loudness - I0; over = P0 + gain - CEILING
        src, note, short = self.audio, "no limiting needed", 0.0
        if over > MAX_LIMIT:                           # reaching the target would need harsh limiting: land quieter
            short = over - MAX_LIMIT; gain -= short; over = MAX_LIMIT
        if over > 0:                                   # trim the loudest peaks before raising the level
            lim = 10 ** ((CEILING - gain - 0.3) / 20)
            lim_out = self.workdir / "narration_limited.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af",
                            f"aresample=48000,alimiter=limit={max(lim, 0.0625):.4f}:attack=2:release=60:level=disabled",
                            str(lim_out)], check=True)
            src = lim_out; I1, _ = self._measure(src); gain = self.loudness - short - I1
            note = f"loudest peaks limited by up to {over:.1f} dB"
            if short: note += (f"; {short:.1f} dB short of {self.loudness:.0f} LUFS, because more limiting than "
                               f"{MAX_LIMIT:.0f} dB makes this voice sound rough")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af",
                        f"volume={gain:.2f}dB,aresample=48000,apad,atrim=0:{self.total:.3f}", "-ar", "48000", str(out)], check=True)
        I2, P2 = self._measure(out)
        kf.write_text(key); out.with_suffix(".lufs").write_text(f"{I2:.1f}")
        print(f"sound levelled from {I0:.1f} to {I2:.1f} LUFS, peak {P2:.1f} dBFS ({note})")
        return out

    def captions(self, path, max_chars=84):
        """Caption track: long sentences split at commas or between words, each piece timed by its first word."""
        cues = []
        for k, ln in self._lines():
            words = ln.text.split()
            st = ln.wstarts or [ln.start + (ln.end - ln.start) * i / len(words) for i in range(len(words))]
            pieces, cur = [], []
            for i, w in enumerate(words):
                cur.append(i); txt = " ".join(words[j] for j in cur)
                if len(txt) > max_chars - 12 and w[-1] in ",;:" or len(txt) > max_chars:
                    if len(txt) > max_chars and len(cur) > 1: cur.pop(); pieces.append(cur); cur = [i]
                    else: pieces.append(cur); cur = []
            if cur: pieces.append(cur)
            for j, p in enumerate(pieces):
                a = st[p[0]]; b = st[pieces[j + 1][0]] - 0.02 if j + 1 < len(pieces) else ln.end
                cues.append((a, b, " ".join(words[i] for i in p)))
        Path(path).write_text("".join(f"{n}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n" for n, (a, b, t) in enumerate(cues, 1)),
                              encoding="utf-8")
        return path

    def _chapters(self, path):
        meta = [";FFMETADATA1", f"title={self.title}"]
        for k, sc in enumerate(self.scenes):
            e = self.begins[k + 1] if k + 1 < len(self.scenes) else self.total
            meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(self.begins[k] * 1000)}", f"END={round(e * 1000)}",
                     f"title={k + 1:02d}. {sc['title']}"]
        Path(path).write_text("\n".join(meta) + "\n", encoding="utf-8"); return path

    # ---------------------------------------------------------------- video
    def _encode(self, frames, out, audio=None, a0=0.0):
        """frames: iterable of times. Raw RGBA straight into ffmpeg; temp name, renamed when ffmpeg succeeds."""
        v = self.scenes[0]["v"]; out = Path(out); tmp = out.with_name(out.stem + ".part.mp4")
        frames = list(frames)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{v.W}x{v.H}", "-r", str(self.fps), "-i", "-"]
        if audio: cmd += ["-ss", f"{a0:.3f}", "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "160k", "-shortest"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        surf, tmpsurf, caches = skia.Surface(v.W, v.H), skia.Surface(v.W, v.H), [{} for _ in self.scenes]
        for t in frames:
            self._frame(t, surf, tmpsurf, caches)
            ff.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        ff.stdin.close()
        if ff.wait(): sys.exit(f"ffmpeg failed on {out}")
        tmp.replace(out); return out

    def clip(self, t0, t1, out):
        """A short piece with sound, for checking a scene change or one moment before the full render."""
        a = self._levelled() if self.audio else None
        n0, n1 = int(t0 * self.fps), int(min(t1, self.total) * self.fps)
        self._encode((i / self.fps for i in range(n0, n1)), out, a, n0 / self.fps)
        print(f"wrote {out}: {clock(n0 / self.fps)} to {clock(n1 / self.fps)}")

    def render(self, out="final.mp4", only=None):
        """Each scene to its own file (scenes/sceneNN.mp4), joined without re-encoding, then the levelled
        narration, a caption track and chapters added. only=[k, ...] re-renders just those scenes (numbered
        from 1) and reuses the others; only do that when the narration has not changed."""
        if not self.audio: sys.exit("render needs narration: L.narrate(...) or L.use_labels(...); use clip() or contact_sheets() for drafts")
        out = Path(out); seg = out.with_name(out.stem + "_scenes"); seg.mkdir(parents=True, exist_ok=True)
        N = int(math.ceil(self.total * self.fps)); F = [int(round(b * self.fps)) for b in self.begins] + [N]
        t_start = time.time()
        for k in range(len(self.scenes)):
            f = seg / f"scene{k + 1:02d}.mp4"
            if only and (k + 1) not in only and f.exists(): continue
            t = time.time(); self._encode((i / self.fps for i in range(F[k], F[k + 1])), f)
            print(f"  scene {k + 1}/{len(self.scenes)}: {(F[k + 1] - F[k]) / self.fps:.1f}s rendered in {time.time() - t:.1f}s")
        (seg / "list.txt").write_text("".join(f"file 'scene{k + 1:02d}.mp4'\n" for k in range(len(self.scenes))))
        joined = seg / "joined.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(seg / "list.txt"), "-c", "copy", str(joined)], check=True)
        audio = self._levelled(); srt = self.captions(out.with_suffix(".srt")); ch = self._chapters(seg / "chapters.txt")
        tmp = out.with_name(out.stem + ".part.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), "-i", str(audio), "-f", "ffmetadata", "-i", str(ch), "-i", str(srt),
                        "-map", "0:v", "-map", "1:a", "-map", "3:s", "-map_chapters", "2", "-map_metadata", "2",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
                        "-t", f"{N / self.fps:.3f}", "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(out)
        print(f"wrote {out}: {clock(N / self.fps)}, {len(self.scenes)} scenes (chapters), captions track, "
              f"{audio.with_suffix('.lufs').read_text()} LUFS, rendered in {time.time() - t_start:.0f}s")
        return out

    # ---------------------------------------------------------------- your own voice
    def export_tts(self, folder):
        """Text for reading in your own voice or app: narration_all.txt (one sentence per line, a blank line between
        scenes), sceneNN.txt, and script_with_scene_headings.md. Then use_labels(labels, wav) with its sentence labels."""
        folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); md, allt = [f"# {self.title}\n"], []
        for k, sc in enumerate(self.scenes):
            t = [ln.text for ln in sc["v"].lines]
            (folder / f"scene{k + 1:02d}.txt").write_text("\n".join(t) + "\n", encoding="utf-8")
            allt.append("\n".join(t)); md.append(f"## {k + 1}. {sc['title']}\n\n" + "\n".join(t) + "\n")
        (folder / "narration_all.txt").write_text("\n\n".join(allt) + "\n", encoding="utf-8")
        (folder / "script_with_scene_headings.md").write_text("\n".join(md), encoding="utf-8")
        print("wrote", folder)


from board import _dur  # noqa: E402  (after the class so the docstring stays at the top)
