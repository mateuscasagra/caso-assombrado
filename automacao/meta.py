# -*- coding: utf-8 -*-
"""Meta de monetização: onde o canal está em relação à meta do dono (config.json -> meta) e o que está travando.

Uso:
  python automacao/meta.py                    usa a mineração do dia (dados/canal/videos.json + dados/canal/diario.json)
  python automacao/meta.py --painel <arq>     usa o JSON que o painel de métricas do dono (no PC dele) exporta
Grava dados/META.md, que os agentes leem antes de qualquer roteiro, capa ou briefing.
O minerar_canal.py roda isto sozinho no fim.

Meta (decisão do dono, 04/12/2026): monetizar em 3 meses = 1.000 inscritos e 4.000 h de longos.
Para isso: 10 inscritos/dia, 3 longos/semana com 2.500 views válidas cada e retenção (% vista) de 36%.
"""
import datetime as dt
import json
import os
import statistics
import sys

import canal

DADOS = os.path.join(canal.RAIZ, "dados")
M = canal.CFG["meta"]


def _data(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).date()


def de_mineracao():
    vids = json.load(open(os.path.join(DADOS, "canal", "videos.json"), encoding="utf-8"))
    p = os.path.join(DADOS, "canal", "diario.json")
    diario = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    out = []
    for v in vids:
        if v.get("privacidade") != "public":
            continue
        out.append(dict(id=v["id"], titulo=v["titulo"], tipo=v["tipo"], publicado=_data(v["publicado"]), duracao_s=v["duracao_s"],
                        views=v.get("views", 0), validas=v.get("engagedViews"), pct_vista=v.get("averageViewPercentage"),
                        vista_s=v.get("averageViewDuration"), horas=(v.get("estimatedMinutesWatched") or 0) / 60,
                        inscritos=v.get("subscribersGained")))
    return dict(fonte="mineração do dia", inscritos=diario.get("inscritos_total"), subs_dia=diario.get("inscritos_liquidos", []),
                ultimo_dia=diario.get("dias", [None])[-1] if diario.get("dias") else None, videos=out)


def de_painel(arq):
    j = json.load(open(arq, encoding="utf-8"))
    out = []
    for v in j["videos"]:
        if v.get("privacidade") != "public":
            continue
        out.append(dict(id=v["id"], titulo=v["titulo"], tipo=v["tipo"], publicado=_data(v["publicado"]), duracao_s=v["duracao_s"],
                        views=v["views"], validas=v["validas"], pct_vista=v["pct_vista"], vista_s=v["duracao_media"],
                        horas=v["horas"], inscritos=v["inscritos"]))
    s = j.get("serie", {})
    return dict(fonte=f"painel do dono ({j.get('lido_em', '?')})", inscritos=j["canal"]["inscritos"],
                subs_dia=s.get("inscritos_liq", []), ultimo_dia=j.get("ultimo_dia_dados"), videos=out)


