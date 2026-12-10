# -*- coding: utf-8 -*-
"""SOM do longo "O Assobiador" (2026-12-11). Sonoplasta.
Todo som (batida, passo, clique, assobio, rangido de dedo no vidro...) e efeito aqui, amarrado a uma palavra da narração.
Nenhuma onomatopeia na falas.py. A voz de fora (FM/FP/FN) NÃO e tratada aqui: reverb e 1 s de atraso dependem do motor/falas (ver relatório).
Efeitos novos sintetizados abaixo (SFX_EXTRA/GAIN_EXTRA); os prontos do motor entram com o mesmo nome.
"""
from motor import np, SR, noise, _norm, lp, s_whistle, whistle_dist, MELODY  # noqa: F401


def _lpf(x, f):
    return lp(x, min(1.0, 2.27 * f / SR))


def _bp2(x, lo, hi):
    return (_lpf(x, hi) - _lpf(x, lo)).astype(np.float32)


def _T(d):
    n = max(1, int(d * SR))
    return n, np.arange(n) / SR


def _put(out, sig, t, g=1.0):
    i = int(t * SR)
    e = min(len(out), i + len(sig))
    if e > i and i >= 0:
        out[i:e] += sig[: e - i] * g


# ---------- batidas, tap, vidro ----------
def _tum(seed=3, f=95.0, dur=0.4):
    n, t = _T(dur)
    x = np.sin(2 * np.pi * np.cumsum(f - 45 * np.minimum(t / 0.15, 1)) / SR) * np.exp(-t * 17)
    x += _lpf(noise(n, seed), 600) * 7 * np.exp(-t * 40)
    return np.tanh(x * 1.5).astype(np.float32)


def _rattle(dur=0.35, seed=5):
    """porta tremendo na moldura"""
    n, t = _T(dur)
    x = _bp2(noise(n, seed), 500, 2500) * 10 * (0.5 + 0.5 * np.sin(2 * np.pi * 42 * t)) * np.exp(-t * 11)
    return x.astype(np.float32)


def _batidas(gaps, forte):
    tum = _tum(f=80 if forte else 100)
    tot = sum(gaps) + 0.8
    out = np.zeros(int(tot * SR), np.float32)
    s = 0.0
    for k, g in enumerate(gaps):
        _put(out, tum, s, 1.0 if forte else 0.8)
        _put(out, _rattle(0.4 if forte else 0.3, 5 + k), s + 0.01, 0.35 if forte else 0.25)
        s += g
    return _norm(out)


def s_batida3(d=1.8):
    return _batidas([0.5, 0.5, 0.0], False)


def s_batida3f(d=1.6):
    return _batidas([0.32, 0.32, 0.0], True)


def s_tap_edu(d=1.8):
    n = int(1.6 * SR)
    out = np.zeros(n, np.float32)
    tn, tt = _T(0.08)
    tok = (np.sin(2 * np.pi * 1250 * tt) * np.exp(-tt * 70) + _bp2(noise(len(tt), 8), 800, 3000) * 4 * np.exp(-tt * 90)).astype(np.float32)
    for s in (0.0, 0.55, 1.1):
        _put(out, tok, s, 1.0)
    return _norm(out)


def s_tap_cont(d=3.0):
    n = int(max(0.5, d) * SR)
    out = np.zeros(n, np.float32)
    tn, tt = _T(0.1)
    tok = (np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 55) + _bp2(noise(len(tt), 9), 600, 2500) * 3 * np.exp(-tt * 80)).astype(np.float32)
    s = 0.0
    k = 0
    while s < d - 0.1:
        _put(out, tok, s, 0.85 if k % 3 else 1.0)
        s += 0.8
        k += 1
    return _norm(out)


def s_vidro_seco(d=0.5):
    n, t = _T(0.5)
    x = np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 55) + np.sin(2 * np.pi * 1130 * t) * np.exp(-t * 35) * 0.7
    x += _bp2(noise(n, 12), 1000, 6000) * 9 * np.exp(-t * 120)
    return _norm(np.tanh(x * 1.4))


def s_dedo_vidro(d=0.6):
    """rangido do dedo no vidro molhado (stick-slip)"""
    n, t = _T(max(0.3, d))
    f = 2300 + 500 * np.sin(2 * np.pi * 2.2 * t) + 250 * t
    ph = 2 * np.pi * np.cumsum(f) / SR
    slip = (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 36 * t + 3 * np.sin(2 * np.pi * 5 * t)))) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * t))
    x = (np.sin(ph) + 0.35 * np.sin(2 * ph + 1)) * slip
    x += _bp2(noise(n, 14), 1500, 5000) * 2.5 * slip
    env = np.minimum(t / 0.05, 1) * np.minimum((t[-1] - t) / 0.08, 1)
    return _norm(x * env)


