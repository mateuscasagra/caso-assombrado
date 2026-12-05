# -*- coding: utf-8 -*-
"""SOM do episódio (quem escreve: o agente sonoplasta). Short "Seu motorista chegou" (2026-12-05).

SONS = {cena: dict(sfx=[...], music_off=True, triste=True)}   (cena = a mesma chave de falas.FALAS)
  "nome@0.3"            0,3 s depois do começo da cena
  "nome@w:palavra+0.2"  0,2 s depois da palavra (a palavra precisa existir na fala daquela cena)
  "nome@w:a~w:b"        efeito contínuo da palavra a até a palavra b (passos, batidas, chuva...)
  "nome@end-0.9"        0,9 s antes do fim da cena
  music_off=True        corta a música (silêncio dramático, antes e durante o susto)
  triste=True           troca a trilha de suspense pela triste (piano) nesta cena
Efeitos prontos (motor.py): whoosh boom hit sting creak heartbeat wind crickets click jingle steps tick knock3 knocks taps
  scream alerta queda ventilador hum plim lock static horn vibe escada vidro passos gotas, e os do SFX9: palmas trrim manivela
  clac fosforo acende quebra sopro macaneta respira sirene disco bip mato bate fecha moto engasga digita farfalha.
Efeito novo: escreva a função aqui (recebe a duração em s, devolve np.float32 a 48 kHz) e registre em SFX_EXTRA e GAIN_EXTRA.
Mixagem (teto rígido, o motor aplica): efeitos 6,5 dB abaixo da voz e abaixados enquanto alguém fala; música ~20 dB abaixo.

Extras deste episódio (sem mexer no motor.py):
  MUSICA_CORTE  corte de música DENTRO da cena (de uma deixa até outra), para o silêncio cair no ponto exato
  FILTRO_FONE   vozes que saem com filtro de telefone (passa-faixa 300-3400 Hz + leve saturação) em certas cenas
  Os dois são aplicados por um invólucro do motor.build_audio no fim deste arquivo (só mexe no áudio, não na boca/legenda).
OBS: o motor._bp devolve zero com os parâmetros usados (o lp() vira identidade), por isso os efeitos daqui usam _fbp (FFT).
"""
import os
import wave

import motor
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401  (para sintetizar efeitos novos)

SONS = {
    # gancho: vibração seca no quadro 1, "plim" no "chegou"; ronco baixo do motor (vai até a janela da cena 4);
    # a música só entra depois do "chegou" (MUSICA_CORTE)
    0: dict(sfx=["vibe@0.0", "ronco@0.0", "plim@w:chegou", "seta@w:chegou+0.4~end"]),
    # pisca-seta sob a narração; o terço batendo no vidro quando ela olha o interior
    1: dict(sfx=["seta@0.0~w:motorista", "terco@w:preto+0.1", "terco@w:retrovisor+0.2"]),
    # maçaneta, travas "CLAC" duplo, porta que não abre; música cortada antes do "Larissa"; coração depois
    2: dict(sfx=["macaneta@w:carro+0.05", "travas@w:carro+0.35", "puxa@w:carro+0.75",
                 "coracao@w:Larissa+0.5~end"]),
    # toque de celular que corta no atender; pisca-alerta (longe) na janelinha; Valdir com filtro de telefone
    3: dict(sfx=["toque@0.0~w:Moça-0.25", "atende@w:Moça-0.25", "seta_longe@w:Moça~w:vendo+0.4"]),
    # o ronco some de uma vez no começo da pausa; no silêncio, só o funk abafado lá fora, o pisca-alerta e o coração
    4: dict(sfx=["funk@pause+0.2~end", "seta_longe@pause+0.3~end", "heartbeat@pause+0.4~end"], music_off=True),
    # batidas abafadas no vidro, grito cortado sem eco, "plim" da corrida cancelada no silêncio do fim
    5: dict(sfx=["batidas@w:bato~w:Ele", "grito@w:Grito+0.3", "funk@0.0~w:vê", "plim@w:vê+0.45"]),
    # silêncio total antes do "Agora"; chave, motor ligando seco e sting grave no "vai"
    6: dict(sfx=["jingle@w:gente", "arranque@w:vai~end", "sting@w:vai", "boom@w:vai"], music_off=True),
    # o funk da festa lá fora e um último "plim" por cima
    7: dict(sfx=["funk@0.0~end", "plim@end-1.1"]),
}

