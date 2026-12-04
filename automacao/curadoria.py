# -*- coding: utf-8 -*-
"""Decide o destino de um roteiro a partir das respostas dos curadores cegos (regra em config.json -> curadoria).

Uso: python automacao/curadoria.py <id> <rodada>
Lê eps/<id>/curadoria/rodada-<rodada>.json (lista com o JSON de cada curador), grava o resultado no item da fila e imprime:
  APROVADO   média >= 7 e menos de 2 curadores abaixo de 6
  REVISAR    reprovado, mas ainda há rodada de revisão disponível
  DESCARTADO reprovado na última rodada (o roteirista começa outro roteiro)
"""
import json
import os
import statistics
import sys

import canal


def decidir(id_, rodada):
    regra = canal.CFG["curadoria"]
    pasta = os.path.join(canal.RAIZ, "eps", id_, "curadoria")
    notas_cur = json.load(open(os.path.join(pasta, f"rodada-{rodada}.json"), encoding="utf-8"))
    if len(notas_cur) != regra["curadores"]:
        sys.exit(f"esperava {regra['curadores']} curadores, vieram {len(notas_cur)}")
    notas = [float(c["nota"]) for c in notas_cur]
    media = round(statistics.mean(notas), 2)
    baixas = sum(n < regra["descartar_se_n_abaixo"]["nota"] for n in notas)
    reprovado = media < regra["descartar_media_abaixo"] or baixas >= regra["descartar_se_n_abaixo"]["n"]
    if not reprovado:
        decisao = "APROVADO"
    elif rodada < regra["max_rodadas"]:
        decisao = "REVISAR"
    else:
        decisao = "DESCARTADO"
    res = dict(rodada=rodada, notas=notas, nota_media=media, notas_baixas=baixas, decisao=decisao,
               retencao_media_pct=round(statistics.mean(float(c["retencao_estimada_pct"]) for c in notas_cur), 1),
               retencao_media_segundos=round(statistics.mean(float(c.get("retencao_estimada_segundos", 0)) for c in notas_cur)),
               quedas=[c.get("ponto_de_queda") for c in notas_cur], ajustes=[c.get("ajuste") for c in notas_cur])
    it = canal.ler(id_)
    if it:
        it["curadoria"] = res
        it.setdefault("curadoria_rodadas", []).append(res)
        canal.salvar(it)
    return res


if __name__ == "__main__":
    r = decidir(sys.argv[1], int(sys.argv[2]))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    print(r["decisao"])
