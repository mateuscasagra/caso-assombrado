# -*- coding: utf-8 -*-
"""SOM do Short "Mula sem Cabeça" (sonoplasta). Sintaxe: "nome@0.3", "nome@w:palavra+0.2", "nome@w:a~w:b", "nome@end-0.9".
Efeitos novos sintetizados aqui (SFX_EXTRA/GAIN_EXTRA): galope relincho fogo casco_ferro vidro_trinca respiro_grosso cabresto
passos_descalcos cascos_lentos batida_porta. Prontos do motor: sting creak vidro quebra sopro heartbeat farfalha.
"""
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401


def _hoof(n, seed, f=95):
    sl = int(0.16 * SR); t = np.arange(sl) / SR
    h = (_bp(noise(sl, seed), 300, 2500) * np.exp(-t * 55) * 1.2 + np.sin(2 * np.pi * f * t) * np.exp(-t * 28) * 0.8).astype(np.float32)
    return h


def s_galope(dur=4.0):
    """galope de 3 tempos que acelera e cresce"""
    n = int(dur * SR); out = np.zeros(n, np.float32)
    h = _hoof(n, 3); tm = 0.0; k = 0
    while tm < dur - 0.2:
        for off, g in ((0, 1.0), (0.11, 0.7), (0.2, 0.85)):
            i = int((tm + off) * SR)
            if i + len(h) < n:
                out[i:i + len(h)] += h * g * (0.35 + 0.65 * tm / dur)
        tm += max(0.62 - 0.22 * tm / dur, 0.36)
    return _norm(out)


def s_relincho(dur=1.6):
    """relincho agudo com cara de grito humano"""
    n = int(dur * SR); t = np.arange(n) / SR
    f = 600 + 700 * np.sin(np.pi * np.minimum(t / dur, 1)) + 40 * np.sin(2 * np.pi * 9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph) + _bp(noise(n, 9), 1000, 3500) * 0.4
    return _norm((x * np.minimum(t / 0.1, 1) * np.exp(-np.maximum(t - dur * 0.6, 0) * 4)).astype(np.float32))


def s_fogo(dur=3.0):
    """crepitar de brasa (estalos esparsos, sem chiado continuo)"""
    n = int(dur * SR); out = np.zeros(n, np.float32)
    r = np.random.default_rng(11)
    for _ in range(int(dur * 14)):
        i = int(r.random() * (n - 2000)); l = int(r.uniform(0.004, 0.02) * SR)
        out[i:i + l] += _bp(noise(l, int(r.integers(1e6))), 1500, 6000) * np.exp(-np.arange(l) / SR * 300) * r.uniform(0.3, 1)
    t = np.arange(n) / SR
    out += _bp(noise(n, 12), 80, 500) * 0.12 * np.minimum(t / dur * 2, 1)
    return _norm(out)


def s_casco_ferro():
    sl = int(1.0 * SR); t = np.arange(sl) / SR
    x = _bp(noise(sl, 21), 400, 4000) * np.exp(-t * 40) + np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 14) * 0.5 + np.sin(2 * np.pi * 1760 * t) * np.exp(-t * 20) * 0.3
    x[int(0.28 * SR):] += (x[:sl - int(0.28 * SR)] * 0.5)
    return _norm(x.astype(np.float32))


def s_vidro_trinca(dur=2.5):
    """estalos finos de vidro trincando, mais frequentes"""
    n = int(dur * SR); out = np.zeros(n, np.float32)
    for k, tm in enumerate(np.linspace(0, dur - 0.2, 9) ** 1.0):
        tm = dur * (k / 9) ** 1.5; i = int(tm * SR); l = int(0.05 * SR); tt = np.arange(l) / SR
        out[i:i + l] += _bp(noise(l, 40 + k), 3000, 9000) * np.exp(-tt * 90) * (0.3 + k / 12)
    return _norm(out)


