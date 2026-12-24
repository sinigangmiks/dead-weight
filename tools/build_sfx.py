#!/usr/bin/env python3
"""
DEAD WEIGHT - Layered Industrial Street-Fighting & Cassette UI SFX Generator.
Generates 30 mono 16-bit 44.1 kHz PCM WAV cues + .wav.import (compress/mode=0),
optional incoming_downloads/raw_foley/ fusion, sfx_waveform_proof.png, and sfx_audition.html.
Dependencies: Python 3.10+ stdlib and Pillow (zero numpy/pydub/audioop).
"""

import argparse
import array
import base64
import hashlib
import io
import json
import math
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

DEFAULT_SR = 44100
LEAD_GATE_MS = 40.0
SILENCE_MEASURE_DB = -40.0
TRIM_LEAD_DB = -46.0
TRIM_TAIL_DB = -56.0
AUDIO_EXTS = {".wav", ".m4a", ".aac", ".mp3", ".ogg", ".opus", ".flac", ".webm"}

FOLEY_KEYWORDS = [
    (("chain", "fence", "cage", "rattle"), ("wall_splat", "parry_reversal")),
    (("bell", "ring", "gong"), ("match_bell",)),
    (("shatter", "glass", "crack", "break"), ("guard_break",)),
    (("slap", "punch", "hit", "knuckle", "meat", "leather", "couch", "denim"), ("hit_light", "hit_mid", "hit_heavy", "hit_counter")),
    (("block", "thud", "brace", "forearm"), ("block_light", "block_heavy")),
    (("slam", "door", "drop", "boom", "stomp"), ("body_slam", "ko_drop")),
    (("grab", "cloth", "collar", "jacket", "tug"), ("clinch_grab", "throw_tech")),
    (("scuff", "shoe", "scrape", "gravel", "slide"), ("backdash_scuff",)),
    (("crowd", "shout", "shove", "roar"), ("crowd_shove",)),
    (("tape", "cassette", "deck", "eject", "insert"), ("tape_insert", "tape_eject")),
    (("click", "switch", "button", "latch", "tap"), ("ui_tap", "ui_confirm", "ui_back")),
]


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def lin_to_db(val: float) -> float:
    return 20.0 * math.log10(max(1e-9, abs(val)))


def make_buf(ms: float, sr: int) -> List[float]:
    return [0.0] * max(1, int(round(sr * ms / 1000.0)))


def mix_into(dst: List[float], src: List[float], start_ms: float = 0.0, gain: float = 1.0, sr: int = DEFAULT_SR) -> None:
    if not src:
        return
    offset = max(0, int(round(sr * start_ms / 1000.0)))
    if offset + len(src) > len(dst):
        dst.extend([0.0] * (offset + len(src) - len(dst)))
    for i, s in enumerate(src):
        dst[offset + i] += s * gain


def soft_clip(buf: List[float], drive: float = 2.0, asym: float = 0.0) -> List[float]:
    if drive <= 0.0:
        return buf
    bias = math.tanh(drive * asym) if asym != 0.0 else 0.0
    norm = math.tanh(drive) if drive > 0.5 else 1.0
    return [(math.tanh(drive * (x + asym)) - bias) / max(1e-6, norm) for x in buf]


def biquad_filter(buf: List[float], sr: int, mode: str, cutoff_hz: float, q: float = 0.707) -> List[float]:
    if not buf:
        return []
    fc = clamp(cutoff_hz, 20.0, sr * 0.45)
    qv = clamp(q, 0.25, 18.0)
    w0 = 2.0 * math.pi * fc / sr
    cos_w0, sin_w0 = math.cos(w0), math.sin(w0)
    alpha = sin_w0 / (2.0 * qv)
    if mode == "lowpass":
        b0, b1, b2 = (1.0 - cos_w0) * 0.5, 1.0 - cos_w0, (1.0 - cos_w0) * 0.5
    elif mode == "highpass":
        b0, b1, b2 = (1.0 + cos_w0) * 0.5, -(1.0 + cos_w0), (1.0 + cos_w0) * 0.5
    else:
        b0, b1, b2 = alpha, 0.0, -alpha
    a0, a1, a2 = 1.0 + alpha, -2.0 * cos_w0, 1.0 - alpha
    nb0, nb1, nb2, na1, na2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    out = [0.0] * len(buf)
    x1 = x2 = y1 = y2 = 0.0
    for i, x0 in enumerate(buf):
        y0 = nb0 * x0 + nb1 * x1 + nb2 * x2 - na1 * y1 - na2 * y2
        out[i] = y0
        x2, x1, y2, y1 = x1, x0, y1, y0
    return out


