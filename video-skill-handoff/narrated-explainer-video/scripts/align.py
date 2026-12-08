"""Word timing for a narration: when does each word of each sentence start?

The text is already known (the script), so the speech recogniser only has to place words in time.
Words it mishears ("pi" -> "pie", "cosine theta" -> "kosyntheta") are matched by position, and any
word it misses is placed between its neighbours by character position.

Model: sherpa-onnx zipformer small English (about 30 MB used), from the sherpa-onnx "asr-models" release
  sherpa-onnx-zipformer-small-en-2023-06-26  ->  encoder-epoch-99-avg-1.int8.onnx, decoder-epoch-99-avg-1.onnx,
                                                 joiner-epoch-99-avg-1.int8.onnx, tokens.txt
pip install sherpa-onnx

python align.py narration.wav labels.txt [model-folder]      # prints every word with its start time
"""
import difflib, hashlib, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np

SR = 16000
MODEL = "sherpa-onnx-zipformer-small-en-2023-06-26"
FILES = ("encoder-epoch-99-avg-1.int8.onnx", "decoder-epoch-99-avg-1.onnx", "joiner-epoch-99-avg-1.int8.onnx", "tokens.txt")


def find_model(hint=None, near=()):
    """The model folder: the hint, $BOARD_VIDEO_ASR, or a folder named like the model next to/inside `near` folders."""
    cands = [hint, os.environ.get("BOARD_VIDEO_ASR")]
    for n in near:
        if n:
            n = Path(n).resolve()
            cands += [n / sub / MODEL for sub in ("", "asr", "models")] + [n.parent / sub / MODEL for sub in ("", "asr", "models")]
    here = Path(__file__).resolve().parent
    cands += [here / MODEL, here.parent / MODEL, Path.home() / MODEL, Path.cwd() / MODEL]
    for c in cands:
        if c and all((Path(c) / f).exists() for f in FILES): return Path(c)
    return None


def recognizer(model_dir):
    import sherpa_onnx
    d = Path(model_dir)
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(d / FILES[0]), decoder=str(d / FILES[1]), joiner=str(d / FILES[2]), tokens=str(d / FILES[3]),
        num_threads=2)


def load16k(wav):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768


norm = lambda w: re.sub(r"[^a-z']", "", w.lower())


def word_offsets(text):
    """Character offset of every word in a sentence (words = runs of non-space)."""
    return [m.start() for m in re.finditer(r"\S+", text)]


def align(wav, labels, model_dir):
    """labels: [(start, end, text)] -> per sentence dict(words, starts, heard, matched); starts in absolute seconds."""
    rec, x, out = recognizer(model_dir), load16k(wav), []
    for s0, s1, text in labels:
        a, b = max(0, int((s0 - 0.05) * SR)), int((s1 + 0.05) * SR)
        st = rec.create_stream(); st.accept_waveform(SR, x[a:b]); rec.decode_stream(st)
        heard, cur = [], None                          # tokens -> words, each with its first token's time
        for tok, t in zip(st.result.tokens, st.result.timestamps):
            if tok.startswith(("▁", " ")) or cur is None:   # sherpa 1.x marks word starts with ▁, 2.x with a space
                cur = [tok.lstrip("▁ "), a / SR + t]; heard.append(cur)
            else:
                cur[0] += tok
        words = text.split(); pos = word_offsets(text)
        times = [None] * len(words)
        sm = difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(w) for w, _ in heard], autojunk=False)
        matched = 0
        for blk in sm.get_matching_blocks():
            for k in range(blk.size): times[blk.a + k] = heard[blk.b + k][1]; matched += 1
        # keep times in order (a stray early match must not put a later word before an earlier one)
        for i in range(1, len(times)):
            if times[i] is not None:
                prev = max((t for t in times[:i] if t is not None), default=None)
                if prev is not None and times[i] < prev: times[i] = None
        known = [(i, t) for i, t in enumerate(times) if t is not None]
        ends = pos + [len(text)]
        for i in range(len(times)):                    # missed or misheard words: between their known neighbours
            if times[i] is not None: continue
            L = max([(j, t) for j, t in known if j < i], default=(None, s0))
            R = min([(j, t) for j, t in known if j > i], default=(None, s1))
            pl = ends[L[0]] if L[0] is not None else 0; pr = ends[R[0]] if R[0] is not None else len(text)
            times[i] = L[1] + (R[1] - L[1]) * ((pos[i] - pl) / max(1, pr - pl))
        out.append(dict(text=text, words=words, starts=[round(t, 3) for t in times],
                        heard=" ".join(w for w, _ in heard), matched=matched))
    return out


def align_cached(wav, labels, model_dir, cache):
    """align(), reusing cache (a json file) while the audio and the labels are unchanged."""
    h = hashlib.sha1(Path(wav).read_bytes() + json.dumps(labels).encode()).hexdigest()
    cache = Path(cache)
    if cache.exists():
        try:
            d = json.loads(cache.read_text(encoding="utf-8"))
            if d.get("hash") == h: return d["sentences"]
        except Exception: pass
    res = align(wav, labels, model_dir)
    cache.write_text(json.dumps({"hash": h, "sentences": res}, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def read_labels(path):
    return [(float(a), float(b), c) for a, b, c in
            (l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8") if l.strip())]


if __name__ == "__main__":
    m = find_model(sys.argv[3] if len(sys.argv) > 3 else None, near=[Path(sys.argv[1]).parent])
    if not m: sys.exit(f"speech model not found: put {MODEL} next to this script or set BOARD_VIDEO_ASR")
    for r in align(sys.argv[1], read_labels(sys.argv[2]), m):
        print(f'{r["matched"]}/{len(r["words"])} heard | {r["heard"]}')
        print("   ", "  ".join(f"{w}@{t:.2f}" for w, t in zip(r["words"], r["starts"])))
