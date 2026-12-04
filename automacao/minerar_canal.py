# -*- coding: utf-8 -*-
"""Mineração do próprio canal: resultado de cada vídeo e curva de retenção.

Uso: python automacao/minerar_canal.py
Grava:
  dados/canal/videos.json            métricas por vídeo (views, duração média, % assistida, inscritos, likes...)
  dados/canal/retencao/<id>.json     curva de retenção (100 pontos) + maiores quedas em segundos
  dados/RESUMO_CANAL.md              resumo legível para os agentes de mineração
  dados/canal/diario.json            inscritos ganhos/perdidos e views por dia (para o ritmo da meta)
  dados/META.md                      posição em relação à meta de monetização (automacao/meta.py)
  dados/calibracao.csv               retenção estimada pela curadoria x retenção real (para calibrar os curadores)
Os dados do YouTube Analytics chegam com ~2 dias de atraso.
"""
import datetime as dt
import json
import os
import re

import canal
import yt

DADOS = os.path.join(canal.RAIZ, "dados")


def seg_iso(d):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return 0
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return dd * 86400 + h * 3600 + mi * 60 + s


def videos_do_canal(api):
    ch = api.channels().list(part="contentDetails,snippet,statistics", mine=True).execute()["items"][0]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = api.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            break
    vids = []
    for k in range(0, len(ids), 50):
        r = api.videos().list(part="snippet,contentDetails,statistics,status", id=",".join(ids[k:k + 50])).execute()
        for v in r["items"]:
            dur = seg_iso(v["contentDetails"]["duration"])
            vids.append(dict(id=v["id"], titulo=v["snippet"]["title"], publicado=v["snippet"]["publishedAt"], duracao_s=dur,
                             tipo="short" if dur <= 180 else "longo",
                             privacidade=v["status"]["privacyStatus"],
                             views=int(v["statistics"].get("viewCount", 0)), likes=int(v["statistics"].get("likeCount", 0)),
                             comentarios=int(v["statistics"].get("commentCount", 0))))
    return ch, vids


