# -*- coding: utf-8 -*-
"""ElevenLabs Voice Design: cria vozes novas (só suas) a partir de uma descrição, para ter sotaque brasileiro nativo.

Uso:
    python voice_design.py criar "<descrição em inglês>" <nome_curto>   # gera prévias (mp3) e guarda os IDs
    python voice_design.py salvar <nome_curto> <n>                     # transforma a prévia n em voz da sua conta
"""
import base64
import json
import os
import sys

import requests

from teste_elevenlabs import API, AQUI, erro, h

PREVIA = ("Toda noite, às três e três da manhã, alguma coisa passa assobiando pela minha rua. "
          "O som começa fraco, lá perto da casa dos Carson... passa pela nossa casa... e some no beco sem saída.")


def criar(desc, nome):
    corpo = {"voice_description": desc, "text": PREVIA}
    r = requests.post(f"{API}/v1/text-to-voice/design", headers=h(), json=corpo, timeout=180)
    if not r.ok:
        erro(r)
    d = r.json()
    ids = []
    for i, p in enumerate(d.get("previews", []), 1):
        out = os.path.join(AQUI, f"design_{nome}_{i}.mp3")
        open(out, "wb").write(base64.b64decode(p["audio_base_64"]))
        ids.append(p["generated_voice_id"])
        print(f"prévia {i}: {out} ({p.get('duration_secs', '?')} s)")
    json.dump({"desc": desc, "ids": ids}, open(os.path.join(AQUI, f"design_{nome}.json"), "w"))


def salvar(nome, n):
    info = json.load(open(os.path.join(AQUI, f"design_{nome}.json")))
    corpo = {"voice_name": f"{nome} (Caso Assombrado)", "voice_description": info["desc"],
             "generated_voice_id": info["ids"][int(n) - 1]}
    r = requests.post(f"{API}/v1/text-to-voice", headers=h(), json=corpo, timeout=60)
    if not r.ok:
        erro(r)
    print("voz salva:", r.json().get("voice_id"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "criar":
        criar(a[1], a[2])
    elif len(a) >= 3 and a[0] == "salvar":
        salvar(a[1], a[2])
    else:
        print(__doc__)