def svf_bandpass_sweep(buf: List[float], sr: int, f_start: float, f_end: float, q: float = 1.2) -> List[float]:
    n = len(buf)
    out = [0.0] * n
    lp = bp = 0.0
    damp = 1.0 / clamp(q, 0.5, 10.0)
    denom = float(max(1, n - 1))
    for i, x in enumerate(buf):
        fc = clamp(f_start + (f_end - f_start) * (i / denom), 40.0, sr * 0.22)
        f = 2.0 * math.sin(math.pi * fc / sr)
        hp = x - lp - damp * bp
        bp += f * hp
        lp += f * bp
        out[i] = bp
    return out


def apply_concrete_slapback(buf: List[float], sr: int, taps_ms: List[Tuple[float, float]], lp_hz: float = 2800.0) -> List[float]:
    if not taps_ms:
        return buf
    max_d = max(int(round(sr * d / 1000.0)) for d, _ in taps_ms)
    wet = biquad_filter(buf, sr, "lowpass", lp_hz, q=0.7)
    out = list(buf) + [0.0] * max_d
    for d_ms, g in taps_ms:
        di = int(round(sr * d_ms / 1000.0))
        for i, s in enumerate(wet):
            out[i + di] += s * g
    return out


def gen_noise(ms: float, sr: int, rng: random.Random) -> List[float]:
    return [rng.uniform(-1.0, 1.0) for _ in range(max(1, int(round(sr * ms / 1000.0))))]


def apply_ar_env(buf: List[float], sr: int, attack_ms: float = 1.0, decay_exp: float = 4.5) -> List[float]:
    n = len(buf)
    atk_n = max(1, int(round(sr * attack_ms / 1000.0)))
    fade_n = max(1, int(round(sr * 0.004)))
    out = [0.0] * n
    for i, x in enumerate(buf):
        env = (i / float(atk_n)) if i < atk_n else math.exp(-decay_exp * (i - atk_n) / float(max(1, n - atk_n)))
        if i >= n - fade_n:
            env *= 0.5 * (1.0 + math.cos(math.pi * (i - (n - fade_n)) / float(fade_n)))
        out[i] = x * env
    return out


def gen_pitch_sweep(ms: float, sr: int, f_start: float, f_end: float, decay_exp: float = 4.0, shape: str = "sine") -> List[float]:
    n = max(1, int(round(sr * ms / 1000.0)))
    out = [0.0] * n
    phase = 0.0
    denom = float(max(1, n - 1))
    for i in range(n):
        f = f_end + (f_start - f_end) * math.exp(-6.5 * (i / denom))
        phase += 2.0 * math.pi * f / sr
        out[i] = (2.0 / math.pi) * math.asin(math.sin(phase)) if shape == "tri" else math.sin(phase)
    return apply_ar_env(out, sr, 0.8, decay_exp)


def gen_metal_partials(ms: float, sr: int, base_hz: float, ratios: List[Tuple[float, float, float]], fm_index: float = 0.35) -> List[float]:
    n = max(1, int(round(sr * ms / 1000.0)))
    out = [0.0] * n
    mod_p = 0.0
    phases = [0.0] * len(ratios)
    denom = float(max(1, n - 1))
    for i in range(n):
        t = i / denom
        mod_p += 2.0 * math.pi * (base_hz * 1.4142) / sr
        fm = math.sin(mod_p) * fm_index * math.exp(-9.0 * t)
        acc = 0.0
        for ri, (r, a, d) in enumerate(ratios):
            phases[ri] += 2.0 * math.pi * (base_hz * r) / sr
            acc += math.sin(phases[ri] + fm * r * 0.3) * a * math.exp(-d * t)
        out[i] = acc
    return apply_ar_env(out, sr, 0.5, 0.05)