def media(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return statistics.mean(xs) if xs else None


def f(x, casas=0, suf=""):
    return "-" if x is None else f"{x:,.{casas}f}{suf}".replace(",", "X").replace(".", ",").replace("X", ".")


def situacao(atual, alvo):
    if atual is None:
        return "sem dado"
    r = atual / alvo if alvo else 0
    return "OK" if r >= 1 else ("perto" if r >= 0.7 else ("atrás" if r >= 0.3 else "MUITO ATRÁS"))


def analisar(d):
    hoje = canal.hoje()
    ini, fim = dt.date.fromisoformat(M["inicio"]), dt.date.fromisoformat(M["prazo"])
    restam = max((fim - hoje).days, 1)
    idade_min = M.get("idade_minima_dias", 3)
    maduros = [v for v in d["videos"] if (hoje - v["publicado"]).days >= idade_min]
    longos = [v for v in maduros if v["tipo"] == "longo"]
    shorts = [v for v in maduros if v["tipo"] == "short"]
    ult = sorted(longos, key=lambda v: v["publicado"])[-6:]          # tendência: os 6 longos mais recentes já maduros

    subs7 = d["subs_dia"][-7:]
    ritmo_subs = media(subs7)
    precisa_subs = (M["inscritos"] - d["inscritos"]) / restam if d["inscritos"] is not None else None
    alvo_subs = max(M["inscritos_por_dia"], precisa_subs or 0)

    val_longo = media([v["validas"] for v in ult])
    ret_longo = media([v["pct_vista"] for v in ult])
    dur_longo = media([v["duracao_s"] for v in ult])
    horas_tot = sum(v["horas"] for v in d["videos"] if v["tipo"] == "longo")
    precisa_horas = (M["horas_longos"] - horas_tot) / restam
    longos_7d = sum(1 for v in d["videos"] if v["tipo"] == "longo" and (hoje - v["publicado"]).days < 7)

    sv = [v for v in shorts if v["views"]]
    views_short = media([v["views"] for v in sv])
    insc_mil = (sum(v["inscritos"] or 0 for v in sv) / sum(v["views"] for v in sv) * 1000) if sv else None
    shorts_dia_para_subs = (alvo_subs / (insc_mil / 1000) / views_short) if insc_mil and views_short else None

    # horas que um longo dá no alvo: 2.500 válidas x duração x 36%
    dur_alvo = max(dur_longo or 0, canal.CFG["agenda"]["longo"]["min_segundos"])
    horas_por_longo_alvo = M["validas_por_longo"] * dur_alvo * M["retencao_longo_pct"] / 100 / 3600
    horas_no_prazo = horas_tot + horas_por_longo_alvo * M["longos_por_semana"] * restam / 7

    L = [f"# Meta de monetização: posição em {hoje:%d/%m/%Y}", "",
         f"Fonte: {d['fonte']}; Analytics até {d['ultimo_dia'] or '?'}. Prazo: {fim:%d/%m/%Y} (faltam {restam} dias). "
         f"Médias de vídeos com {idade_min}+ dias no ar; longos = os {len(ult)} mais recentes.", "",
         "| Indicador | Meta | Atual | Situação |", "|---|---|---|---|",
         f"| Inscritos por dia (média 7 d) | {f(alvo_subs, 1)} | {f(ritmo_subs, 1)} | {situacao(ritmo_subs, alvo_subs)} |",
         f"| Inscritos no total | {M['inscritos']} | {f(d['inscritos'])} | faltam {f(M['inscritos'] - (d['inscritos'] or 0))} |",
         f"| Views válidas por longo | {f(M['validas_por_longo'])} | {f(val_longo)} | {situacao(val_longo, M['validas_por_longo'])} |",
         f"| Retenção dos longos (% vista) | {M['retencao_longo_pct']}% | {f(ret_longo, 1, '%')} | {situacao(ret_longo, M['retencao_longo_pct'])} |",
         f"| Duração dos longos | ≥ {canal.CFG['agenda']['longo']['min_segundos'] // 60} min | {f((dur_longo or 0) / 60, 1, ' min')} | {situacao(dur_longo, canal.CFG['agenda']['longo']['min_segundos'])} |",
         f"| Longos publicados (últimos 7 d) | {M['longos_por_semana']} | {longos_7d} | {situacao(longos_7d, M['longos_por_semana'])} |",
         f"| Horas de longos (total) | {M['horas_longos']} | {f(horas_tot, 1)} | precisa {f(precisa_horas, 1)} h/dia daqui pra frente |", "",
         "## Contas", "",
         f"- Um longo no alvo ({M['validas_por_longo']} válidas x {f(dur_alvo / 60, 1)} min x {M['retencao_longo_pct']}%) dá ~{f(horas_por_longo_alvo)} h. "
         f"Com {M['longos_por_semana']} por semana até o prazo: ~{f(horas_no_prazo)} h de {M['horas_longos']}"
         f" ({'fecha' if horas_no_prazo >= M['horas_longos'] else 'NÃO fecha: precisa de longos maiores ou mais views'}).",
         f"- Shorts: {f(views_short)} views por Short e {f(insc_mil, 1)} inscritos a cada 1.000 views. Para {f(alvo_subs, 1)} inscritos/dia "
         f"só com Shorts: ~{f(shorts_dia_para_subs, 1)} Shorts por dia nesse nível (ou mais views/inscritos por Short).",
         f"- Longos hoje dão {f(media([v['inscritos'] for v in ult]), 1)} inscritos cada.", ""]

    gaps = {"views dos longos": (val_longo or 0) / M["validas_por_longo"], "inscritos por dia": (ritmo_subs or 0) / alvo_subs,
            "retenção dos longos": (ret_longo or 0) / M["retencao_longo_pct"], "ritmo de longos": longos_7d / M["longos_por_semana"]}
    gargalo = min(gaps, key=gaps.get)
    L += [f"## Gargalo: **{gargalo}** ({f(gaps[gargalo] * 100)}% da meta)", "", "## Prioridades de hoje (seguir na ordem)", ""]
    if gaps["ritmo de longos"] < 1:
        L.append(f"- **Ritmo:** só {longos_7d} longo(s) em 7 dias. Vaga de longo vem antes de vaga de Short na produção.")
    if gaps["views dos longos"] < 0.7:
        L.append("- **Distribuição dos longos:** quase ninguém chega neles. (1) Tema do longo = versão completa de um Short do canal "
                 "que foi bem (acima da mediana de views ou de inscritos/1.000). (2) Mais inscritos = longos no feed de quem se inscreveu: "
                 "os Shorts continuam feitos para viralizar, e todo Short aponta para o último longo no 'vídeo relacionado' (campo `relacionado` na fila). (3) Capa e título para clique na "
                 "página inicial: rosto com emoção forte + ameaça visível, título com a pergunta que o vídeo responde.")
    if gaps["retenção dos longos"] < 1:
        L.append(f"- **Retenção dos longos ({f(ret_longo, 1, '%')} → {M['retencao_longo_pct']}%):** os primeiros 30 s decidem. "
                 "Perigo na tela em 2 s, sem cartão de título, sem contexto falado antes do primeiro mistério (antes de 30 s), "
                 "virada a cada 60–90 s, nenhuma fala de mais de 8 s sem imagem nova. Ver `dados/briefing/<hoje>/retencao.md`.")
    if dur_longo and dur_longo < canal.CFG["agenda"]["longo"]["min_segundos"]:
        L.append(f"- **Duração:** os longos têm {f(dur_longo / 60, 1)} min. Mínimo de 8 min (mire 9–10): com retenção igual, "
                 "mais minutos = mais horas.")
    if gaps["inscritos por dia"] < 1:
        L.append("- **Inscritos (vêm dos Shorts):** todo Short é feito para viralizar, nunca para só divulgar longo. Temas que mais trazem "
                 "inscritos por 1.000 views (tabela abaixo) têm prioridade; todo vídeo termina com a pergunta + \"segue o Caso Assombrado\" (≤ 4 s).")
    L += ["", "## Vídeos (3+ dias no ar)", "", "| Tipo | Título | Views | Válidas | % vista | Inscritos | Inscritos/1.000 |", "|---|---|---|---|---|---|---|"]
    for v in sorted(maduros, key=lambda v: (-(v["inscritos"] or 0), -v["views"])):
        L.append(f"| {v['tipo']} | {v['titulo'][:70]} | {v['views']} | {f(v['validas'])} | {f(v['pct_vista'], 0, '%')} | "
                 f"{f(v['inscritos'])} | {f((v['inscritos'] or 0) / max(v['views'], 1) * 1000, 1)} |")
    return "\n".join(L) + "\n"


def gravar(d):
    txt = analisar(d)
    open(os.path.join(DADOS, "META.md"), "w", encoding="utf-8").write(txt)
    return txt


if __name__ == "__main__":
    a = sys.argv[1:]
    print(gravar(de_painel(a[1]) if a[:1] == ["--painel"] else de_mineracao()))
