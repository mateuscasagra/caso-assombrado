# -*- coding: utf-8 -*-
"""Decide o destino da ANIMAÇÃO de um episódio a partir dos 3 curadores de animação (regra em config.json -> curadoria_animacao).

Uso: python automacao/curadoria_animacao.py <id> <rodada>
Lê eps/<id>/curadoria/animacao-rodada-<rodada>.json (lista com o JSON de cada curador), confere a narração
(onomatopeia lida pela voz) e grava o resultado no item da fila (campo curadoria_animacao). Imprime:
  APROVADO   mediana das notas >= 7 e nenhuma trava automática
  REFAZER    reprovado, ainda há rodada: o animador (e o narrador/sonoplasta, se for o caso) corrige os ajustes
  REPROVADO  reprovado na última rodada: o vídeo NÃO vai para o YouTube (status=erro)
O render (render_fila.py) só aceita item com curadoria_animacao.decisao == "APROVADO".
"""
import json
import os
import re
import statistics
import sys

import canal

REGRA = canal.CFG.get("curadoria_animacao", {"curadores": 3, "mediana_minima": 7.0, "max_rodadas": 3})

# onomatopeia escrita na fala: a voz lê como palavra ("tec tec tec" virou "tecnologia"). O som vem do sons.py.
ONOMATOPEIA = re.compile(r"\b(tec|toc|tic|tac|tum|bum|pum|nhec|crec|crac|crec|plim|trim|blim|ploc|tum|toc-toc|tic-tac|"
                         r"cof|zum|vrum|bip|nhac|chuá|chua|shh+|psiu|crr+|grr+|arr+)\b", re.I)


def onomatopeias(id_):
    """trechos de fala com onomatopeia (sinal de que um efeito sonoro foi escrito para a voz ler)"""
    p = os.path.join(canal.RAIZ, "eps", id_, "falas.py")
    if not os.path.exists(p):
        return []
    achados = []
    for n, ln in enumerate(open(p, encoding="utf-8"), 1):
        if ln.lstrip().startswith("#"):
            continue
        for m in re.finditer(r'\(\s*"(?!PAUSE)[^"]+"\s*,\s*"([^"]*)"', ln):
            if ONOMATOPEIA.search(m.group(1)):
                achados.append(f"falas.py:{n}: \"{m.group(1)[:80]}\"")
    return achados


def decidir(id_, rodada):
    pasta = os.path.join(canal.RAIZ, "eps", id_, "curadoria")
    cur = json.load(open(os.path.join(pasta, f"animacao-rodada-{rodada}.json"), encoding="utf-8"))
    if len(cur) != REGRA["curadores"]:
        sys.exit(f"esperava {REGRA['curadores']} curadores de animação, vieram {len(cur)}")
    notas = [float(c["nota"]) for c in cur]
    mediana = round(statistics.median(notas), 2)
    travas = [f"onomatopeia na narração (a voz lê como palavra; use efeito sonoro): {a}" for a in onomatopeias(id_)]
    reprovado = mediana < REGRA["mediana_minima"] or bool(travas)
    if not reprovado:
        decisao = "APROVADO"
    elif rodada < REGRA["max_rodadas"]:
        decisao = "REFAZER"
    else:
        decisao = "REPROVADO"
    ajustes = []
    for k, c in enumerate(cur, 1):
        for a in c.get("ajustes", []):
            ajustes.append(dict(a, curador=k))
    res = dict(rodada=rodada, notas=notas, mediana=mediana, decisao=decisao, travas=travas,
               ajustes=sorted(ajustes, key=lambda a: (a.get("gravidade") != "grave", str(a.get("tempo", "")))))
    it = canal.ler(id_)
    if it:
        it["curadoria_animacao"] = {k: res[k] for k in ("rodada", "notas", "mediana", "decisao", "travas")}
        it.setdefault("curadoria_animacao_rodadas", []).append(it["curadoria_animacao"])
        if decisao == "REPROVADO":
            it["status"] = "erro"
            it["erro"] = (f"animação reprovada pelos 3 curadores na rodada {rodada} (mediana {mediana} < "
                          f"{REGRA['mediana_minima']}): não vai para o YouTube. Ver eps/{id_}/curadoria/animacao-rodada-{rodada}.json")
            it.setdefault("historico", []).append([canal.agora().isoformat(timespec="seconds"), "erro"])
        canal.salvar(it)
    return res


if __name__ == "__main__":
    r = decidir(sys.argv[1], int(sys.argv[2]))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    print(r["decisao"])
