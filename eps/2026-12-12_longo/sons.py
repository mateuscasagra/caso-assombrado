# -*- coding: utf-8 -*-
"""SOM do longo "O galo cantou depois das 3" (2026-12-12). Sem chiado de fundo; todo som e um evento ancorado numa palavra.
Efeitos novos (sintetizados aqui): galo, grama (passos umidos), pontas (passos na ponta dos pes), telhas, arrasto (cama arrastada),
vaso (vaso de barro), tramela, treme (porta tremendo + TUM), batidas (batidas na porta, crescendo), estala (vidro estalando).
A cena 8 corta a musica toda (as contagens); a trilha volta na 9.
"""
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401

SONS = {
    0: dict(sfx=["galo@0.05"]),
    1: dict(sfx=["grama@w:capim~w:baixa", "galo@w:novo-0.2", "boom@w:nome+0.1"]),
    2: dict(sfx=["bip@w:toque", "vibe@w:celular", "sting@w:era", "queda@w:larguei+0.3"]),
    3: dict(sfx=["telhas@w:andar~w:arrastei", "arrasto@w:arrastei", "telhas@w:parou+0.8~w:porta+0.4",
                 "hit@w:porta", "macaneta@w:maçaneta", "creak@w:abriu", "heartbeat@w:alguém~end"]),
    4: dict(sfx=["steps@w:corri~w:tapete", "vaso@w:barro-0.3", "jingle@w:metal", "click@w:entrou", "lock@w:girou",
                 "tramela@w:tramela", "treme@w:tremeu", "hit@w:segurou", "creak@w:fundo"]),
    5: dict(sfx=["pontas@w:ponta~w:fresta", "heartbeat@w:rosto~w:luar", "tramela@w:puxaram", "creak@w:empurrou",
                 "treme@w:alargou", "hit@w:mordi"]),
    6: dict(sfx=["passos@w:passos~w:corredor", "bate@w:aparador", "quebra@w:quebrou", "batidas@w:abre~w:virou"]),
    7: dict(sfx=["fecha@w:fechei", "lock@w:girei", "batidas@w:bater~w:forte", "heartbeat@w:sonhei~end"]),
    8: dict(sfx=["heartbeat@w:ali~end"], music_off=True),
    9: dict(sfx=["estala@w:estalou", "tramela@w:tramela", "creak@w:rangendo", "steps@w:passo~w:trás",
                 "hum@w:fio~w:entrou", "galo@w:falando+0.3", "heartbeat@w:cinco~end"]),
    10: dict(sfx=["heartbeat@w:calado~end"]),
}


def _mix(out, sig, t, g=1.0):
    i = int(t * SR)
    e = min(len(out), i + len(sig))
    if 0 <= i < e:
        out[i:e] += sig[: e - i] * g


