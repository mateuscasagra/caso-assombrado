# -*- coding: utf-8 -*-
"""SOM do episódio "Trinta e oito entraram" (sonoplasta).
"""
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401

SONS = {
    0: dict(sfx=["sirene@0.0", "wind@0.6"]),
    1: dict(sfx=["wind@0.2", "farfalha@w:presente", "click@w:yasmin", "wind@w:sete+0.1"]),
    2: dict(sfx=["wind@0.2", "steps@w:amigo", "heartbeat@w:vinte-0.1", "boom@w:vinte"], music_off=False),
    3: dict(sfx=["steps@0.3", "creak@w:vira", "heartbeat@w:responde", "sting@end-0.7"], music_off=True),
    4: dict(sfx=["ventilador@0.0~w:acendem", "click@w:apagam", "hit@w:acendem", "wind@w:sussurra",
                 "sting@end-0.4"], music_off=True),
    5: dict(sfx=["heartbeat@0.2", "wind@0.5"]),
}


def s_geladeira(dur=3.0):
    """exemplo de efeito novo: zumbido grave de geladeira (não usado no exemplo)"""
    t = np.arange(int(dur * SR)) / SR
    x = np.sin(2 * np.pi * 60 * t) * 0.6 + np.sin(2 * np.pi * 120 * t) * 0.3 + _bp(noise(len(t), 7), 80, 400) * 0.2
    return _norm((x * np.minimum(t / 0.3, 1)).astype(np.float32))


SFX_EXTRA = dict(geladeira=s_geladeira)
GAIN_EXTRA = dict(geladeira=0.15)
