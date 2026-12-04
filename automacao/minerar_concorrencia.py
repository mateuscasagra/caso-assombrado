# -*- coding: utf-8 -*-
"""Mineração da concorrência: últimos vídeos de cada canal concorrente (config.json -> concorrentes) e quanto rendem por dia.

Uso: python automacao/minerar_concorrencia.py
Grava dados/concorrencia.json e dados/RESUMO_CONCORRENCIA.md. Gasta ~3 unidades de cota da API por canal.
A pesquisa base (perfil de cada canal, horários, lições) está em pesquisa/canais_gringos_novos.md.
"""
import datetime as dt
import json
import os

import canal
import yt
from minerar_canal import DADOS, seg_iso


def minerar():
    api = yt.data_api()
    agora = dt.datetime.now(dt.timezone.utc)
    canais = []
    for h in canal.CFG["concorrentes"]:
        r = api.channels().list(part="snippet,statistics,contentDetails", forHandle=h).execute().get("items", [])
        if not r:
            canais.append(dict(handle=h, erro="não encontrado"))
            continue
        ch = r[0]
        try:
            its = api.playlistItems().list(part="contentDetails", playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"],
                                           maxResults=30).execute()["items"]
        except Exception as e:  # canal sem vídeos públicos ou lista de uploads oculta
            canais.append(dict(handle=h, nome=ch["snippet"]["title"], inscritos=ch["statistics"].get("subscriberCount"),
                               erro=f"sem lista de vídeos ({str(e)[:80]})"))
            continue
        ids = [i["contentDetails"]["videoId"] for i in its]
        vids = []
        for v in api.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute().get("items", []) if ids else []:
            pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            dias = max((agora - pub).total_seconds() / 86400, 0.5)
            views = int(v["statistics"].get("viewCount", 0))
            dur = seg_iso(v["contentDetails"]["duration"])
            vids.append(dict(id=v["id"], titulo=v["snippet"]["title"], publicado=v["snippet"]["publishedAt"], duracao_s=dur,
                             tipo="short" if dur <= 180 else "longo", views=views, views_dia=round(views / dias),
                             likes=int(v["statistics"].get("likeCount", 0)), comentarios=int(v["statistics"].get("commentCount", 0))))
        canais.append(dict(handle=h, nome=ch["snippet"]["title"], inscritos=ch["statistics"].get("subscriberCount"),
                           views_total=ch["statistics"].get("viewCount"), videos=vids))
    return canais


def resumo(canais):
    L = [f"# Concorrência ({canal.agora():%d/%m/%Y %H:%M})", "", "Base qualitativa: `pesquisa/canais_gringos_novos.md`.", ""]
    todos = [dict(v, canal=c["nome"]) for c in canais if "videos" in c for v in c["videos"]]
    for tipo in ("longo", "short"):
        L += [f"## Top 15 {tipo}s por views/dia (últimos 30 vídeos de cada canal)", "", "| Canal | Título | Duração | Views | Views/dia | Publicado |", "|---|---|---|---|---|---|"]
        for v in sorted((v for v in todos if v["tipo"] == tipo), key=lambda v: -v["views_dia"])[:15]:
            L.append(f"| {v['canal']} | {v['titulo']} | {v['duracao_s'] // 60}:{v['duracao_s'] % 60:02d} | {v['views']} | {v['views_dia']} | {v['publicado'][:10]} |")
        L.append("")
    L += ["## Canais", ""]
    for c in canais:
        L.append(f"- **{c.get('nome', c['handle'])}** ({c['handle']}): {c.get('inscritos', '?')} inscritos" + (f" — {c['erro']}" if "erro" in c else ""))
    open(os.path.join(DADOS, "RESUMO_CONCORRENCIA.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    cs = minerar()
    os.makedirs(DADOS, exist_ok=True)
    json.dump(cs, open(os.path.join(DADOS, "concorrencia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    resumo(cs)
    print(f"{len(cs)} canais -> dados/RESUMO_CONCORRENCIA.md")
