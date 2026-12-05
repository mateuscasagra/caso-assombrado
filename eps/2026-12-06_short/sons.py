# -*- coding: utf-8 -*-
"""SOM do Short "Sua mãe subiu" (2026-12-06). Estilo do Short 2026-12-05.

SONS = {cena: dict(sfx=[...], music_off=True)}   (cena = a mesma chave de falas.FALAS)
  "nome@0.3" | "nome@w:palavra+0.2" | "nome@w:a~w:b" | "nome@end-0.9" | "nome@pause+0.2~end"
Extras deste episódio (sem mexer no motor.py):
  MUSICA_CORTE  corte de música DENTRO da cena (de uma deixa até outra)
  FILTRO_FONE   vozes com filtro de telefone em certas cenas (porteiro = interfone/telefone; mãe = áudio de WhatsApp)
OBS: o motor._bp devolve zero com os parâmetros usados, por isso os efeitos daqui usam _fbp (FFT).
"""
import os
import wave

import motor
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401

SONS = {
    # toque seco de interfone no quadro 1 (corta ao atender), vibração do fone; geladeira e música só depois de "subiu"
    0: dict(sfx=["interfone@0.0", "atende@0.62", "vibe@0.7", "geladeira@w:subiu+0.2~end"]),
    # porteiro com filtro de interfone; áudio da mãe com buzina de carro ao fundo; silêncio de 0,5 s e só a geladeira
    1: dict(sfx=["geladeira@0.0~w:ninguém+0.1", "buzina@w:marginal+0.1", "geladeira@w:ninguém+0.55~end"]),
    # toque de celular curto (corta no atender); música cortada em "fora do ar desde as nove"
    2: dict(sfx=["toque@0.4~w:Alô-0.25", "atende@w:Alô-0.25", "geladeira@w:Alô~end"]),
    # clique grave de linha aberta e o chinelo no corredor; sem música
    3: dict(sfx=["linha@w:onde+0.35", "chinelo@w:onde+0.9~end"], music_off=True),
    # o chinelo anda até a frase acabar e PARA; silêncio e só o coração
    4: dict(sfx=["chinelo@0.0~w:acesa+0.3", "heartbeat@pause+0.15~end"], music_off=True),
    # silêncio de 0,5 s, porta rangendo devagar, mãe "Filha?" fatiada; sting grave no "pra ninguém"
    5: dict(sfx=["creak@0.45", "sting@w:pra", "boom@w:pra", "heartbeat@w:ninguém+0.3~end"], music_off=True),
    # celular cai; pausa; "plim" de áudio novo no silêncio final; música corta antes
    6: dict(sfx=["queda@0.1", "plim@end-0.75"]),
}

MUSICA_CORTE = {
    0: [(0.0, "w:subiu+0.1")],            # a trilha só entra depois do "subiu"
    2: [("w:fora", "end")],               # corta em "fora do ar desde as nove"
    6: [("end-1.4", "end")],              # silêncio para o "plim"
}

# filtro de telefone: porteiro (E) em 0..2, mãe (M) com chiado de áudio de WhatsApp em 1 e 5
FILTRO_FONE = {"E": {0, 1, 2}, "M": {1, 5}}


# ------------------------------------------------------------------ utilidades
def _fbp(x, lo, hi):
    x = np.asarray(x, np.float32)
    if len(x) < 4:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo > 0:
        m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)


def _t(dur):
    return np.arange(int(max(dur, 0.05) * SR)) / SR


def _cola(out, sig, s):
    i = int(s * SR)
    e = min(len(out), i + len(sig))
    if e > i >= 0:
        out[i:e] += sig[: e - i]


# ------------------------------------------------------------------ efeitos novos
def s_geladeira(dur=3.0):
    """zumbido grave de geladeira (tonal, sem chiado)"""
    t = _t(dur)
    x = np.sin(2 * np.pi * 60 * t) * 0.6 + np.sin(2 * np.pi * 120 * t) * 0.3 + np.sin(2 * np.pi * 180 * t) * 0.08
    x = x * np.minimum(t / 0.3, 1) * np.minimum((t[-1] - t) / 0.15 + 0.0, 1)
    return _norm(x.astype(np.float32))


def s_interfone(dur=0.7):
    """toque seco e metálico de interfone: dois bipes curtos de campainha (BRRR-BRRR)"""
    out = np.zeros(int(0.7 * SR), np.float32)
    for s in (0.0, 0.3):
        m = int(0.22 * SR)
        tt = np.arange(m) / SR
        c = (np.sign(np.sin(2 * np.pi * 1100 * tt)) * 0.35 + np.sin(2 * np.pi * 1100 * tt) * 0.6
             + np.sin(2 * np.pi * 2210 * tt) * 0.3) * np.maximum(0, np.sin(2 * np.pi * 22 * tt) + 0.6)
        c *= np.minimum(tt / 0.004, 1) * np.minimum((tt[-1] - tt) / 0.01, 1)
        _cola(out, _fbp(c, 500, 3500).astype(np.float32), s)
    return _norm(out)


def s_atende(dur=0.3):
    """clique do fone sendo tirado do gancho / toque do dedo"""
    m = int(0.06 * SR)
    tt = np.arange(m) / SR
    return _norm((_fbp(noise(m, 110), 1200, 5000) * np.exp(-tt * 200)).astype(np.float32))


