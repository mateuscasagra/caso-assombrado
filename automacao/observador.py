# -*- coding: utf-8 -*-
"""Observador do limite do Claude: roda a cada 30 min no GitHub Actions (fora do Claude, que sem limite não roda).

A sessão do Claude na nuvem não consegue ler quanto resta do próprio limite. Então o observador olha o efeito:
- a rodada do Claude dá sinal de vida a cada etapa (`canal.py rodada ...` -> automacao/estado_rodada.json);
- se há vaga por fazer (`canal.py faltando`, menos as em erro) e a rodada morreu (sem sinal há mais de 120 min
  e sem "fim") ou nenhuma rodada terminou hoje, o limite acabou no meio (ou a rodada nem começou).
  O observador religa a rotina do Claude pela API. Fora das 03:50–04:40 (a rotina diária começa às 04:00).
- Enquanto o limite estiver esgotado, a tentativa é recusada na hora, sem gastar nada; ele tenta de novo
  a cada hora (`ESPERA_MIN`). Assim que o limite vira, a rotina volta e continua de onde parou
  (cada etapa já fica no git).

Uso: python automacao/observador.py [--seco]   (--seco: só diz o que faria, não dispara)
Variáveis: CLAUDE_ROTINA_TOKEN (token da API da rotina, criado em claude.ai/code/routines);
           o id da rotina fica em config.json -> observador.rotina_id.
"""
import datetime as dt
import json
import os
import sys

import canal

CFG = canal.CFG.get("observador", {})
ESPERA_MIN = CFG.get("espera_entre_disparos_min", 60)
URL = "https://api.anthropic.com/v1/claude_code/routines/{}/fire"
TEXTO = ("RETOMADA AUTOMÁTICA pelo observador do limite: a rodada anterior parou (limite do Claude ou falha). "
         "Siga o automacao/ORQUESTRADOR.md normalmente: `canal.py faltando` já inclui as vagas de hoje que ficaram "
         "pela metade. Aproveite o que já está no git; não refaça roteiro, curadoria ou narração prontos.")


def resumo(linhas):
    texto = "\n".join(linhas)
    print(texto)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(texto.replace("\n", "  \n") + "\n")


def decidir():
    """devolve (disparar: bool, motivo: str)"""
    if not CFG.get("ligado", True):
        return False, "observador desligado em config.json"
    agora = canal.agora()
    if dt.time(3, 50) <= agora.time() <= dt.time(4, 40):
        return False, "perto das 04:00: a rotina diária começa sozinha"
    pend = [v for v in canal.faltando() if v["status"] != "erro"]    # erro pede olho humano; religar não resolve
    if not pend:
        return False, "nenhuma vaga por fazer"
    e = canal.estado()
    if canal.rodada_viva(e):
        return False, f"rodada do Claude viva (último sinal {e.get('ultimo_sinal')}, etapa: {e.get('passo')})"
    if e.get("fim") and dt.datetime.fromisoformat(e["fim"]).date() == agora.date():
        fim = dt.datetime.fromisoformat(e["fim"])
        novas = [v for v in pend if (canal.ler(v["id"]) or {}).get("atualizado")
                 and dt.datetime.fromisoformat(canal.ler(v["id"])["atualizado"]) > fim]
        if not novas:
            return False, f"a rodada de hoje terminou normalmente às {e['fim']} (o que sobrou fica para a rotina das 04:00)"
        pend = novas    # trabalho novo depois do fim (ex.: o dono pediu para refazer um vídeo): religa
    ult = e.get("disparo_em")
    # a rodada disparada chegou a rodar (deu sinal depois do disparo)? então não há limite esgotado para esperar
    comecou_depois = ult and e.get("ultimo_sinal") and dt.datetime.fromisoformat(e["ultimo_sinal"]) >= dt.datetime.fromisoformat(ult)
    if ult and not comecou_depois and agora - dt.datetime.fromisoformat(ult) < dt.timedelta(minutes=ESPERA_MIN):
        return False, f"já religuei às {ult}; espero {ESPERA_MIN} min antes de tentar de novo"
    vagas = ", ".join(f"{v['id']} ({v['status'] or 'não começou'})" for v in pend)
    return True, f"rodada parada desde {e.get('ultimo_sinal') or 'nunca'} e há vagas por fazer: {vagas}"


def disparar():
    import requests
    token, rid = os.environ.get("CLAUDE_ROTINA_TOKEN", ""), CFG.get("rotina_id", "")
    if not (token and rid):
        return False, "falta o Secret CLAUDE_ROTINA_TOKEN ou observador.rotina_id no config.json"
    r = requests.post(URL.format(rid), timeout=60, json={"text": TEXTO}, headers={
        "Authorization": f"Bearer {token}",
        "anthropic-beta": "experimental-cc-routine-2026-04-01",
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json"})
    return r.ok, f"HTTP {r.status_code}: {r.text[:300]}"


def main():
    seco = "--seco" in sys.argv
    linhas = [f"Observador do limite — {canal.agora():%d/%m/%Y %H:%M}"]
    vai, motivo = decidir()
    linhas.append(("RELIGAR: " if vai else "nada a fazer: ") + motivo)
    if vai and not seco and not (os.environ.get("CLAUDE_ROTINA_TOKEN") and CFG.get("rotina_id")):
        linhas.append("(sem o Secret CLAUDE_ROTINA_TOKEN: não dá para religar; veja automacao/LEIA-ME.md, seção 3a)")
        resumo(linhas)
        return
    if vai and not seco:
        ok, resp = disparar()
        linhas.append(("rotina religada. " if ok else "FALHOU ao religar. ") + resp)
        e = canal.estado()
        e["disparo_em"] = canal.agora().isoformat(timespec="seconds")
        e["disparo_resposta"] = resp[:200]
        canal.salvar_estado(e)
        resumo(linhas)
        if not ok:
            sys.exit(1)
        return
    resumo(linhas)


if __name__ == "__main__":
    main()
