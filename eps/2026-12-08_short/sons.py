# -*- coding: utf-8 -*-
"""SOM do episódio (quem escreve: o agente sonoplasta). Short "O rapaz da festa junina" (Boto).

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
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401  (para sintetizar efeitos novos)

SONS = {
    # festa: estalos de fogueira so no comeco; sting grave em "nenhuma"
    0: dict(sfx=["estalo@0.2~w:festa", "estalo@w:chapéu+0.3~end"]),
    1: dict(sfx=["estalo@0.1~w:saído", "sting@w:nenhuma"]),
    # tia: respiracao curta dela; silencio antes de "tremia"
    2: dict(sfx=["respira@w:braço+0.1", "respira@w:chamar+0.2", "whoosh@w:tarde+0.2"]),
    # gota na mao; vertigem do forro volta no convite; silencio no "nome"
    3: dict(sfx=["gota@w:frente+0.3", "gota@w:Marina+0.6", "sting@w:nome+0.3"]),
    # rio: agua batendo, passos na areia mole, pingar que vira respiracao umida
    4: dict(sfx=["agua@0.2~w:sétima", "steps@w:passo~w:mole", "gota@w:Sete+0.4", "respira@w:sétima+0.3",
                 "agua@w:areia~end", "gota@w:molhados"]),
    # chapeu: silencio total, sopro do buraco, sting, mergulho
    5: dict(sfx=["sopro@w:buraco+0.1", "buraco@w:aberto~end", "sting@w:buraco+0.05",
                 "gritorosto@w:Respirando+0.25", "splash@end-1.1"], music_off=True),
    # porta: passos de volta, gotas acelerando, 3 batidas molhadas, corte seco
    6: dict(sfx=["steps@0.3~w:chapéu", "gotas@w:Às~w:Três", "knock3@w:Três+0.35", "tremor@w:Três+0.35", "gota@w:Três+1.7",
                 "gotas@w:devolvo~end-0.4"], music_off=True),
}


def s_estalo(dur=2.0):
    """estalos secos e esparsos de fogueira (sem chiado continuo)"""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(31)
    s = 0.1
    while s < dur - 0.1:
        k = int(rng.uniform(0.01, 0.03) * SR)
        c = _bp(noise(k, int(s * 1000)), 1500, 5000) * _env(k, 0.001, 0.01)
        i = int(s * SR)
        out[i:i + k] += c[: n - i] * rng.uniform(0.3, 1.0)
        s += rng.uniform(0.15, 0.6)
    return _norm(out)


def s_gota(dur=0.5):
    """uma gota pingando (tom curto descendente)"""
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 900 + 500 * np.exp(-t / 0.03)
    return _norm((np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.07)).astype(np.float32))


def s_agua(dur=3.0):
    """agua batendo no barranco: marolas graves e lentas (ondas, nao chiado)"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = _bp(noise(n, 77), 120, 700)
    ond = np.clip(np.sin(2 * np.pi * t / 1.7) , 0, 1) ** 3
    return _norm(x * ond.astype(np.float32) * np.minimum(t / 0.4, 1))


def s_buraco(dur=3.0):
    """respiracao umida do buraco, com gotas"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.clip(np.sin(2 * np.pi * t / 1.6), 0, 1) ** 2
    x = _bp(noise(n, 91), 400, 2800) * env.astype(np.float32)
    return _norm(x)


def s_gritorosto(dur=1.4):
    """grito agudo e rouco do rapaz: tom que sobe e treme, com harmonicos"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 700 + 900 * np.minimum(t / 0.5, 1) + 60 * np.sin(2 * np.pi * 38 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)
    x = x + 0.5 * _bp(noise(n, 5), 1500, 5000)
    return _norm((x * _env(n, 0.03, 0.5)).astype(np.float32))


def s_splash(dur=1.2):
    """mergulho: pancada de agua + borbulhos graves"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    a = _bp(noise(n, 12), 300, 4500) * np.exp(-t / 0.12)
    b = _bp(noise(n, 13), 80, 400) * np.exp(-t / 0.35)
    bolha = np.sin(2 * np.pi * np.cumsum(250 + 700 * t) / SR) * np.exp(-t / 0.15) * (t > 0.15)
    return _norm((a + 0.8 * b + 0.15 * bolha).astype(np.float32))


def s_tremor(dur=1.2):
    """porta tremendo no batente: estalos de madeira graves e rapidos"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = _bp(noise(n, 21), 90, 600) * (0.5 + 0.5 * np.sin(2 * np.pi * 24 * t)) ** 2 * np.exp(-t / 0.5)
    return _norm(x.astype(np.float32))


SFX_EXTRA = dict(estalo=s_estalo, gota=s_gota, agua=s_agua, buraco=s_buraco,
                 gritorosto=s_gritorosto, splash=s_splash, tremor=s_tremor)
GAIN_EXTRA = dict(estalo=0.12, gota=0.3, agua=0.2, buraco=0.2, gritorosto=0.15, splash=0.22, tremor=0.2)
