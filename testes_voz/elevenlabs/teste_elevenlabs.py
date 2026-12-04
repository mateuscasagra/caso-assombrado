# -*- coding: utf-8 -*-
"""Teste de narração com a API do ElevenLabs (sem Dreamina).

A chave de acesso fica SÓ no arquivo .chave_elevenlabs (nesta pasta), uma linha, sem aspas.
O script nunca imprime a chave.

Uso:
    python teste_elevenlabs.py saldo                  # plano e caracteres restantes
    python teste_elevenlabs.py vozes                  # vozes em português do Brasil (biblioteca) + as suas
    python teste_elevenlabs.py adicionar <owner_id> <voice_id> "<nome>"   # copia uma voz da biblioteca pra sua conta
    python teste_elevenlabs.py gerar <voice_id> [modelo]   # gera a frase do Assobiador em mp3 (modelo: eleven_v3 padrão)
"""
import json
import os
import sys
import time

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
API = "https://api.elevenlabs.io"
TEXTO = "Toda noite, às três e três da manhã, alguma coisa passa assobiando pela minha rua."


def chave():
    k = os.environ.get("ELEVENLABS_API_KEY", "")
    for nome in (".chave_elevenlabs", ".chave_elevenlabs.txt"):       # o Bloco de Notas às vezes põe .txt no final
        p = os.path.join(AQUI, nome)
        if not k and os.path.exists(p):
            k = open(p, encoding="utf-8-sig").read().strip()
    if not k:
        sys.exit("Falta a chave: crie o arquivo .chave_elevenlabs nesta pasta com a sua API key (uma linha).")
    return k


def h():
    return {"xi-api-key": chave(), "Accept": "application/json"}


def erro(r):
    try:
        d = r.json()
        det = d.get("detail", d)
        msg = det.get("message") if isinstance(det, dict) else det
    except Exception:
        msg = r.text[:300]
    sys.exit(f"ERRO {r.status_code}: {msg}")


def saldo():
    r = requests.get(f"{API}/v1/user/subscription", headers=h(), timeout=30)
    if not r.ok:
        erro(r)
    d = r.json()
    usados, limite = d.get("character_count", 0), d.get("character_limit", 0)
    print(f"plano: {d.get('tier')} | caracteres usados {usados} de {limite} (restam {limite - usados})")
    if d.get("next_character_count_reset_unix"):
        print("renova em:", time.strftime("%d/%m/%Y", time.localtime(d["next_character_count_reset_unix"])))


def vozes():
    r = requests.get(f"{API}/v1/shared-voices", headers=h(), timeout=30,
                     params={"page_size": 30, "language": "pt", "accent": "brazilian", "sort": "trending"})
    if not r.ok:
        erro(r)
    print("== biblioteca: português do Brasil ==")
    for v in r.json().get("voices", []):
        print(f"- {v.get('name')} | {v.get('gender')} {v.get('age')} | {v.get('use_case')} | {(v.get('descriptive') or '')}"
              f"\n    owner={v.get('public_owner_id')} voice={v.get('voice_id')}")
    r = requests.get(f"{API}/v1/voices", headers=h(), timeout=30)
    if not r.ok:
        erro(r)
    print("\n== na sua conta ==")
    for v in r.json().get("voices", []):
        print(f"- {v.get('name')} | {v.get('category')} | voice={v.get('voice_id')}")


def adicionar(owner, voice, nome):
    r = requests.post(f"{API}/v1/voices/add/{owner}/{voice}", headers=h(), json={"new_name": nome}, timeout=30)
    if not r.ok:
        erro(r)
    print("adicionada:", r.json())


def gerar(voice, modelo="eleven_v3", texto=None, sufixo=""):
    corpo = {"text": texto or TEXTO, "model_id": modelo, "language_code": "pt"}
    if modelo != "eleven_v3":
        corpo["voice_settings"] = {"stability": 0.4, "similarity_boost": 0.8, "style": 0.35}
    url = f"{API}/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
    r = requests.post(url, headers={**h(), "Accept": "audio/mpeg"}, json=corpo, timeout=120)
    if r.status_code == 422 and "language" in r.text:          # modelo que não aceita language_code
        corpo.pop("language_code")
        r = requests.post(url, headers={**h(), "Accept": "audio/mpeg"}, json=corpo, timeout=120)
    if not r.ok:
        erro(r)
    out = os.path.join(AQUI, f"assobiador_{modelo}_{voice[:6]}{sufixo}.mp3")
    open(out, "wb").write(r.content)
    print("salvo:", out, f"({len(r.content) // 1024} KB)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "saldo":
        saldo()
    elif a[0] == "vozes":
        vozes()
    elif a[0] == "adicionar" and len(a) >= 4:
        adicionar(a[1], a[2], a[3])
    elif a[0] == "gerar" and len(a) >= 2:
        gerar(a[1], a[2] if len(a) > 2 else "eleven_v3", a[3] if len(a) > 3 else None, a[4] if len(a) > 4 else "")
    else:
        print(__doc__)
