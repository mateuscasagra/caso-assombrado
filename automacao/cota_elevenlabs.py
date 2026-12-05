# -*- coding: utf-8 -*-
"""Quantos caracteres do ElevenLabs ainda sobram no mês (a chave nunca é impressa).

Uso: python automacao/cota_elevenlabs.py [caracteres_necessarios]
Sai com código 1 se não houver cota para os caracteres pedidos (o narrador então usa as vozes edge-tts).
"""
import datetime as dt
import json
import os
import sys

import requests

# Na nuvem o proxy exige o CA bundle; sem isso a consulta falhava e o narrador caía no edge-tts por engano.
_CA = "/root/.ccr/ca-bundle.crt"
if os.path.exists(_CA):
    os.environ.setdefault("REQUESTS_CA_BUNDLE", _CA)
    os.environ.setdefault("SSL_CERT_FILE", _CA)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def chave():
    k = os.environ.get("ELEVENLABS_API_KEY", "")
    for nome in (".chave_elevenlabs", ".chave_elevenlabs.txt"):
        p = os.path.join(RAIZ, "testes_voz", "elevenlabs", nome)
        if not k and os.path.exists(p):
            k = open(p, encoding="utf-8-sig").read().strip()
    return k


def cota():
    r = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": chave()}, timeout=30)
    r.raise_for_status()
    d = r.json()
    return dict(plano=d.get("tier"), usados=d["character_count"], limite=d["character_limit"],
                sobram=d["character_limit"] - d["character_count"],
                renova=dt.datetime.fromtimestamp(d.get("next_character_count_reset_unix", 0)).strftime("%d/%m/%Y"))


if __name__ == "__main__":
    if not chave():
        print(json.dumps(dict(erro="sem chave do ElevenLabs"), ensure_ascii=False))
        sys.exit(1)
    c = cota()
    precisa = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    c["precisa"], c["da"] = precisa, c["sobram"] >= precisa
    print(json.dumps(c, ensure_ascii=False))
    sys.exit(0 if c["da"] else 1)