def s_respiro_grosso(dur=3.0):
    """respiracao grossa e lenta de animal"""
    n = int(dur * SR); t = np.arange(n) / SR
    cyc = np.clip(np.sin(2 * np.pi * t / 1.5), 0, 1) ** 1.5
    x = _bp(noise(n, 31), 150, 900) * cyc + np.sin(2 * np.pi * 70 * t) * 0.15 * cyc
    return _norm(x.astype(np.float32))


def s_cabresto(dur=1.2):
    n = int(dur * SR); out = np.zeros(n, np.float32)
    for k in range(6):
        i = int(k * 0.15 * SR + (k % 2) * 0.03 * SR); l = int(0.3 * SR); tt = np.arange(l) / SR
        out[i:i + l] += (np.sin(2 * np.pi * (2100 + 230 * k) * tt) * np.exp(-tt * 18) * 0.5)[:n - i]
    return _norm(out)


def s_passos_descalcos(dur=1.8):
    n = int(dur * SR); out = np.zeros(n, np.float32); sl = int(0.15 * SR); t = np.arange(sl) / SR
    p = (_bp(noise(sl, 5), 80, 500) * np.exp(-t * 30) * 1.5).astype(np.float32)
    for s in np.arange(0, dur - 0.2, 0.55):
        i = int(s * SR); out[i:i + sl] += p[:n - i]
    return _norm(out)


def s_cascos_lentos(dur=3.0):
    n = int(dur * SR); out = np.zeros(n, np.float32); h = _hoof(n, 8, 70)
    for s in np.arange(0, dur - 0.2, 0.75):
        i = int(s * SR); out[i:i + len(h)] += h[:n - i]
    return _norm(out)


def s_batida_porta(dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    return _norm((np.sin(2 * np.pi * 60 * t) * np.exp(-t * 14) + _bp(noise(n, 2), 100, 800) * np.exp(-t * 25)).astype(np.float32))


SONS = {
    0: dict(sfx=["galope@0.0~end-0.3", "relincho@w:Um+0.1", "fogo@w:pescoço~end", "sting@w:cabeça+0.2"]),
    1: dict(sfx=["passos_descalcos@w:Corri~w:quarto", "vidro@w:saí+0.3", "sting@w:vazia+0.1"], music_off=False),
    2: dict(sfx=["galope@w:galope~w:casa", "fogo@w:varal~end", "relincho@w:fogo+0.3"]),
    3: dict(sfx=["fogo@w:Ela~w:vidro", "vidro_trinca@w:trincar"], music_off=True),
    4: dict(sfx=["quebra@w:estourou", "respiro_grosso@w:respirava~w:fechadura+1.0", "passos_descalcos@w:Voltei~w:quarto"], music_off=True),
    5: dict(sfx=["creak@w:abriu", "cascos_lentos@w:Ela~end", "fogo@w:casco~end", "farfalha@0.1"]),
    6: dict(sfx=["fogo@0.0~end", "heartbeat@0.1"]),
    7: dict(sfx=["sopro@w:apagou+0.1", "cabresto@w:cascos+0.3", "sting@w:Viraram+0.2"], music_off=True),
    8: dict(sfx=["heartbeat@0.2~end"]),
    9: dict(sfx=["casco_ferro@end-0.5"], music_off=False),
    10: dict(sfx=["heartbeat@0.1", "galope@w:Segue~end"]),
}

SFX_EXTRA = dict(galope=s_galope, relincho=lambda d=1.6: s_relincho(), fogo=s_fogo, casco_ferro=lambda d=1.0: s_casco_ferro(),
                 vidro_trinca=s_vidro_trinca, respiro_grosso=s_respiro_grosso, cabresto=s_cabresto,
                 passos_descalcos=s_passos_descalcos, cascos_lentos=s_cascos_lentos, batida_porta=s_batida_porta)
GAIN_EXTRA = dict(galope=0.22, relincho=0.2, fogo=0.15, casco_ferro=0.3, vidro_trinca=0.25, respiro_grosso=0.25,
                  cabresto=0.2, passos_descalcos=0.3, cascos_lentos=0.25, batida_porta=0.3)
