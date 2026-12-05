# -*- coding: utf-8 -*-
"""SOM do episódio (quem escreve: o agente sonoplasta). Short "As pegadas do meu irmão".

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
    0: dict(sfx=["crickets@0", "click@2.2"]),
    1: dict(sfx=["crickets@0", "steps@w:Eu~end", "respira@w:corri+0.3"]),
    2: dict(sfx=["wind@0", "crickets@w:segui", "respira@w:mesmo"], music_off=True),
    3: dict(sfx=["mato@w:esquerda", "assobio@w:trás+0.7", "asas@w:trás+0.9", "farfalha@w:Aqui"]),
    4: dict(sfx=["steps@0.2~w:Achei", "heartbeat@w:Tranquilo", "sting@w:alguém", "boom@w:alguém"], music_off=True),
    5: dict(sfx=["heartbeat@0", "assobio@end-1.6", "sting@end-1.0"], music_off=True),
    6: dict(sfx=["assobio@w:segue~w:Assombrado"]),
}


def s_assobio(dur=2.0):
    """assobio fino e curto que sobe e desce"""
    t = np.arange(int(dur * SR)) / SR
    f = 2300 + 500 * np.sin(np.pi * t / dur) + 25 * np.sin(2 * np.pi * 6 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(t / 0.15, 1) * np.minimum((dur - t) / 0.3, 1)
    return _norm(x.astype(np.float32))


def s_asas(dur=1.4):
    """revoada: pancadas rapidas de asas"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = _bp(noise(n, 5), 300, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 13 * t)) ** 2
    return _norm((x * np.minimum(t / 0.1, 1) * np.exp(-t / 0.7)).astype(np.float32))


SFX_EXTRA = dict(assobio=s_assobio, asas=s_asas)
GAIN_EXTRA = dict(assobio=0.12, asas=0.18)