# música cortada dentro da cena: {cena: [(de, até), ...]} (deixas como nas linhas SOM: número, "w:palavra+s", "end-s", "pause")
MUSICA_CORTE = {
    0: [(0.0, "w:chegou")],              # a trilha entra baixa depois do "chegou"
    2: [("w:cinto+0.3", "end")],         # corta antes do "Larissa" (o silêncio antes do nome)
    3: [("w:vendo+0.3", "end")],         # volta baixa na ligação e corta depois do "você não tá vendo?"
    5: [("w:vê", "end")],                # o "plim" do cancelamento cai no silêncio
}

# filtro de telefone: {voz: cenas}
FILTRO_FONE = {"V": {3}}


# ------------------------------------------------------------------ utilidades
def _fbp(x, lo, hi):
    """passa-faixa por FFT com bordas suaves (lo=0 vira passa-baixa)"""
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


def _fim_cena(cena, deixa):
    sh = next(s for s in motor.SHOTS if s.get("cena") == cena)
    return sh["start"] + motor.cue(sh, deixa)


# ------------------------------------------------------------------ efeitos novos
def s_ronco(dur=8.0):
    """ronco baixo de carro em movimento (tonal, sem chiado). Toca do gancho até o começo da pausa da cena 4 e some de uma vez.
    Colocado em cena 0 '@0.0': o comprimento vem da posição da cena 4 (o carro 'nunca estava ligado')."""
    try:
        dur = max(dur, _fim_cena(4, "pause+0.1") - motor.SHOTS[0]["start"])
    except (StopIteration, KeyError, ValueError, IndexError):
        pass
    t = _t(dur)
    f = 31 + 1.5 * np.sin(2 * np.pi * 0.23 * t) + 0.8 * np.sin(2 * np.pi * 0.61 * t + 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (0.55 * np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.35 * np.sin(4 * ph + 0.3) + 0.18 * np.sin(6 * ph + 1.1))
    x *= 1 + 0.12 * np.sin(2 * np.pi * 0.17 * t)               # o carro "respirando" na rua
    x = x.astype(np.float32)
    x *= np.minimum(t / 0.4, 1).astype(np.float32)
    x[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR), dtype=np.float32)   # corte seco
    return _norm(x)


def _tic(seed, f0):
    m = int(0.045 * SR)
    tt = np.arange(m) / SR
    c = _fbp(noise(m, seed), 900, 4500) * np.exp(-tt * 160) + np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 90) * 0.6
    return c.astype(np.float32)


def s_seta(dur=4.0, abafa=False):
    """pisca-seta do carro: relé 'tic' (liga) / 'tac' (desliga), 1,3 por segundo"""
    out = np.zeros(int(max(dur, 0.3) * SR), np.float32)
    s, k = 0.05, 0
    while s < dur - 0.05:
        _cola(out, _tic(60 + k % 2, 1900 if k % 2 == 0 else 1500) * (1.0 if k % 2 == 0 else 0.75), s)
        s += 0.38
        k += 1
    if abafa:
        out = _fbp(out, 300, 1400)
    return _norm(out)


def s_seta_longe(dur=4.0):
    """o pisca-alerta do Mobi lá fora (abafado pelo vidro / pela ligação)"""
    return s_seta(dur, abafa=True)


def s_terco(dur=1.0):
    """o terço balançando e batendo no para-brisa: 3 toques leves de conta"""
    out = np.zeros(int(0.9 * SR), np.float32)
    for j, (s, g) in enumerate(((0.0, 1.0), (0.21, 0.6), (0.47, 0.4))):
        m = int(0.03 * SR)
        tt = np.arange(m) / SR
        c = (np.sin(2 * np.pi * 2600 * tt) * 0.5 + np.sin(2 * np.pi * 3900 * tt) * 0.3) * np.exp(-tt * 220)
        c += _fbp(noise(m, 70 + j), 1500, 6000) * np.exp(-tt * 300) * 0.5
        _cola(out, (c * g).astype(np.float32), s)
    return _norm(out)