def trim_and_master(buf: List[float], sr: int, target_db: float = -1.0) -> List[float]:
    mean = sum(buf) / float(max(1, len(buf)))
    buf = [x - mean for x in buf]
    peak = max((abs(x) for x in buf), default=0.0)
    if peak < 1e-7:
        return buf
    lt, tt = peak * db_to_lin(TRIM_LEAD_DB), peak * db_to_lin(TRIM_TAIL_DB)
    s_i = next((i for i, x in enumerate(buf) if abs(x) >= lt), 0)
    e_i = len(buf) - 1
    for i in range(len(buf) - 1, -1, -1):
        if abs(buf[i]) >= tt:
            e_i = i
            break
    trimmed = buf[max(0, s_i - int(sr * 0.0015)) : min(len(buf), e_i + int(sr * 0.01) + 1)]
    if len(trimmed) < int(sr * 0.022):
        trimmed.extend([0.0] * (int(sr * 0.022) - len(trimmed)))
    gain = db_to_lin(target_db) / max(1e-8, max(abs(x) for x in trimmed))
    return [clamp(x * gain, -0.9999, 0.9999) for x in trimmed]


def measure_audio(buf: List[float], sr: int) -> dict:
    peak = max((abs(x) for x in buf), default=0.0)
    rms = math.sqrt(sum(x * x for x in buf) / float(max(1, len(buf))))
    gate = db_to_lin(SILENCE_MEASURE_DB)
    lead_i = next((i for i, x in enumerate(buf) if abs(x) >= gate), len(buf))
    return {
        "duration_ms": round(len(buf) * 1000.0 / sr, 1),
        "peak_dbfs": round(lin_to_db(peak), 2),
        "rms_dbfs": round(lin_to_db(rms), 2),
        "leading_silence_ms": round(lead_i * 1000.0 / sr, 2),
    }


def buf_to_wav_bytes(buf: List[float], sr: int) -> bytes:
    samples = array.array("h", (int(round(clamp(x, -1.0, 1.0) * 32767.0)) for x in buf))
    if sys.byteorder == "big":
        samples.byteswap()
    bio = io.BytesIO()
    with wave.open(bio, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())
    return bio.getvalue()


def resample_linear(buf: List[float], src_sr: int, dst_sr: int, pitch_ratio: float = 1.0) -> List[float]:
    step = (src_sr / float(dst_sr)) * pitch_ratio
    out_len = max(1, int(round(len(buf) / max(1e-6, step))))
    max_i = len(buf) - 1
    out = [0.0] * out_len
    for i in range(out_len):
        pos = i * step
        idx = int(pos)
        out[i] = buf[max_i] if idx >= max_i else buf[idx] * (1.0 - (pos - idx)) + buf[idx + 1] * (pos - idx)
    return out


