# -*- coding: utf-8 -*-
"""Efeitos sonoros REAIS do Short do Chupa-Cabra, gerados pelo ElevenLabs (Sound Effects, /v1/sound-generation).
Uso do plano pago: livre de royalties. A chave fica em ../testes_voz/elevenlabs/.chave_elevenlabs(.txt) e nunca é impressa.
Uso: python gerar_sfx.py [nome ...]   (gera só os que faltam em sfx/)"""
import os
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sfx")
os.makedirs(OUT, exist_ok=True)

SONS = {
    "latidos": ("Two farm dogs barking aggressively at night outdoors, mixed big and small dog, alarmed, continuous barking, realistic", 6.0),
    "choro": ("A scared dog whimpering and whining, crying softly, frightened, close, realistic", 4.0),
    "rosnado": ("Deep menacing animal growl, a wild beast snarling low and slow, guttural, horror, realistic", 4.0),
    "chiado": ("Creepy creature hissing from a rooftop at night, raspy reptilian hiss with clicking, horror, realistic", 3.0),
    "arranhao": ("Heavy claws scratching and clawing violently at a wooden door from outside, wood splintering, door rattling, horror", 6.0),
    "correria": ("Two people running fast on dirt and wooden porch, a wooden door slammed shut and a heavy latch bolted", 3.0),
}


def chave():
    pasta = os.path.join(HERE, "..", "testes_voz", "elevenlabs")
    for nome in (".chave_elevenlabs", ".chave_elevenlabs.txt"):
        p = os.path.join(pasta, nome)
        if os.path.exists(p):
            k = open(p, encoding="utf-8-sig").read().strip()
            if k:
                return k
    return os.environ.get("ELEVENLABS_API_KEY", "")


def main():
    so = sys.argv[1:]
    k = chave()
    for nome, (texto, dur) in SONS.items():
        if so and nome not in so:
            continue
        out = os.path.join(OUT, nome + ".mp3")
        if os.path.exists(out):
            continue
        r = requests.post("https://api.elevenlabs.io/v1/sound-generation", headers={"xi-api-key": k},
                          json={"text": texto, "duration_seconds": dur, "prompt_influence": 0.5}, timeout=180)
        if not r.ok:
            print("erro", nome, r.status_code, r.text[:300])
            continue
        open(out, "wb").write(r.content)
        print("ok", nome, f"{len(r.content) // 1024} KB")


if __name__ == "__main__":
    main()
