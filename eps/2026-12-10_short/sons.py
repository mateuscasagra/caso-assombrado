# -*- coding: utf-8 -*-
"""SOM do episódio (quem escreve: o agente sonoplasta). Short "O galo da vizinha".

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
"""
from motor import np, SR, noise, lp, _env, _norm  # noqa: F401


def _bp(x, lo, hi):
    """passa-faixa por media movel (o _bp do motor zera o sinal); janela = SR/frequencia"""
    return (lp(x, hi / SR) - lp(x, lo / SR)).astype(np.float32)


SONS = {
    # gancho: canto seco do galo, silencio, e a voz doce responde
    0: dict(sfx=["galo@0.1"]),
    # vo dormindo: respiracao lenta; sting grave em "boca fechada"
    1: dict(sfx=["respira@0.2", "sting@w:boca"]),
    # segundo canto, mais perto, quando a narradora diz "Ele cantou de novo"
    2: dict(sfx=["galo@w:ele"]),
    # passos umidos na grama ate a janela; o ventilador gira sozinho
    3: dict(sfx=["grama@w:ficou~w:janela", "ventilador@w:janela~end"]),
    # corredor, tabua do assoalho, silencio na fresta, sting na cabeca virando
    4: dict(sfx=["passos@w:fui~w:porta", "assoalho@w:cozinha", "sting@w:devagar"], music_off=True),
    # corre de volta; tres batidas de unha no vidro depois do silencio de "Nao responde"
    5: dict(sfx=["steps@0.1~w:volta", "unha@w:responde+0.5"], music_off=True),
    # duas vozes juntas: sting grave, galo em cena, corte seco
    6: dict(sfx=["galo@w:vó", "sting@w:abre"], music_off=True),
    # chamada: coracao e galo ao longe
    7: dict(sfx=["heartbeat@0.1", "galo_longe@0.2"]),
}


def s_galo(dur=None):
    """canto de galo: có-co-ri-cóóó, seco e alto (voz harmonica com glissando e vibrato)"""
    segs = [(0.00, 0.16, 520, 760), (0.20, 0.14, 700, 640), (0.38, 0.16, 620, 900), (0.58, 0.95, 880, 700)]
    n = int(1.7 * SR)
    out = np.zeros(n, np.float32)
    for t0, d, f0, f1 in segs:
        m = int(d * SR)
        tt = np.arange(m) / SR
        f = np.linspace(f0, f1, m) + 25 * np.sin(2 * np.pi * 14 * tt) * (d > 0.5)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(ph * k) / k ** 0.8 for k in range(1, 8)).astype(np.float32)
        x = x + 0.15 * _bp(noise(m, 5), 1000, 3500)
        env = np.minimum(tt / 0.02, 1) * np.minimum((d - tt) / 0.06, 1)
        i = int(t0 * SR)
        out[i:i + m] += (x * env).astype(np.float32)
    return _norm(out)


def s_galo_longe(dur=None):
    """galo distante: o mesmo canto, sem agudos"""
    g = s_galo()
    return _norm(_bp(g, 80, 900))


def s_grama(dur=3.0):
    """passos umidos e arrastados na grama (pisada mole + roçar de capim)"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(11)
    t = 0.05
    while t < dur - 0.3:
        m = int(0.28 * SR)
        x = _bp(noise(m, int(t * 1000)), 150, 1800) * _env(m, 0.03, 0.09)
        x += _bp(noise(m, int(t * 1000) + 1), 2500, 6000) * _env(m, 0.1, 0.07) * 0.18
        i = int(t * SR)
        out[i:i + m] += x
        t += 0.55 + rng.random() * 0.15
    return _norm(out)


def s_assoalho(dur=None):
    """tabua do assoalho estalando sob o pe"""
    m = int(0.9 * SR)
    t = np.arange(m) / SR
    f = 190 + 150 * np.sin(2 * np.pi * 6 * t) * np.exp(-t * 3) + 60 * t
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + _bp(noise(m, 21), 300, 1400) * 0.6
    x = x * np.minimum(t / 0.04, 1) * np.exp(-t * 4)
    # estalo seco no comeco
    k = int(0.03 * SR)
    x[:k] += noise(k, 22) * np.exp(-np.arange(k) / SR * 150) * 0.8
    return _norm(x.astype(np.float32))


def s_unha(dur=None):
    """tres batidas de unha no vidro (tec, tec, tec)"""
    n = int(1.2 * SR)
    out = np.zeros(n, np.float32)
    tl = int(0.09 * SR)
    tt = np.arange(tl) / SR
    tec = (np.sin(2 * np.pi * 3100 * tt) * np.exp(-tt * 90) + np.sin(2 * np.pi * 1700 * tt) * np.exp(-tt * 60) * 0.5
           + noise(tl, 3) * np.exp(-tt * 260) * 0.4).astype(np.float32)
    for s in (0.0, 0.42, 0.9):
        i = int(s * SR)
        out[i:i + tl] += tec
    return _norm(out)


SFX_EXTRA = dict(galo=s_galo, galo_longe=s_galo_longe, grama=s_grama, assoalho=s_assoalho, unha=s_unha)
GAIN_EXTRA = dict(galo=0.14, galo_longe=0.1, grama=0.25, assoalho=0.25, unha=0.3)