# ---------- casa ----------
def s_mola(d=1.0):
    n, t = _T(1.0)
    x = np.sin(2 * np.pi * np.cumsum(240 + 60 * np.sin(2 * np.pi * 31 * t) * np.exp(-t * 4)) / SR) * np.exp(-t * 6)
    x += np.sin(2 * np.pi * 1370 * t) * np.exp(-t * 14) * 0.4
    x += _bp2(noise(n, 17), 800, 4000) * 6 * np.exp(-t * 90)
    return _norm(np.tanh(x * 1.3))


def s_cordao(d=0.8):
    n, t = _T(0.8)
    x = _bp2(noise(n, 19), 700, 2600) * 8 * (0.55 + 0.45 * np.sin(2 * np.pi * 17 * t)) * np.minimum(t / 0.05, 1) * np.minimum((0.8 - t) / 0.1, 1)
    return _norm(x)


def s_arrasta(d=1.0):
    n, t = _T(max(0.5, d))
    x = _lpf(noise(n, 21), 1400) * 6 * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t)) * np.minimum(t / 0.1, 1) * np.minimum((t[-1] - t) / 0.15, 1)
    return _norm(x)


def s_taco_raspa(d=1.5):
    n, t = _T(max(0.5, d))
    x = _bp2(noise(n, 23), 300, 1800) * 9 * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t)) ** 2 * np.minimum(t / 0.1, 1) * np.minimum((t[-1] - t) / 0.2, 1)
    return _norm(x)


def s_passos_leves(d=2.0):
    """passinhos miúdos de sonâmbula (pés descalços, um a cada 0,55 s)"""
    n, t = _T(max(0.6, d))
    out = np.zeros(n, np.float32)
    sl = int(0.12 * SR)
    st = np.arange(sl) / SR
    for k, s in enumerate(np.arange(0.05, t[-1] - 0.15, 0.55)):
        step = (_lpf(noise(sl, 30 + k), 900) * 6 * np.exp(-st * 40) + np.sin(2 * np.pi * 140 * st) * np.exp(-st * 45) * 0.5).astype(np.float32)
        _put(out, step, s, 1.0 if k % 2 else 0.8)
    return _norm(out)


def s_passo(d=0.3):
    sl = int(0.16 * SR)
    st = np.arange(sl) / SR
    return _norm(_lpf(noise(sl, 40), 700) * 8 * np.exp(-st * 32) + np.sin(2 * np.pi * 85 * st) * np.exp(-st * 28))


def s_baque(d=0.3):
    return _norm(_tum(seed=44, f=110, dur=0.3) * 0.9)


def s_treme(d=3.0):
    """parede tremendo e poeira caindo (curto, sem chiado)"""
    n, t = _T(max(1.0, d))
    x = _lpf(noise(n, 50), 160) * 14 * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t)) * np.minimum(t / 0.2, 1) * np.minimum((t[-1] - t) / 0.4, 1)
    rng = np.random.default_rng(51)
    for s in rng.uniform(0.2, t[-1] - 0.2, int(t[-1] * 5)):
        tl = int(0.02 * SR)
        _put(x, (_bp2(noise(tl, int(s * 1000)), 1500, 5000) * 4 * np.exp(-np.arange(tl) / SR * 150)).astype(np.float32), s, 0.1)
    return _norm(x)


def s_pulso(d=1.0):
    n, t = _T(1.0)
    return _norm(np.sin(2 * np.pi * 55 * t) * np.exp(-t * 5) * np.minimum(t / 0.01, 1) + np.sin(2 * np.pi * 110 * t) * np.exp(-t * 9) * 0.4)


def s_passaro(d=0.9):
    """canto de passarinho que para no meio"""
    n, t = _T(0.9)
    out = np.zeros(n, np.float32)
    ct = np.arange(int(0.16 * SR)) / SR
    for s, f0 in ((0.0, 3600), (0.24, 3900), (0.48, 4300)):
        ch = (np.sin(2 * np.pi * np.cumsum(f0 + 1600 * ct / 0.16 * (1 + 0.3 * np.sin(2 * np.pi * 30 * ct))) / SR) * np.sin(np.pi * np.clip(ct / 0.16, 0, 1))).astype(np.float32)
        _put(out, ch, s)
    m = int(0.62 * SR)                                       # corta no meio do terceiro
    out = out[:m]
    out[-int(0.005 * SR):] *= np.linspace(1, 0, int(0.005 * SR))
    return _norm(out)


