#!/usr/bin/env python3
"""TTS 基线探测：Open JTalk (pyopenjtalk-plus) 合成 5 句并测量 RTF。
依赖：pip install pyopenjtalk-plus
输出：tools/probe_out/*.wav
"""
import os
import time
import wave
import numpy as np

try:
    import pyopenjtalk
except ImportError:
    raise SystemExit("缺少 pyopenjtalk-plus：.venv-ja/bin/pip install pyopenjtalk-plus")

OUT = os.path.join(os.path.dirname(__file__), "probe_out")
os.makedirs(OUT, exist_ok=True)

TESTS = [
    ("a_ringo", "りんご"),
    ("b_ringo_sentence", "これは りんご です。"),
    ("c_aisatsu", "おはようございます。今日はいい天気ですね。"),
    ("d_cat", "猫が机の上にいます。"),
    ("e_miyazaki", "宮崎駿の映画は、自然と人間の関係を描いています。"),
]

for name, text in TESTS:
    t0 = time.time()
    x, sr = pyopenjtalk.tts(text, speed=1.0)
    dt = time.time() - t0
    dur = len(x) / sr
    print(f"{name}: {text} | sr={sr} dur={dur:.2f}s synth={dt:.2f}s RTF={dt / dur:.3f}")
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
