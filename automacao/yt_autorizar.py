# -*- coding: utf-8 -*-
"""Roda UMA vez, no PC do dono, para autorizar o acesso ao canal.

1. Baixe o arquivo do "Cliente OAuth" (tipo App para computador) do Google Cloud e salve como
   automacao/segredos/client_secret.json
2. python automacao/yt_autorizar.py   -> abre o navegador; entre com a conta DO CANAL e autorize.
3. O script grava automacao/segredos/token.json (fora do git) e diz o que copiar para os GitHub Secrets.
"""
import json
import os

from google_auth_oauthlib.flow import InstalledAppFlow

from yt import ESCOPOS, SEGREDOS

cs = os.path.join(SEGREDOS, "client_secret.json")
if not os.path.exists(cs):
    raise SystemExit(f"Falta {cs} (veja automacao/LEIA-ME.md, passo do Google Cloud).")
cred = InstalledAppFlow.from_client_secrets_file(cs, ESCOPOS).run_local_server(port=0, access_type="offline", prompt="consent")
dados = dict(client_id=cred.client_id, client_secret=cred.client_secret, refresh_token=cred.refresh_token)
os.makedirs(SEGREDOS, exist_ok=True)
with open(os.path.join(SEGREDOS, "token.json"), "w", encoding="utf-8") as f:
    json.dump(dados, f, indent=2)
print("Autorizado. Token salvo em automacao/segredos/token.json (fora do git).")
print("Abra esse arquivo e copie cada valor para um GitHub Secret:")
print("  client_id -> YT_CLIENT_ID | client_secret -> YT_CLIENT_SECRET | refresh_token -> YT_REFRESH_TOKEN")
