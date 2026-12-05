# -*- coding: utf-8 -*-
"""SOM do episódio (quem escreve: o agente sonoplasta). EXEMPLO do modelo: o começo do Short "O Outro".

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
    0: dict(sfx=["click@0.1", "creak@0.25"]),
    1: dict(sfx=["steps@0.3~w:surpresa"]),
    2: dict(sfx=["sting@w:sua", "boom@w:sua"], music_off=True),
    "titulo": dict(sfx=["boom"]),
    4: dict(sfx=["creak@w:arrasta", "steps@w:Passos~w:corre", "steps@w:corre~end", "hit@w:corre"]),
    5: dict(sfx=["heartbeat@0", "sting@0.4"]),
}


def s_geladeira(dur=3.0):
    """exemplo de efeito novo: zumbido grave de geladeira (não usado no exemplo)"""
    t = np.arange(int(dur * SR)) / SR
    x = np.sin(2 * np.pi * 60 * t) * 0.6 + np.sin(2 * np.pi * 120 * t) * 0.3 + _bp(noise(len(t), 7), 80, 400) * 0.2
    return _norm((x * np.minimum(t / 0.3, 1)).astype(np.float32))


SFX_EXTRA = dict(geladeira=s_geladeira)
GAIN_EXTRA = dict(geladeira=0.15)