# ---------- assobio (melodia: da da dada da dum) ----------
def _tile(prof, d):
    x = whistle_dist(prof, 1)
    reps = int(np.ceil(max(d, 0.5) / (len(x) / SR))) + 1
    return np.tile(x, reps)[: int(max(d, 0.5) * SR)]


def s_asso_chega(d=4.0):
    return whistle_dist([(0, 0.15, 0.2), (0.6, 0.65, 0.7), (1, 0.9, 0.9)], 2)


def s_asso_passa(d=4.0):
    return whistle_dist([(0, 0.2, 0.3), (0.45, 1.0, 1.0), (1, 0.2, 0.3)], 2)


def s_asso_loop(d=8.0):
    x = _tile([(0, 1, 1), (1, 1, 1)], d)
    g = np.linspace(0.45, 1.0, len(x)).astype(np.float32)
    return (x * g).astype(np.float32)


def s_asso_some(d=2.0):
    return whistle_dist([(0, 0.6, 0.7), (1, 0.0, 0.1)], 1)


def s_asso_extra(d=3.0):
    """melodia chegando de longe + a nota extra, aguda, num timbre de menino (mais ar, vibrato)"""
    mel = whistle_dist([(0, 0.15, 0.3), (0.7, 0.7, 0.8), (1, 0.55, 0.8)], 1)
    n = int(0.75 * SR)
    t = np.arange(n) / SR
    f = 1568 * (1 + 0.012 * np.sin(2 * np.pi * 6 * t)) * (1 + 0.04 * np.exp(-t * 20))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(t / 0.03, 1) * np.minimum((0.75 - t) / 0.12, 1)
    nota = ((np.sin(ph) + 0.05 * np.sin(2 * ph)) + _bp2(noise(n, 61), 1500, 6000) * 0.5) * env
    nota = (nota / (np.abs(nota).max() + 1e-9) * 0.8).astype(np.float32)
    out = np.zeros(int(2.7 * SR), np.float32)
    _put(out, mel, 0.0)
    _put(out, nota, 1.75)
    _put(out, nota, 1.75 + 0.05, 0.25)
    return out


