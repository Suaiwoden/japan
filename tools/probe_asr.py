#!/usr/bin/env python3
"""ASR 探测：sherpa-onnx + moonshine-ja（tiny/base）识别 probe_out 的音频。
依赖：pip install sherpa-onnx
模型目录（放在 tools/models/ 下）：
  sherpa-onnx-moonshine-tiny-ja-quantized-2026-02-27
  sherpa-onnx-moonshine-base-ja-quantized-2026-02-27
"""
import glob
import os
import time
import wave
import numpy as np
import sherpa_onnx

HERE = os.path.dirname(__file__)
AUDIO = sorted(glob.glob(os.path.join(HERE, "probe_out", "*.wav")))


def read_wav(path):
    w = wave.open(path, "rb")
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    return x, sr


for name in ("tiny", "base"):
    base = os.path.join(HERE, "models", f"sherpa-onnx-moonshine-{name}-ja-quantized-2026-02-27")
    if not os.path.isdir(base):
        print(f"[skip] {name}: 模型目录不存在 {base}")
        continue
    rec = sherpa_onnx.OfflineRecognizer.from_moonshine_v2(
        encoder=os.path.join(base, "encoder_model.ort"),
        decoder=os.path.join(base, "decoder_model_merged.ort"),
        tokens=os.path.join(base, "tokens.txt"),
        num_threads=4,
    )
    print("==", name)
    files = AUDIO + [os.path.join(base, "test_wavs", "0.wav")]
    for f in files:
        if not os.path.exists(f):
            continue
        x, sr = read_wav(f)
        t0 = time.time()
        s = rec.create_stream()
        s.accept_waveform(sr, x)
        rec.decode_stream(s)
        dt = time.time() - t0
        dur = len(x) / sr
        print(f"{os.path.basename(f)}: {s.result.text!r} | {dur:.2f}s infer={dt:.2f}s RTF={dt / dur:.3f}")