def s_galo(dur=2.2):
    """canto de galo ao longe: nota longa subindo, quebra e queda rouca"""
    rng = np.random.default_rng(3)
    notas = [(0.00, 0.22, 560, 760), (0.28, 0.42, 740, 900), (0.76, 0.34, 640, 700), (1.14, 0.9, 700, 330)]
    out = np.zeros(int(2.3 * SR), np.float32)
    for t0, d, f0, f1 in notas:
        n = int(d * SR)
        t = np.arange(n) / SR
        f = np.linspace(f0, f1, n) * (1 + 0.012 * np.sin(2 * np.pi * 18 * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(k * ph) / k ** 0.8 for k in range(1, 8))
        x = x * (0.7 + 0.3 * np.sin(2 * np.pi * 45 * t)) + _bp(noise(n, int(t0 * 100) + 5), 800, 3000) * 0.35
        a = np.minimum(t / 0.03, 1) * np.minimum((d - t) / 0.08, 1)
        out[int(t0 * SR):int(t0 * SR) + n] += (x * a).astype(np.float32)
    return _norm(out)


def s_grama(dur=3.0):
    """passos umidos na grama alta (esmaga + fruu)"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(11)
    t = 0.1
    while t < dur - 0.4:
        m = int(0.32 * SR)
        x = _bp(noise(m, int(t * 1000)), 300, 2500) * (_env(m, 0.04, 0.09) + 0.5 * np.roll(_env(m, 0.06, 0.07), int(0.1 * SR)))
        x += _bp(noise(m, int(t * 777)), 2500, 6000) * _env(m, 0.01, 0.03) * 0.25
        _mix(out, x.astype(np.float32), t, 1.0)
        t += 0.62 + rng.random() * 0.12
    return _norm(out)


def s_pontas(dur=3.0):
    """passos leves de quem anda na ponta dos pes no assoalho"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    t = 0.1
    k = 0
    while t < dur - 0.3:
        m = int(0.1 * SR)
        tt = np.arange(m) / SR
        x = (_bp(noise(m, 40 + k), 150, 900) * 6 * np.exp(-tt * 45) + np.sin(2 * np.pi * 110 * tt) * np.exp(-tt * 40) * 0.3).astype(np.float32)
        _mix(out, x, t, 1.0 if k % 2 else 0.8)
        t += 0.75
        k += 1
    return _norm(out)


def s_telhas(dur=3.0):
    """alguem andando no telhado: tum surdo + telha estalando"""
    n = int(max(dur, 1.0) * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(21)
    t = 0.2
    while t < dur - 0.4:
        m = int(0.4 * SR)
        tt = np.arange(m) / SR
        thump = np.sin(2 * np.pi * (70 + 20 * np.exp(-tt * 20)) * tt) * np.exp(-tt * 14) + _bp(noise(m, int(t * 99)), 80, 600) * np.exp(-tt * 25) * 0.7
        tel = _bp(noise(m, int(t * 55)), 1500, 4500) * np.exp(-tt * 40) * 0.35 * (1 if rng.random() > 0.35 else 0.1)
        _mix(out, (thump + tel).astype(np.float32), t, 1.0)
        t += 0.9 + rng.random() * 0.35
    return _norm(out)


def s_arrasto(dur=1.5):
    """pe da cama arrastando no assoalho"""
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    x = _bp(noise(n, 31), 100, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * t)) + _bp(noise(n, 32), 700, 2500) * 0.15
    a = np.minimum(t / 0.1, 1) * np.minimum((1.4 - t) / 0.2, 1)
    return _norm((x * a).astype(np.float32))


def s_vaso(dur=1.0):
    """vaso de barro raspando e batendo no cimento"""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    x = _bp(noise(n, 41), 200, 1800) * np.minimum(t / 0.05, 1) * np.exp(-((t - 0.3) / 0.25) ** 2) * 0.8
    for s in (0.55, 0.7):
        m = int(0.2 * SR)
        tt = np.arange(m) / SR
        i = int(s * SR)
        x[i:i + m] += (np.sin(2 * np.pi * 320 * tt) * np.exp(-tt * 28) + _bp(noise(m, 42), 500, 3000) * np.exp(-tt * 40) * 0.4)[: n - i]
    return _norm(x.astype(np.float32))


def s_tramela(dur=1.0):
    """ferro de tramela deslizando e batendo seco"""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    x = _bp(noise(n, 51), 1200, 4500) * np.minimum(t / 0.03, 1) * np.exp(-((t - 0.25) / 0.2) ** 2) * 0.5
    i = int(0.55 * SR)
    m = n - i
    tt = np.arange(m) / SR
    x[i:] += (np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 45) * 0.7 + np.sin(2 * np.pi * 2300 * tt) * np.exp(-tt * 60) * 0.3 + _bp(noise(m, 52), 300, 3000) * np.exp(-tt * 50) * 0.5)
    return _norm(x.astype(np.float32))


def s_treme(dur=1.0):
    """porta tremendo no batente (chacoalha) + TUM"""
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    tum = np.sin(2 * np.pi * (65 + 40 * np.exp(-t * 15)) * t) * np.exp(-t * 7) + _bp(noise(n, 61), 80, 900) * np.exp(-t * 22) * 0.8
    rat = _bp(noise(n, 62), 200, 1800) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 34 * t))) * np.exp(-t * 4) * 0.4 * np.minimum(t / 0.02, 1)
    return _norm((tum + rat).astype(np.float32))


def s_batidas(dur=4.0):
    """batidas na porta com as duas maos: devagar e depois mais forte e mais rapido"""
    n = int(max(dur, 1.0) * SR)
    out = np.zeros(n, np.float32)
    t, gap = 0.1, 0.95
    while t < dur - 0.2:
        m = int(0.35 * SR)
        tt = np.arange(m) / SR
        k = 0.5 + 0.5 * min(1.0, t / max(dur, 1.0))
        x = np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 18) + _bp(noise(m, int(t * 300)), 100, 1400) * np.exp(-tt * 35) * 0.9
        _mix(out, (x * k).astype(np.float32), t, 1.0)
        t += gap
        gap = max(0.32, gap * 0.82)
    return _norm(out)


def s_estala(dur=1.0):
    """vidro da janela estalando (trinca)"""
    n = int(0.9 * SR)
    out = np.zeros(n, np.float32)
    for s, f in ((0.0, 3200), (0.12, 4100), (0.2, 2700)):
        m = int(0.25 * SR)
        tt = np.arange(m) / SR
        x = (_bp(noise(m, int(s * 100) + 71), 2000, 7000) * np.exp(-tt * 60) + np.sin(2 * np.pi * f * tt) * np.exp(-tt * 90) * 0.4).astype(np.float32)
        _mix(out, x, s, 1.0 - s)
    return _norm(out)


SFX_EXTRA = dict(galo=s_galo, grama=s_grama, pontas=s_pontas, telhas=s_telhas, arrasto=s_arrasto, vaso=s_vaso,
                 tramela=s_tramela, treme=s_treme, batidas=s_batidas, estala=s_estala)
GAIN_EXTRA = dict(galo=0.3, grama=0.3, pontas=0.28, telhas=0.4, arrasto=0.3, vaso=0.35, tramela=0.4, treme=0.4,
                  batidas=0.4, estala=0.3)
