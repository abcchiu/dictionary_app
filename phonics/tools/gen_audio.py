#!/usr/bin/env python3
"""Render every clip in tools/clips.json with Kokoro (open-source TTS, voice af_heart)
and write phonics/audio/<mode>.js holding base64 MP3s.

Each clip key is a phoneme string (misaki US set). Two takes are made:
normal speed and slow speed (for 「慢慢拼」).

Needs: pip install kokoro-onnx lameenc numpy
Model files (from github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0):
  kokoro-v1.0.onnx  voices-v1.0.bin
Usage:
  python3 gen_audio.py /path/to/model_dir
"""
import base64
import json
import sys
from pathlib import Path

import lameenc
import numpy as np
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "audio"
VOICE = "af_heart"
SPEEDS = (0.88, 0.6)
SR = 24000


def tidy(a):
    """Trim quiet edges, keep small margins, fade in/out."""
    a = np.asarray(a, dtype=np.float32)
    thr = max(0.01, float(np.abs(a).max()) * 0.02)
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx):
        a = a[max(0, idx[0] - int(0.03 * SR)): idx[-1] + int(0.06 * SR)]
    peak = float(np.abs(a).max()) or 1.0
    a = a * (0.89 / peak)
    f = min(len(a) // 4, int(0.012 * SR))
    if f:
        a[:f] *= np.linspace(0, 1, f)
        a[-f:] *= np.linspace(1, 0, f)
    return a


def to_mp3(a):
    enc = lameenc.Encoder()
    enc.set_bit_rate(40)
    enc.set_in_sample_rate(SR)
    enc.set_channels(1)
    enc.set_quality(2)
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2").tobytes()
    return enc.encode(pcm) + enc.flush()


def main():
    model_dir = Path(sys.argv[1])
    k = Kokoro(str(model_dir / "kokoro-v1.0.onnx"), str(model_dir / "voices-v1.0.bin"))
    clips = json.loads((HERE / "clips.json").read_text(encoding="utf-8"))
    cache = {}
    for f in OUT.glob("*.js"):  # reuse clips rendered before
        t = f.read_text(encoding="utf-8")
        cache.update(json.loads(t[t.index(",") + 1: t.rindex(")")]))
    print("cached", len(cache), flush=True)
    OUT.mkdir(exist_ok=True)
    total = sum(len(v) for v in clips.values())
    done = 0
    for mode, keys in clips.items():
        out = {}
        for ph in keys:
            if ph not in cache:
                takes = []
                for sp in SPEEDS:
                    a, sr = k.create(ph + ".", VOICE, speed=sp, is_phonemes=True)
                    assert sr == SR
                    takes.append(base64.b64encode(to_mp3(tidy(a))).decode())
                cache[ph] = takes
            out[ph] = cache[ph]
            done += 1
            if done % 50 == 0:
                print(f"{done}/{total}", flush=True)
        js = ("/* Kokoro (af_heart) 預錄語音，由 tools/gen_audio.py 產生 */\n"
              f"PhonicsAudio.add({json.dumps(mode)},"
              + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ");\n")
        (OUT / f"{mode}.js").write_text(js, encoding="utf-8")
        print(mode, len(out), f"{len(js) / 1e6:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
