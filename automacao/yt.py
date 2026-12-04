# -*- coding: utf-8 -*-
"""Acesso ao YouTube (Data API v3 + Analytics API v2) com a conta do canal.

As credenciais vêm de variáveis de ambiente (GitHub Secrets) ou de automacao/segredos/token.json (PC do dono):
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Gere o refresh token uma vez com:  python automacao/yt_autorizar.py
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
SEGREDOS = os.path.join(AQUI, "segredos")
ESCOPOS = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def credenciais():
    from google.oauth2.credentials import Credentials
    cid, sec, rt = (os.environ.get(k, "") for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    tok = os.path.join(SEGREDOS, "token.json")
    if not (cid and sec and rt) and os.path.exists(tok):
        d = json.load(open(tok, encoding="utf-8"))
        cid, sec, rt = d["client_id"], d["client_secret"], d["refresh_token"]
    if not (cid and sec and rt):
        raise SystemExit("Sem credenciais do YouTube (YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN).")
    return Credentials(None, refresh_token=rt, client_id=cid, client_secret=sec,
                       token_uri="https://oauth2.googleapis.com/token", scopes=ESCOPOS)


def tem_credenciais():
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")) or \
        os.path.exists(os.path.join(SEGREDOS, "token.json"))


def data_api():
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=credenciais(), cache_discovery=False)


def analytics_api():
    from googleapiclient.discovery import build
    return build("youtubeAnalytics", "v2", credentials=credenciais(), cache_discovery=False)