def _clunk(seed, g=1.0):
    m = int(0.16 * SR)
    tt = np.arange(m) / SR
    c = (np.sin(2 * np.pi * np.cumsum(240 - 120 * tt) / SR) * np.exp(-tt * 38) * 0.9
         + _fbp(noise(m, seed), 600, 3500) * np.exp(-tt * 90) * 0.7)
    return (c * g).astype(np.float32)


def s_travas(dur=0.6):
    """travas elétricas das 4 portas descendo juntas: CLAC-CLAC (duplo, os pinos quase juntos)"""
    out = np.zeros(int(0.55 * SR), np.float32)
    for k, s in enumerate((0.0, 0.012, 0.021, 0.03)):          # 1º CLAC: as 4 portas
        _cola(out, _clunk(80 + k, 0.7), s)
    for k, s in enumerate((0.17, 0.181, 0.19, 0.2)):           # 2º CLAC: a trava confirmando
        _cola(out, _clunk(90 + k, 0.55), s)
    return _norm(np.tanh(out * 1.4))


def s_puxa(dur=0.8):
    """ela puxa a maçaneta e a porta não abre: dois trancos secos de trinco travado"""
    out = np.zeros(int(0.7 * SR), np.float32)
    for k, s in enumerate((0.0, 0.32)):
        m = int(0.12 * SR)
        tt = np.arange(m) / SR
        c = (_fbp(noise(m, 100 + k), 300, 2500) * np.exp(-tt * 60)
             + np.sin(2 * np.pi * 150 * tt) * np.exp(-tt * 45) * 0.8).astype(np.float32)
        _cola(out, c * (1.0 if k == 0 else 0.8), s)
    return _norm(out)


def s_toque(dur=2.0):
    """toque de celular moderno (marimba em 4 notas, repetindo)"""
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


def s_atende(dur=0.3):
    """o toque do dedo atendendo (clique curto da tela)"""
    m = int(0.06 * SR)
    tt = np.arange(m) / SR
    return _norm((_fbp(noise(m, 110), 1200, 5000) * np.exp(-tt * 200)).astype(np.float32))


def s_funk(dur=4.0):
    """funk de festa lá fora, abafado pelo vidro: tamborzão + grave, só o 'tum-tum' passa (sem chiado)"""
    t = _t(dur)
    out = np.zeros(len(t), np.float32)
    bat = 60 / 130
    m = int(0.25 * SR)
    tt = np.arange(m) / SR
    kick = (np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 14)).astype(np.float32)
    tamb = (np.sin(2 * np.pi * np.cumsum(140 + 60 * np.exp(-tt * 40)) / SR) * np.exp(-tt * 22)).astype(np.float32)
    padrao = (0.0, 0.75, 1.5, 2.0, 2.5, 3.0, 3.5)             # 3-3-2 do tamborzão, em colcheias
    s = 0.0
    while s < dur:
        for j, p in enumerate(padrao):
            _cola(out, kick if p in (0.0, 1.5) else tamb * 0.55, s + p * bat / 2)
        s += 2 * bat
    nota = 73.4 * (1 + 0.5 * (np.floor(t / (4 * bat)) % 2 == 1))     # grave alternando ré / lá
    out += (np.sin(2 * np.pi * np.cumsum(nota) / SR) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * t / bat) ** 2)).astype(np.float32)
    out = _fbp(out, 45, 380)                                     # o vidro tira o agudo
    out *= np.minimum(t / 0.25, 1).astype(np.float32)
    return _norm(out)


def s_batidas(dur=2.0):
    """mão aberta batendo no vidro, ouvida abafada e longe (TUM TUM TUM)"""
    out = np.zeros(int(max(dur, 0.4) * SR), np.float32)
    s, k = 0.0, 0
    while s < dur - 0.1:
        m = int(0.22 * SR)
        tt = np.arange(m) / SR
        c = (np.sin(2 * np.pi * np.cumsum(130 - 50 * tt) / SR) * np.exp(-tt * 28)
             + _fbp(noise(m, 120 + k), 150, 900) * np.exp(-tt * 45) * 0.6).astype(np.float32)
        _cola(out, c * (1.0 if k % 2 == 0 else 0.8), s)
        s += 0.27 if k % 3 != 2 else 0.4
        k += 1
    return _norm(_fbp(out, 60, 900))