def s_asso_fim(d=1.8):
    """o último tom (o 'dum'), abaixando até sumir"""
    n, t = _T(1.8)
    f = 880 * (1 - 0.06 * (t / 1.8)) * (1 + 0.01 * np.sin(2 * np.pi * 5.6 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.06 * np.sin(2 * ph) + _bp2(noise(n, 62), 1500, 5000) * 0.1) * np.minimum(t / 0.03, 1) * np.exp(-t * 2.2) * np.minimum((1.8 - t) / 0.2, 1)
    out = x.copy()
    for dl, g in ((0.09, 0.3), (0.19, 0.18)):
        k = int(dl * SR)
        out[k:] += x[:-k] * g
    return _norm(out)


SFX_EXTRA = dict(batida3=s_batida3, batida3f=s_batida3f, tap_edu=s_tap_edu, tap_cont=s_tap_cont, vidro_seco=s_vidro_seco,
                 dedo_vidro=s_dedo_vidro, mola=s_mola, cordao=s_cordao, arrasta=s_arrasta, taco_raspa=s_taco_raspa,
                 passos_leves=s_passos_leves, passo=s_passo, baque=s_baque, treme=s_treme, pulso=s_pulso, passaro=s_passaro,
                 asso_chega=s_asso_chega, asso_passa=s_asso_passa, asso_loop=s_asso_loop, asso_some=s_asso_some,
                 asso_extra=s_asso_extra, asso_fim=s_asso_fim)
GAIN_EXTRA = dict(batida3=0.5, batida3f=0.6, tap_edu=0.3, tap_cont=0.16, vidro_seco=0.45, dedo_vidro=0.3, mola=0.3, cordao=0.25,
                  arrasta=0.25, taco_raspa=0.2, passos_leves=0.25, passo=0.3, baque=0.35, treme=0.35, pulso=0.4, passaro=0.18,
                  asso_chega=0.22, asso_passa=0.25, asso_loop=0.2, asso_some=0.2, asso_extra=0.22, asso_fim=0.22,
                  jingle=0.2, scream=0.3)

SONS = {
    # gancho: relógio digital, silêncio de casa; pulso grave quando a chave brilha
    0: dict(sfx=["pulso@w:chave", "click@w:mão+0.1"]),

    # a regra, as janelas trancadas; no fim ela sai do quarto andando no assoalho
    1: dict(sfx=["jingle@w:chaveiro", "click@w:cadeadinho+0.8",
                 "creak@w:fui+0.4", "passos@w:fui+0.3~end-0.3"]),

    # o assobio chega 2 min adiantado; pai de olhos abertos; clique no corredor
    2: dict(sfx=["asso_chega@w:começou+0.3",
                 "asso_passa@w:janela+0.2",
                 "passo@w:passo+0.1", "baque@w:calcanhar+0.2",
                 "sting@w:abertos",
                 "asso_some@w:sumiu-0.2",
                 "creak@w:inteiro+0.7",
                 "click@w:clique+0.1"],
           music_off=True),

    "titulo": dict(sfx=["boom"]),

    # a persiana: assobio do outro lado da lona até parar de uma vez; silêncio; grito do Caíque
    3: dict(sfx=["steps@w:corri~w:sala+0.4",
                 "click@w:balançando+0.1",
                 "asso_loop@w:assobio+0.3~w:parou",
                 "mola@w:mola", "farfalha@w:subir~w:mola+0.8",
                 "respira@w:vez+0.5~w:gelado",
                 "hum@w:zumbido~w:dedos",
                 "cordao@w:cordão+0.7",
                 "farfalha@w:desceu-0.2~w:desceu+0.8", "lock@w:desceu+0.7",
                 "scream@w:grito+0.3"],
           music_off=True),

    # luzes do corredor, pais com taco, o pai solta o ar; o coração
    4: dict(sfx=["click@w:acenderam+0.3", "click@w:uma+0.1", "click@w:meus-0.4",
                 "steps@w:entraram~w:sala+0.4", "taco_raspa@w:taco+0.2~w:mão",
                 "sting@w:olhou", "sopro@w:ar",
                 "heartbeat@w:lembrava"]),

    # a voz: batidas na porta, tap educado, telefone, batidas em todas as paredes, silêncio, tap de leve
    5: dict(sfx=["batida3@w:porta+0.55", "batida3f@w:vermelho+0.7", "tap_edu@w:hoje+0.4",
                 "trrim@w:tocou+0.2~w:atendeu",
                 "knocks@w:voltou+0.2~w:parem", "treme@w:poeira-0.3~w:parem+0.1",
                 "tap_edu@end-0.9"]),

    # a noite toda: tap contínuo; Nola sonâmbula; batida seca no vidro; manhã; nome no vidro
    6: dict(sfx=["tap_cont@w:ficaram+0.4~w:passos",
                 "passos_leves@w:passos~w:sonâmbula+1.0",
                 "tap_cont@w:sombra~w:abre",
                 "arrasta@w:arrastei~w:trás+0.4",
                 "vidro_seco@w:batida+0.1",
                 "passaro@w:Às+0.1",
                 "passos@w:foi+0.2~w:persiana+0.4", "lock@w:persiana+0.5", "farfalha@w:persiana+0.9",
                 "farfalha@w:pasta~w:caneta",
                 "dedo_vidro@w:caíque~w:caíque+0.9", "dedo_vidro@w:d~w:d+0.5", "dedo_vidro@w:u~w:u+0.5",
                 "pulso@w:apaguei+0.5", "wind@w:manga~w:novo+0.8", "passaro@w:novo+0.2",
                 "gotas@w:escorrendo~w:ninguém",
                 "dedo_vidro@w:ninguém+1.3~w:ninguém+1.8", "dedo_vidro@w:ninguém+2.0~w:ninguém+2.5",
                 "dedo_vidro@w:ninguém+2.7~w:ninguém+3.2", "dedo_vidro@w:ninguém+3.5~w:ninguém+4.3"]),

    # a pasta: papel, o armário, um batimento só
    7: dict(sfx=["macaneta@w:armário-0.3",
                 "farfalha@w:abri~w:abajur", "farfalha@w:recortes~w:sorrindo",
                 "pulso@w:hoje+1.0",
                 "sting@w:surpresa-0.3",
                 "heartbeat@w:chorar+0.6~w:chorar+1.8"]),

    # o assobio volta, a nota extra de menino, o último tom; silêncio e música cortada
    8: dict(sfx=["steps@w:atravessou~w:braço", "jingle@w:aberto",
                 "asso_chega@w:esquecido+0.9",
                 "asso_extra@w:tom+0.55",
                 "asso_fim@w:segundo+0.5"],
           music_off=True),
}
