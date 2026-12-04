# -*- coding: utf-8 -*-
"""Remix do áudio do piloto SEM re-renderizar o vídeo (usa build/video.mp4).

Regras de mixagem (narração sempre na frente):
  * ganhos dos efeitos bem menores que no 1º corte
  * efeitos abaixam ~14 dB automaticamente enquanto a narração fala (envelope da voz, ataque 30 ms / soltura 350 ms)
  * pico dos efeitos limitado a 45% do pico da narração; trilha também abaixa sob a voz
Uso: python audio_mix.py
"""
import os
import subprocess
import wave

import numpy as np

import piloto as P

SR = P.SR
GAIN = dict(whoosh=0.28, boom=0.38, sting=0.16, heartbeat=0.30, thunder=0.30, rumble=0.28, rain=0.18, stamp=0.35, chapter=0.22)
DUCK_DB = -14.0
SFX_PEAK_REL = 0.45


def envelope(x, attack=0.03, release=0.35):
    """envelope RMS suavizado (média móvel via cumsum, O(n)) com soltura mais lenta"""
    a = np.abs(x).astype(np.float64)
    def mavg(v, sec):
        k = max(1, int(sec * SR))
        c = np.concatenate([[0.0], np.cumsum(v)])
        idx = np.arange(len(v))
        lo = np.clip(idx - k // 2, 0, len(v))
        hi = np.clip(idx + k // 2, 0, len(v))
        return (c[hi] - c[lo]) / np.maximum(hi - lo, 1)
    fast = mavg(a, attack)
    return np.maximum(fast, mavg(fast, release))


def build(total):
    n = int(total * SR) + SR
    narr = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)

    def put(arr, sig, t, g):
        i = int(t * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        e = min(len(arr), i + len(sig))
        if e > i:
            arr[i:e] += sig[: e - i] * g
    wh = [P.sfx_whoosh(s) for s in range(4)]
    for sh in P.SHOTS:
        if sh["vo"] is not None:
            put(narr, sh["vo"], sh["start"] + P.LEAD, 1.0)
        if sh.get("fx", {}).get("rain"):
            put(fx, P.rain_loop(int(sh["dur"] * SR)), sh["start"], GAIN["rain"] * sh["fx"]["rain"])
        for s in sh.get("sfx", []):
            name, _, at = s.partition("@")
            t0 = sh["start"] + (float(at) if at else 0.0)
            if name == "whoosh":
                put(fx, wh[sh["i"] % 4], t0 - 0.25, GAIN["whoosh"])
            elif name == "boom":
                put(fx, P.sfx_boom(), t0 + (0.1 if sh.get("title") else 0.0), GAIN["boom"])
            elif name == "sting":
                put(fx, P.sfx_sting(), t0, GAIN["sting"])
            elif name == "heartbeat":
                put(fx, P.sfx_heartbeat(sh["dur"]), t0, GAIN["heartbeat"])
            elif name == "thunder":
                put(fx, P.sfx_thunder(int(t0 * 10)), t0, GAIN["thunder"])
            elif name == "rumble":
                put(fx, P.sfx_rumble(sh["dur"]), t0, GAIN["rumble"])
        if sh.get("stamp"):
            wi = next((j for j, w in enumerate(sh["words"]) if w[2].lower().startswith("encerrado")), len(sh["words"]) - 1)
            put(fx, P.sfx_boom(), sh["start"] + P.LEAD + sh["words"][wi - 1][0], GAIN["stamp"])
        if sh.get("chapter"):
            put(fx, wh[(sh["i"] + 1) % 4], sh["start"] - 0.2, GAIN["chapter"])
    fx = np.nan_to_num(fx)
    # ducking dos efeitos pela voz
    env = envelope(narr)
    talk = np.clip(env / (env.max() * 0.08 + 1e-9), 0, 1)          # 0 = silêncio, 1 = falando
    duck = 10 ** (DUCK_DB / 20)
    fx *= (1 - talk * (1 - duck)).astype(np.float32)
    # limitador suave: o volume dos efeitos (RMS curto) nunca passa de "fala média - 6 dB"
    win = SR // 10
    k = len(narr) // win
    rms_n = np.sqrt(np.mean(narr[: k * win].reshape(k, win) ** 2, axis=1))
    speech = np.median(rms_n[rms_n > rms_n.max() * 0.1])
    cap = speech * 10 ** (-6 / 20)
    rms_f = np.sqrt(np.mean(fx[: k * win].reshape(k, win) ** 2, axis=1)) + 1e-9
    g = np.minimum(1.0, cap / rms_f)
    g = np.minimum.reduce([g, np.roll(g, 1), np.roll(g, -1), np.roll(g, 2), np.roll(g, -2)])   # segura antes/depois
    gs = np.repeat(g, win)
    gs = np.concatenate([gs, np.full(len(fx) - len(gs), gs[-1])])
    gs = envelope(gs.astype(np.float32), 0.05, 0.05).astype(np.float32)                          # suaviza (sem cliques)
    fx *= gs
    print(f"fala média {20*np.log10(speech):.1f} dBFS; teto dos efeitos {20*np.log10(cap):.1f} dBFS; "
          f"efeitos limitados em {(g < 0.999).mean()*100:.0f}% do tempo")
    mus = P.music(total)[:n]
    if len(mus) < n:
        mus = np.pad(mus, (0, n - len(mus)))
    mus *= (1 - talk * (1 - 10 ** (-8 / 20))).astype(np.float32)
    for name, arr in (("narr", narr), ("sfx", fx), ("music", mus)):
        a = np.clip(arr[: int(total * SR)], -1, 1)
        with wave.open(os.path.join(P.BUILD, name + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((a * 32767).astype(np.int16).tobytes())
    # relatório: nível dos efeitos vs voz
    win = SR // 2
    rf = np.sqrt(np.mean(fx[: (len(fx) // win) * win].reshape(-1, win) ** 2, axis=1))
    print(f"efeito mais alto: {20*np.log10(rf.max()+1e-9):.1f} dBFS vs fala média {20*np.log10(speech):.1f} dBFS "
          f"({20*np.log10((rf.max()+1e-9)/speech):+.1f} dB)")


def main():
    total = P.plan()
    build(total)
    tmp = P.OUT[:-4] + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "video.mp4", "-i", "narr.wav", "-i", "music.wav", "-i", "sfx.wav",
                    "-filter_complex",
                    "[2:a]volume=0.8[m];[3:a]volume=1.0[f];[1:a][m][f]amix=inputs=3:duration=first:normalize=0,"
                    "aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
                    "-movflags", "+faststart", tmp], cwd=P.BUILD, check=True)
    os.replace(tmp, P.OUT)
    print("pronto:", P.OUT)


if __name__ == "__main__":
    main()