def s_grito(dur=0.5):
    """o grito dela, seco (sem eco) e cortado de repente"""
    x = motor.s_scream()[: int(0.45 * SR)].copy()
    x = _fbp(x, 250, 2800)
    x[-int(0.015 * SR):] *= np.linspace(1, 0, int(0.015 * SR), dtype=np.float32)
    return _norm(x)


def s_arranque(dur=2.5):
    """motor ligando de verdade: motor de arranque (rrr-rrr) + o motor pegando e acelerando, depois marcha lenta"""
    dur = max(dur, 1.6)
    t = _t(dur)
    out = np.zeros(len(t), np.float32)
    nc = int(0.5 * SR)                                           # arranque: 0,5 s
    tc = t[:nc]
    crank = (np.maximum(0, np.sin(2 * np.pi * 9 * tc)) ** 2 * (np.sin(2 * np.pi * 260 * tc) * 0.5 + np.sin(2 * np.pi * 130 * tc) * 0.5)
             + _fbp(noise(nc, 130), 150, 1500) * 0.25 * np.maximum(0, np.sin(2 * np.pi * 9 * tc)))
    out[:nc] += crank.astype(np.float32)
    i0 = int(0.45 * SR)                                          # pega: rotação sobe e volta pra lenta
    te = t[i0:] - 0.45
    f = 28 + 42 * np.exp(-((te - 0.35) / 0.3) ** 2) * (te > 0.05) + 30 * np.minimum(te / 0.35, 1) * (te <= 0.35)
    f = np.where(te > 0.35, 28 + 42 * np.exp(-((te - 0.35) / 0.35) ** 2), f)
    ph = 2 * np.pi * np.cumsum(f) / SR
    eng = (0.6 * np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.35 * np.sin(4 * ph) + 0.2 * np.sin(6 * ph + 0.4))
    eng *= np.minimum(te / 0.04, 1) * (1.0 + 0.6 * np.exp(-((te - 0.35) / 0.3) ** 2))
    out[i0:] += eng.astype(np.float32)
    out *= np.minimum((dur - t) / 0.2, 1).astype(np.float32)
    return _norm(np.tanh(out * 1.2))


def s_coracao(dur=3.0):
    """coração baixo (mesmo som do heartbeat do motor, com volume próprio: baixo na cena 2, mais alto na cena 4)"""
    return motor.s_heartbeat(dur)


SFX_EXTRA = dict(ronco=s_ronco, seta=s_seta, seta_longe=s_seta_longe, terco=s_terco, travas=s_travas, puxa=s_puxa,
                 toque=s_toque, atende=s_atende, funk=s_funk, batidas=s_batidas, grito=s_grito, arranque=s_arranque,
                 coracao=s_coracao)
# ganhos calibrados para o pico de cada efeito ficar ~9-12 dB abaixo da fala (o teto do motor segura em -6,5 dB)
GAIN_EXTRA = dict(ronco=0.045, seta=0.2, seta_longe=0.12, terco=0.3, travas=0.12, puxa=0.29, toque=0.14, atende=0.2,
                  funk=0.075, batidas=0.18, grito=0.14, arranque=0.075, coracao=0.045,
                  # efeitos prontos do motor com ganho menor neste episódio
                  heartbeat=0.078, vibe=0.095, plim=0.2, boom=0.06, macaneta=0.1)


# ------------------------------------------------------------------ invólucro do build_audio: filtro de telefone + cortes de música
def _fone(data):
    """voz de telefone: passa-faixa 300-3400 Hz, leve saturação, mesmo volume (RMS) da original"""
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
    k = int(0.12 * SR)                                           # fade de 0,12 s nas bordas do corte
    g = np.convolve(g, np.ones(k, np.float32) / k, "same").astype(np.float32)
    with wave.open(path, "wb") as w:
        w.setparams(p)
        w.writeframes(np.clip(m * g, -32767, 32767).astype(np.int16).tobytes())


motor.build_audio = _build_audio

_checar_motor = motor.checar_deixas


def _checar_deixas():
    """as deixas do MUSICA_CORTE também aparecem como ATENÇÃO no --plan"""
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