def s_toque(dur=2.0):
    """toque de celular (marimba em 4 notas, repetindo)"""
    out = np.zeros(int(max(dur, 0.3) * SR), np.float32)
    notas = (659.3, 784.0, 987.8, 784.0)
    s, k = 0.0, 0
    while s < dur:
        m = int(0.35 * SR)
        tt = np.arange(m) / SR
        f = notas[k % 4]
        c = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-tt * 30)) * np.exp(-tt * 11)
        c *= np.minimum(tt / 0.003, 1)
        _cola(out, c.astype(np.float32), s)
        s += 0.16 if k % 4 != 3 else 0.5
        k += 1
    return _norm(out)


def s_buzina(dur=0.8):
    """buzina de carro longe, abafada, com um segundo carro respondendo"""
    out = np.zeros(int(1.0 * SR), np.float32)
    for s, f, d in ((0.0, 420, 0.35), (0.5, 380, 0.25)):
        m = int(d * SR)
        tt = np.arange(m) / SR
        c = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.26 * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt))
        c *= np.minimum(tt / 0.02, 1) * np.minimum((tt[-1] - tt) / 0.04, 1)
        _cola(out, _fbp(c, 150, 1200).astype(np.float32), s)
    return _norm(out)


def s_linha(dur=0.5):
    """clique grave de linha aberta: relé 'tunc' e um zumbido curtinho de linha viva"""
    m = int(0.5 * SR)
    tt = np.arange(m) / SR
    c = np.sin(2 * np.pi * np.cumsum(170 - 90 * tt) / SR) * np.exp(-tt * 40)
    c += _fbp(noise(m, 150), 200, 1800) * np.exp(-tt * 120) * 0.5
    c += np.sin(2 * np.pi * 120 * tt) * 0.25 * np.exp(-((tt - 0.2) / 0.12) ** 2)
    return _norm(c.astype(np.float32))


def s_chinelo(dur=3.0):
    """tic-tac regular de chinelo no piso, um passo a cada 0,55 s, curto"""
    out = np.zeros(int(max(dur, 0.6) * SR), np.float32)
    s, k = 0.1, 0
    while s < dur - 0.1:
        m = int(0.07 * SR)
        tt = np.arange(m) / SR
        c = (_fbp(noise(m, 200 + k), 700, 3500) * np.exp(-tt * 90)
             + np.sin(2 * np.pi * (170 if k % 2 == 0 else 140) * tt) * np.exp(-tt * 70) * 0.6).astype(np.float32)
        _cola(out, c, s)
        s += 0.55
        k += 1
    return _norm(out)


SFX_EXTRA = dict(geladeira=s_geladeira, interfone=s_interfone, atende=s_atende, toque=s_toque, buzina=s_buzina,
                 linha=s_linha, chinelo=s_chinelo)
GAIN_EXTRA = dict(geladeira=0.1, interfone=0.16, atende=0.2, toque=0.14, buzina=0.09, linha=0.2, chinelo=0.11,
                  # efeitos prontos do motor com ganho menor neste episódio
                  vibe=0.095, heartbeat=0.078, boom=0.06, queda=0.2, plim=0.2, creak=0.2, sting=0.1)


# ------------------------------------------------------------------ invólucro do build_audio: filtro de telefone + cortes de música
def _fone(data):
    x = _fbp(data, 320, 3300)
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.6)
    r0 = np.sqrt(np.mean(np.asarray(data, np.float64) ** 2)) + 1e-9
    return (x * r0 / (np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-9)).astype(np.float32)


def _abs(sh, deixa):
    return sh["start"] + (float(deixa) if isinstance(deixa, (int, float)) else motor.cue(sh, deixa))


_build_audio_motor = motor.build_audio


def _build_audio(total):
    originais = {}
    for sh in motor.SHOTS:
        if any(sh.get("cena") in cenas for cenas in FILTRO_FONE.values()):
            originais[sh["i"]] = sh["vo"]
            sh["vo"] = [(off, vk, _fone(d) if sh.get("cena") in FILTRO_FONE.get(vk, ()) else d) for off, vk, d in sh["vo"]]
    try:
        _build_audio_motor(total)
    finally:
        for sh in motor.SHOTS:
            if sh["i"] in originais:
                sh["vo"] = originais[sh["i"]]
    if not MUSICA_CORTE:
        return
    path = os.path.join(motor.BUILD, "music.wav")
    with wave.open(path) as w:
        p = w.getparams()
        m = np.frombuffer(w.readframes(p.nframes), np.int16).astype(np.float32)
    g = np.ones(len(m), np.float32)
    for sh in motor.SHOTS:
        for a, b in MUSICA_CORTE.get(sh.get("cena"), []):
            i, e = int(_abs(sh, a) * SR), int(_abs(sh, b) * SR)
            g[max(0, i):max(0, min(len(g), e))] = 0.0
    k = int(0.12 * SR)
    g = np.convolve(g, np.ones(k, np.float32) / k, "same").astype(np.float32)
    with wave.open(path, "wb") as w:
        w.setparams(p)
        w.writeframes(np.clip(m * g, -32767, 32767).astype(np.int16).tobytes())


motor.build_audio = _build_audio

_checar_motor = motor.checar_deixas


def _checar_deixas():
    erros = _checar_motor()
    for sh in motor.SHOTS:
        for par in MUSICA_CORTE.get(sh.get("cena"), []):
            for d in par:
                try:
                    _abs(sh, d)
                except (ValueError, IndexError):
                    erros.append(f"cena {sh.get('cena')} (sons.py MUSICA_CORTE): a deixa '{d}' não existe")
    return erros


motor.checar_deixas = _checar_deixas
