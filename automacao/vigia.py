# -*- coding: utf-8 -*-
"""Vigia independente do Claude: roda às 21:00 (GitHub Actions) e confere se a meta está garantida.

Uso: python automacao/vigia.py [--teste]
- Meta: todas as vagas de AMANHÃ precisam estar "agendado" (com video_id) no YouTube.
- Também confere se as vagas de HOJE saíram, e avisa (sem falhar) se a folga de depois de amanhã está atrasada.
- Se faltar algo: manda e-mail (se SMTP_* estiver configurado), escreve o resumo do Actions e sai com código 1
  (o GitHub também manda e-mail ao dono quando um workflow agendado falha).
Variáveis de e-mail: SMTP_HOST, SMTP_PORT (padrão 465), SMTP_USER, SMTP_PASS, ALERTA_PARA.
"""
import datetime as dt
import os
import smtplib
import sys
from email.message import EmailMessage

import canal

CAUSA = {
    None: "nem começou: a rotina do Claude não rodou ou o limite de uso do Claude acabou antes",
    "roteiro": "parou no roteiro: provável fim do limite do Claude",
    "curadoria": "parou na curadoria: provável fim do limite do Claude",
    "aprovado": "roteiro aprovado, produção não começou: provável fim do limite do Claude",
    "producao": "parou no meio da produção: provável fim do limite do Claude",
    "pronto_render": "pronto, esperando o render: confira o GitHub Actions",
    "renderizando": "render em andamento ou travado: confira o GitHub Actions",
    "renderizado": "renderizado mas não subiu pro YouTube: confira o GitHub Actions",
    "erro": "deu erro (veja o campo 'erro' no arquivo da fila)",
    "descartado": "roteiro descartado e nenhum outro aprovado a tempo",
}


def conferir_youtube(itens):
    """confirma no YouTube que os vídeos agendados existem (se houver credenciais)"""
    import yt
    if not yt.tem_credenciais():
        return []
    ids = [it["video_id"] for it in itens if it.get("video_id")]
    if not ids:
        return []
    achados = {v["id"]: v for v in yt.data_api().videos().list(part="status", id=",".join(ids)).execute().get("items", [])}
    probs = []
    for it in itens:
        v = achados.get(it.get("video_id"))
        if it.get("video_id") and not v:
            probs.append(f"{it['id']}: o vídeo {it['video_id']} não existe mais no YouTube")
        elif v and v["status"].get("uploadStatus") in ("failed", "rejected", "deleted"):
            probs.append(f"{it['id']}: o YouTube marcou o upload como {v['status']['uploadStatus']}")
    return probs


def checar():
    hj = canal.hoje()
    falhas, avisos, ok_itens = [], [], []
    for quando, d in (("hoje", hj), ("amanhã", hj + dt.timedelta(days=1))):
        for v in canal.vagas_do_dia(d) if canal.ativa(d) else []:
            it = canal.ler(v["id"])
            st = it["status"] if it else None
            if st in canal.PRONTOS:
                ok_itens.append(it)
            else:
                falhas.append(f"{quando} {v['hora']} ({v['tipo']}): {CAUSA.get(st, st)}")
    d2 = hj + dt.timedelta(days=2)
    for v in canal.vagas_do_dia(d2) if canal.ativa(d2) else []:
        it = canal.ler(v["id"])
        if not it or it["status"] not in canal.PRONTOS | canal.NA_MAO_DO_RENDER:
            avisos.append(f"depois de amanhã {v['hora']} ({v['tipo']}): ainda {it['status'] if it else 'não começou'}")
    try:
        falhas += conferir_youtube(ok_itens)
    except Exception as e:
        avisos.append(f"não deu para conferir no YouTube: {e}")
    return falhas, avisos


def email(assunto, texto):
    host, user, pw, para = (os.environ.get(k, "") for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "ALERTA_PARA"))
    if not (host and user and pw and para):
        print("(e-mail SMTP não configurado; fica o e-mail automático do GitHub pela falha do workflow)")
        return
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = assunto, user, para
    m.set_content(texto)
    with smtplib.SMTP_SSL(host, int(os.environ.get("SMTP_PORT", "465")), timeout=30) as s:
        s.login(user, pw)
        s.send_message(m)
    print("e-mail de alerta enviado")


def main():
    teste = "--teste" in sys.argv
    falhas, avisos = checar()
    if teste:
        falhas = falhas or ["(teste) alerta de exemplo: está tudo certo, isto é só um teste do e-mail"]
    linhas = [f"Vigia do Caso Assombrado — {canal.agora():%d/%m/%Y %H:%M}", ""]
    if not canal.CFG.get("inicio_automacao"):
        linhas += ["(automação ainda desligada: defina inicio_automacao em automacao/config.json)", ""]
    linhas += (["META EM RISCO:"] + [f"- {f}" for f in falhas] + [""]) if falhas else ["Meta de hoje e amanhã garantida.", ""]
    if avisos:
        linhas += ["Atenção (ainda dá tempo):"] + [f"- {a}" for a in avisos] + [""]
    linhas += ["Fila completa: pasta fila/ do repositório. Render: aba Actions do GitHub."]
    texto = "\n".join(linhas)
    print(texto)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(texto.replace("\n", "  \n") + "\n")
    if falhas:
        email(f"[Caso Assombrado] Meta em risco: {len(falhas)} vídeo(s)", texto)
        sys.exit(1)


if __name__ == "__main__":
    main()