def analytics(an, vids):
    ini = canal.CFG["youtube"]["inicio_canal"]
    fim = canal.hoje().isoformat()
    r = an.reports().query(ids="channel==MINE", startDate=ini, endDate=fim, dimensions="video", sort="-views", maxResults=200,
                           metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,likes,shares,comments").execute()
    cab = [c["name"] for c in r.get("columnHeaders", [])]
    por_id = {row[0]: dict(zip(cab[1:], row[1:])) for row in r.get("rows", [])}
    for v in vids:
        v.update(por_id.get(v["id"], {}))
    try:  # views válidas (engajadas), o critério do YPP para Shorts e o da meta dos longos
        r = an.reports().query(ids="channel==MINE", startDate=ini, endDate=fim, dimensions="video", sort="-views",
                               maxResults=200, metrics="views,engagedViews").execute()
        val = {row[0]: row[2] for row in r.get("rows", [])}
        for v in vids:
            v["engagedViews"] = val.get(v["id"], 0)
    except Exception as e:
        print(f"  aviso: engagedViews indisponível ({str(e)[:120]})")
    os.makedirs(os.path.join(DADOS, "canal", "retencao"), exist_ok=True)
    for v in vids:
        if v["privacidade"] != "public":
            continue
        try:
            rr = an.reports().query(ids="channel==MINE", startDate=ini, endDate=fim, dimensions="elapsedVideoTimeRatio",
                                    metrics="audienceWatchRatio,relativeRetentionPerformance", filters=f"video=={v['id']}").execute()
        except Exception as e:
            v["erro_retencao"] = str(e)[:200]
            continue
        curva = [dict(t=row[0], ratio=row[1], relativo=row[2]) for row in rr.get("rows", [])]
        if not curva:
            continue
        quedas = sorted(((curva[i - 1]["ratio"] - curva[i]["ratio"], curva[i]["t"]) for i in range(1, len(curva))), reverse=True)[:5]
        ret = dict(id=v["id"], titulo=v["titulo"], duracao_s=v["duracao_s"], curva=curva,
                   retido_5pct=next((c["ratio"] for c in curva if c["t"] >= 0.05), None),
                   retido_50pct=next((c["ratio"] for c in curva if c["t"] >= 0.5), None),
                   maiores_quedas=[dict(segundo=round(t * v["duracao_s"], 1), queda=round(q, 3)) for q, t in quedas if q > 0])
        v["retido_5pct"], v["retido_50pct"], v["maiores_quedas"] = ret["retido_5pct"], ret["retido_50pct"], ret["maiores_quedas"]
        json.dump(ret, open(os.path.join(DADOS, "canal", "retencao", f"{v['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return vids


def resumo(ch, vids):
    L = [f"# Resumo do canal ({canal.agora():%d/%m/%Y %H:%M})", "",
         f"Inscritos: {ch['statistics'].get('subscriberCount')} | Views totais: {ch['statistics'].get('viewCount')} | Vídeos: {len(vids)}", "",
         "| Tipo | Título | Publicado | Duração | Views | Duração média vista | % vista | Retido em 5% | Retido em 50% | Inscritos | Maiores quedas (s) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in sorted(vids, key=lambda v: v["publicado"], reverse=True):
        q = ", ".join(f"{x['segundo']}s (-{x['queda'] * 100:.0f}%)" for x in v.get("maiores_quedas", [])[:3])
        def pct(x):
            return f"{x * 100:.0f}%" if isinstance(x, (int, float)) else "-"
        dmv = f"{v['averageViewDuration']}s" if "averageViewDuration" in v else "-"
        pv = f"{v['averageViewPercentage']:.0f}%" if "averageViewPercentage" in v else "-"
        L.append(f"| {v['tipo']} | {v['titulo']} | {v['publicado'][:10]} | {v['duracao_s']}s | {v['views']} | {dmv} | "
                 f"{pv} | {pct(v.get('retido_5pct'))} | {pct(v.get('retido_50pct'))} | {v.get('subscribersGained', '-')} | {q} |")
    open(os.path.join(DADOS, "RESUMO_CANAL.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def diario(an, ch):
    ini = canal.CFG["youtube"]["inicio_canal"]
    r = an.reports().query(ids="channel==MINE", startDate=ini, endDate=canal.hoje().isoformat(), dimensions="day", sort="day",
                           metrics="views,subscribersGained,subscribersLost").execute()
    rows = r.get("rows", [])
    d = dict(inscritos_total=int(ch["statistics"].get("subscriberCount", 0)), dias=[x[0] for x in rows], views=[x[1] for x in rows],
             inscritos_liquidos=[x[2] - x[3] for x in rows])
    json.dump(d, open(os.path.join(DADOS, "canal", "diario.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def calibracao(vids):
    por_id = {v["id"]: v for v in vids}
    L = ["id_fila,video_id,tipo,nota_media,retencao_estimada_pct,retencao_real_pct,duracao_media_real_s"]
    for it in canal.todos():
        v = por_id.get(it.get("video_id"))
        cur = it.get("curadoria", {})
        if v and cur:
            L.append(f"{it['id']},{v['id']},{it['tipo']},{cur.get('nota_media', '')},{cur.get('retencao_media_pct', '')},"
                     f"{v.get('averageViewPercentage', '')},{v.get('averageViewDuration', '')}")
    open(os.path.join(DADOS, "calibracao.csv"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    api = yt.data_api()
    ch, vids = videos_do_canal(api)
    an = yt.analytics_api()
    vids = analytics(an, vids)
    os.makedirs(os.path.join(DADOS, "canal"), exist_ok=True)
    json.dump(vids, open(os.path.join(DADOS, "canal", "videos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    resumo(ch, vids)
    calibracao(vids)
    diario(an, ch)
    import meta
    meta.gravar(meta.de_mineracao())
    print(f"{len(vids)} vídeos minerados -> dados/RESUMO_CANAL.md")
