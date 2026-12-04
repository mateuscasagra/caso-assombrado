# -*- coding: utf-8 -*-
"""Roda UMA vez, no PC do dono, para autorizar o acesso ao canal.

1. Crie o "Cliente OAuth" (tipo App para computador) no Google Cloud. Se der para baixar o JSON, salve como
   automacao/segredos/client_secret.json. Se não der, o script pergunta o ID do cliente e a chave secreta.
2. python automacao/yt_autorizar.py   -> abre o navegador; entre com a conta DO CANAL e autorize.
3. O script grava automacao/segredos/token.json (fora do git) e diz o que copiar para os GitHub Secrets.
"""
import getpass
import json
import os

from google_auth_oauthlib.flow import InstalledAppFlow

from yt import ESCOPOS, SEGREDOS

cs = os.path.join(SEGREDOS, "client_secret.json")
if os.path.exists(cs):
    fluxo = InstalledAppFlow.from_client_secrets_file(cs, ESCOPOS)
else:
    print("Sem client_secret.json: cole os dados do cliente OAuth (Google Cloud -> Clientes).")
    cid = input("ID do cliente (termina em .apps.googleusercontent.com): ").strip()
    sec = getpass.getpass("Chave secreta do cliente (não aparece enquanto você cola; cole e dê Enter): ").strip()
    if not cid.endswith(".apps.googleusercontent.com") or not sec:
        raise SystemExit("ID do cliente ou chave secreta inválidos. Confira no Google Cloud e rode de novo.")
    fluxo = InstalledAppFlow.from_client_config({"installed": {
        "client_id": cid, "client_secret": sec,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"]}}, ESCOPOS)
cred = fluxo.run_local_server(port=0, access_type="offline", prompt="consent")
dados = dict(client_id=cred.client_id, client_secret=cred.client_secret, refresh_token=cred.refresh_token)
os.makedirs(SEGREDOS, exist_ok=True)
with open(os.path.join(SEGREDOS, "token.json"), "w", encoding="utf-8") as f:
    json.dump(dados, f, indent=2)
print("Autorizado. Token salvo em automacao/segredos/token.json (fora do git).")
print("Abra esse arquivo e copie cada valor para um GitHub Secret:")
print("  client_id -> YT_CLIENT_ID | client_secret -> YT_CLIENT_SECRET | refresh_token -> YT_REFRESH_TOKEN")