def load_foley_bank(foley_dir: Path, sr: int) -> Dict[str, dict]:
    bank: Dict[str, dict] = {}
    if not foley_dir.is_dir():
        return bank
    ffmpeg_bin = shutil.which("ffmpeg")
    for path in sorted(p for p in foley_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS):
        try:
            with tempfile.TemporaryDirectory() as td:
                wav_p = path
                if path.suffix.lower() != ".wav":
                    if not ffmpeg_bin:
                        continue
                    wav_p = Path(td) / f"{path.stem}.wav"
                    subprocess.run([ffmpeg_bin, "-y", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-sample_fmt", "s16", str(wav_p)], check=True)
                with wave.open(str(wav_p), "rb") as wf:
                    ch, sw, s_sr, nf = wf.getnchannels(), wf.getsampwidth(), wf.getframerate(), wf.getnframes()
                    raw = wf.readframes(nf)
                if sw != 2 or ch <= 0:
                    continue
                mono = [struct.unpack_from("<h", raw, i * ch * 2)[0] / 32768.0 for i in range(nf)]
                if s_sr != sr:
                    mono = resample_linear(mono, s_sr, sr)
                cleaned = biquad_filter(mono, sr, "highpass", 80.0)
                bank[path.stem.lower()] = {"name": path.name, "md5": hashlib.md5(path.read_bytes()).hexdigest()[:12], "samples": trim_and_master(cleaned[: int(sr * 0.65)], sr, -1.0)}
        except Exception:
            pass
    return bank


def match_foley(cue_id: str, bank: Dict[str, dict]) -> Optional[dict]:
    base = cue_id.lower()
    for stem, entry in bank.items():
        if stem == base or base.startswith(stem):
            return entry
    for kws, targets in FOLEY_KEYWORDS:
        if any(base.startswith(t) for t in targets):
            for stem, entry in bank.items():
                if any(kw in stem for kw in kws):
                    return entry
    return None


def fuse_foley(dsp: List[float], foley: Optional[dict], sr: int, blend: float = 0.4, pitch: float = 1.0) -> List[float]:
    if not foley:
        return dsp
    fb = resample_linear(foley["samples"], sr, sr, pitch)
    out = list(dsp)
    for i in range(min(len(out), len(fb))):
        out[i] = out[i] * (1.0 - blend * 0.45) + fb[i] * blend
    return out


def _hit(sr, rng, tier, pm, foley):
    cfg = {"light": (12, 2900, 290, 1.9, 145, 54, 68), "mid": (15, 2400, 225, 2.7, 155, 42, 96), "heavy": (18, 1950, 180, 3.8, 168, 33, 145)}[tier]
    out = make_buf(cfg[6] + 40, sr)
    mix_into(out, apply_ar_env(biquad_filter(gen_noise(cfg[0], sr, rng), sr, "bandpass", cfg[1] * pm, 1.15), sr, 0.4, 9.0), 0, 0.95, sr)
    mix_into(out, soft_clip(gen_pitch_sweep(68, sr, cfg[2] * 1.45 * pm, cfg[2] * 0.42, 6.0, "tri"), cfg[3], 0.18), 1, 0.9, sr)
    mix_into(out, gen_pitch_sweep(cfg[6], sr, cfg[4] * pm, cfg[5], 3.6), 0, 0.9, sr)
    out = fuse_foley(out, foley, sr, 0.4, pm)
    return soft_clip(apply_concrete_slapback(out, sr, [(22.0, 0.18), (48.0, 0.09)], 2600.0), 1.8, 0.06)


def build_cue_specs():
    return [
        {"id": "whiff_light", "cat": "STRIKES", "db": -3.5, "fn": lambda sr, r, f: apply_ar_env(svf_bandpass_sweep(gen_noise(135, sr, r), sr, 2100, 680, 2.0), sr, 18, 4.2)},
        {"id": "whiff_heavy", "cat": "STRIKES", "db": -2.5, "fn": lambda sr, r, f: apply_ar_env(svf_bandpass_sweep(gen_noise(220, sr, r), sr, 980, 260, 1.8), sr, 26, 4.0)},
        {"id": "hit_light_1", "cat": "STRIKES", "db": -1.5, "fn": lambda sr, r, f: _hit(sr, r, "light", 0.95, f)},
        {"id": "hit_light_2", "cat": "STRIKES", "db": -1.5, "fn": lambda sr, r, f: _hit(sr, r, "light", 1.00, f)},
        {"id": "hit_light_3", "cat": "STRIKES", "db": -1.5, "fn": lambda sr, r, f: _hit(sr, r, "light", 1.07, f)},
        {"id": "hit_mid_1", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: _hit(sr, r, "mid", 0.94, f)},
        {"id": "hit_mid_2", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: _hit(sr, r, "mid", 1.00, f)},
        {"id": "hit_mid_3", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: _hit(sr, r, "mid", 1.06, f)},
        {"id": "hit_heavy_1", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: _hit(sr, r, "heavy", 0.93, f)},
        {"id": "hit_heavy_2", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: _hit(sr, r, "heavy", 1.00, f)},
        {"id": "hit_heavy_3", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: _hit(sr, r, "heavy", 1.05, f)},
        {"id": "hit_counter", "cat": "STRIKES", "db": -1.0, "fn": lambda sr, r, f: soft_clip(_hit(sr, r, "heavy", 0.96, f), 2.2, 0.1)},
        {"id": "block_light", "cat": "GUARD", "db": -2.0, "fn": lambda sr, r, f: fuse_foley(soft_clip(gen_pitch_sweep(88, sr, 220, 74, 5.0, "tri"), 2.2), f, sr, 0.3)},
        {"id": "block_heavy", "cat": "GUARD", "db": -1.2, "fn": lambda sr, r, f: fuse_foley(soft_clip(gen_pitch_sweep(140, sr, 185, 48, 4.5, "tri"), 2.6), f, sr, 0.3)},
        {"id": "guard_break", "cat": "GUARD", "db": -1.0, "fn": lambda sr, r, f: apply_concrete_slapback(soft_clip(gen_metal_partials(320, sr, 2400, [(1.0,0.7,6.0),(1.73,0.5,8.0),(2.68,0.3,10.0)], 0.7), 2.3), sr, [(26,0.22)])},
        {"id": "parry_reversal", "cat": "GUARD", "db": -1.2, "fn": lambda sr, r, f: apply_concrete_slapback(gen_metal_partials(260, sr, 1080, [(1.0,0.85,4.2),(2.76,0.55,6.0),(5.4,0.35,9.0)], 0.55), sr, [(24,0.18)])},
        {"id": "backdash_scuff", "cat": "GUARD", "db": -3.5, "fn": lambda sr, r, f: apply_ar_env(svf_bandpass_sweep(gen_noise(150, sr, r), sr, 1200, 2600, 2.0), sr, 3, 4.8)},
        {"id": "clinch_grab", "cat": "PHYSICAL", "db": -2.0, "fn": lambda sr, r, f: apply_ar_env(svf_bandpass_sweep(gen_noise(140, sr, r), sr, 500, 1400, 1.3), sr, 3, 5.2)},
        {"id": "throw_tech", "cat": "PHYSICAL", "db": -1.5, "fn": lambda sr, r, f: soft_clip(gen_pitch_sweep(140, sr, 260, 72, 5.5, "tri"), 2.0)},
        {"id": "body_slam", "cat": "PHYSICAL", "db": -1.0, "fn": lambda sr, r, f: apply_concrete_slapback(soft_clip(gen_pitch_sweep(280, sr, 148, 27, 2.7), 2.6, 0.14), sr, [(25,0.26),(55,0.14)], 1800)},
        {"id": "wall_splat", "cat": "PHYSICAL", "db": -1.0, "fn": lambda sr, r, f: apply_concrete_slapback(soft_clip(gen_metal_partials(320, sr, 640, [(1.0,0.8,5.0),(2.76,0.5,7.0),(5.4,0.3,10.0)], 0.65), 2.4), sr, [(22,0.24),(48,0.14)], 3200)},
        {"id": "crowd_shove", "cat": "PHYSICAL", "db": -1.2, "fn": lambda sr, r, f: apply_ar_env(biquad_filter(gen_noise(260, sr, r), sr, "bandpass", 680, 0.9), sr, 14, 3.2)},
        {"id": "ko_drop", "cat": "PHYSICAL", "db": -1.0, "fn": lambda sr, r, f: apply_concrete_slapback(soft_clip(gen_pitch_sweep(460, sr, 160, 23, 2.1), 2.3, 0.1), sr, [(34,0.28),(74,0.18)], 1500)},
        {"id": "ui_tap", "cat": "UI", "db": -4.0, "fn": lambda sr, r, f: soft_clip(gen_pitch_sweep(30, sr, 1850, 620, 11.0, "tri"), 1.5)},
        {"id": "ui_confirm", "cat": "UI", "db": -2.5, "fn": lambda sr, r, f: soft_clip(gen_pitch_sweep(95, sr, 320, 92, 6.5, "tri"), 2.2)},
        {"id": "ui_back", "cat": "UI", "db": -3.5, "fn": lambda sr, r, f: gen_pitch_sweep(55, sr, 1320, 410, 8.5)},
        {"id": "ui_error", "cat": "UI", "db": -3.0, "fn": lambda sr, r, f: soft_clip(biquad_filter(gen_pitch_sweep(150, sr, 190, 124, 2.5, "tri"), sr, "lowpass", 560), 2.5)},
        {"id": "tape_insert", "cat": "UI", "db": -2.5, "fn": lambda sr, r, f: soft_clip(gen_pitch_sweep(140, sr, 340, 80, 7.0, "tri"), 2.0)},
        {"id": "tape_eject", "cat": "UI", "db": -2.5, "fn": lambda sr, r, f: gen_metal_partials(120, sr, 1480, [(1.0,0.75,10.0),(2.8,0.45,13.0)], 0.45)},
        {"id": "match_bell", "cat": "UI", "db": -1.2, "fn": lambda sr, r, f: apply_concrete_slapback(gen_metal_partials(820, sr, 840, [(1.0,0.9,2.3),(2.0,0.42,3.4),(2.76,0.55,3.8),(4.07,0.34,5.6)], 0.32), sr, [(38,0.16)])},
    ]


def write_wav_import(wav_path: Path, sr: int):
    content = f"""[remap]

importer="wav"
type="AudioStreamWAV"

[deps]

source_file="res://{wav_path.as_posix().lstrip('./')}"

[params]

force/8_bit=false
force/mono=false
force/max_rate=false
force/max_rate_hz={sr}
edit/trim=false
edit/normalize=false
edit/loop_mode=0
edit/loop_begin=0
edit/loop_end=-1
compress/mode=0
"""
    Path(str(wav_path) + ".import").write_text(content, encoding="utf-8", newline="\n")


def build_waveform_proof(entries, waveforms, sr, out_path: Path):
    cols, cell_w, cell_h, pad, hdr_h = 3, 420, 82, 14, 48
    rows = int(math.ceil(len(entries) / float(cols)))
    img = Image.new("RGBA", (pad + cols * (cell_w + pad), hdr_h + pad + rows * (cell_h + 10) + 10), (18, 20, 25, 255))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([0, 0, img.width, hdr_h], fill=(11, 13, 17, 255))
    draw.text((pad, 16), f"DEAD WEIGHT | CUSTOM DSP SFX PROOF ({len(entries)} WAVs) | RED = 40ms LEAD GATE", fill=(235, 228, 212, 255))
    for i, meta in enumerate(entries):
        x0, y0 = pad + (i % cols) * (cell_w + pad), hdr_h + pad + (i // cols) * (cell_h + 10)
        draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], fill=(26, 29, 36, 255), outline=(52, 58, 69, 255))
        draw.text((x0 + 10, y0 + 6), f"{meta['cue']} ({meta['duration_ms']:.0f}ms, lead {meta['leading_silence_ms']:.1f}ms)", fill=(235, 228, 212, 255))
        wx0, wy0, wx1, wy1 = x0 + 10, y0 + 24, x0 + cell_w - 10, y0 + cell_h - 8
        ww, mid_y = wx1 - wx0, (wy0 + wy1) * 0.5
        buf = waveforms[meta["cue"]]
        plot_ms = max(80.0, meta["duration_ms"])
        plot_n = int(sr * plot_ms / 1000.0)
        for px in range(ww):
            a, b = int(px * plot_n / ww), min(len(buf), int((px + 1) * plot_n / ww))
            if a < len(buf) and b > a:
                draw.line([(wx0 + px, int(mid_y - max(buf[a:b]) * 22)), (wx0 + px, int(mid_y - min(buf[a:b]) * 22))], fill=(224, 93, 68, 255))
        gx = wx0 + int(ww * (LEAD_GATE_MS / plot_ms))
        draw.line([(gx, wy0), (gx, wy1)], fill=(255, 56, 86, 230), width=2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def build_audition_html(entries, wav_bytes_map, out_path: Path):
    b64 = {k: base64.b64encode(v).decode("ascii") for k, v in wav_bytes_map.items()}
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>DEAD WEIGHT SFX Audition</title>
<style>body{{background:#121419;color:#ebe4d4;font-family:monospace;padding:18px;}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px;}}button{{background:#1a1d24;color:#ebe4d4;border:1px solid #343a45;padding:10px;text-align:left;cursor:pointer;font:inherit;}}button:hover{{border-color:#e8b96b;}}</style></head>
<body><h2>DEAD WEIGHT — Custom SFX Soundboard ({len(entries)} WAVs)</h2><div class="grid" id="g"></div>
<script>
const M={json.dumps(entries)};const W={json.dumps(b64)};let ctx=null;const C=new Map();
async function play(id){{if(!ctx)ctx=new(window.AudioContext||window.webkitAudioContext)();if(ctx.state==="suspended")ctx.resume();
if(!C.has(id)){{const bin=atob(W[id]);const u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);C.set(id,await ctx.decodeAudioData(u.buffer));}}
const s=ctx.createBufferSource();s.buffer=C.get(id);s.connect(ctx.destination);s.start();}}
const g=document.getElementById("g");M.forEach(m=>{{const b=document.createElement("button");b.innerHTML=`<b>${{m.cue}}</b><br><small>${{m.category}} • ${{m.duration_ms}}ms • lead ${{m.leading_silence_ms}}ms</small>`;b.onclick=()=>play(m.cue);g.appendChild(b);}});
</script></body></html>"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8", newline="\n")


def main() -> int:
    p = argparse.ArgumentParser(description="DEAD WEIGHT custom layered DSP SFX generator")
    p.add_argument("--out", default="assets/audio/sfx")
    p.add_argument("--foley", default="incoming_downloads/raw_foley")
    p.add_argument("--journal", default="tools/journals/sfx_journal.json")
    p.add_argument("--catalog", default="tools/asset_catalog")
    p.add_argument("--sr", type=int, default=DEFAULT_SR)
    p.add_argument("--seed", type=int, default=20261224)
    args = p.parse_args()

    out_dir, catalog_dir, journal_path = Path(args.out), Path(args.catalog), Path(args.journal)
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog_dir.mkdir(parents=True, exist_ok=True)
    journal_path.parent.mkdir(parents=True, exist_ok=True)

    foley_bank = load_foley_bank(Path(args.foley), args.sr)
    entries, waveforms, wav_map = [], {}, {}
    for i, spec in enumerate(build_cue_specs()):
        cue_id = spec["id"]
        foley = match_foley(cue_id, foley_bank)
        mastered = trim_and_master(spec["fn"](args.sr, random.Random(args.seed + i * 7919), foley), args.sr, spec["db"])
        stats = measure_audio(mastered, args.sr)
        if stats["leading_silence_ms"] > LEAD_GATE_MS:
            raise RuntimeError(f"{cue_id}: leading silence {stats['leading_silence_ms']}ms > {LEAD_GATE_MS}ms")
        wb = buf_to_wav_bytes(mastered, args.sr)
        wp = out_dir / f"{cue_id}.wav"
        wp.write_bytes(wb)
        write_wav_import(wp, args.sr)
        waveforms[cue_id], wav_map[cue_id] = mastered, wb
        entries.append({"cue": cue_id, "category": spec["cat"], "file": wp.as_posix(), "md5": hashlib.md5(wb).hexdigest(), "bytes": len(wb), **stats, "foley_source": foley["name"] if foley else "", "license": "Original DEAD WEIGHT DSP/Foley (Project Owned)"})

    journal_path.write_text(json.dumps({"schema_version": 1, "generated_by": "tools/build_sfx.py", "total_cues": len(entries), "cues": entries}, indent=2), encoding="utf-8")
    build_waveform_proof(entries, waveforms, args.sr, catalog_dir / "sfx_waveform_proof.png")
    build_audition_html(entries, wav_map, catalog_dir / "sfx_audition.html")
    print(f"[DW-SFX] Built {len(entries)} WAVs + proofs cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
