# -*- coding: utf-8 -*-
"""Agenda e fila de produção do Caso Assombrado.

Cada vaga da agenda (um vídeo num dia/horário) vira um arquivo fila/<id>.json, com id = AAAA-MM-DD_longo ou AAAA-MM-DD_short.

Uso:
  python automacao/canal.py agenda [--dias N]        vagas dos próximos N dias (padrão 7)
  python automacao/canal.py faltando [--dias N]      vagas de hoje até N dias à frente (padrão = folga_dias) ainda sem vídeo pronto
                                                    (as de hoje entram para uma rodada interrompida terminar o que parou)
  python automacao/canal.py rodada inicio|passo|fim [texto]   sinal de vida da rodada do Claude (automacao/estado_rodada.json)
  python automacao/canal.py rodada ativa             diz se outra rodada está viva (sai com 0 se está, 1 se não)
  python automacao/canal.py trabalho                 há trabalho para uma rodada nova? (sai com 0 se há; 1 se não há ou outra rodada está viva)
  python automacao/canal.py status                   situação da fila
  python automacao/canal.py novo <id>                cria o item da fila para a vaga <id>
  python automacao/canal.py preparar <id>            copia o modelo/ para eps/<id>/ (sem caches) e ajusta o formato
  python automacao/canal.py set <id> campo=valor ... altera campos (valor em JSON quando der: numero, true, [..], {..})
"""
import datetime as dt
import json
import os
import re
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
FILA = os.path.join(RAIZ, "fila")
BRT = dt.timezone(dt.timedelta(hours=-3), "BRT")
CFG = json.load(open(os.path.join(AQUI, "config.json"), encoding="utf-8"))
DIAS = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]

# fluxo de um item: roteiro -> curadoria -> aprovado -> producao -> pronto_render -> renderizando -> renderizado -> agendado -> publicado
# saídas laterais: descartado (vaga volta a faltar), erro (precisa de olho humano ou nova tentativa),
#                  pausado (o dono mandou esperar; nenhuma rodada mexe até alguém voltar o status)
PRONTOS = {"agendado", "publicado"}
NA_MAO_DO_RENDER = {"pronto_render", "renderizando", "renderizado"}


def agora():
    return dt.datetime.now(BRT)


def hoje():
    return agora().date()


def ativa(d):
    """a automação só cobra vagas a partir de config.inicio_automacao (null = ainda desligada)"""
    ini = CFG.get("inicio_automacao")
    return bool(ini) and d >= dt.date.fromisoformat(ini)


def vagas_do_dia(d):
    ag = CFG["agenda"]
    dia = DIAS[d.weekday()]
    tem_longo = dia in ag["longo"]["dias"]
    out = []
    if tem_longo:
        out.append(("longo", ag["longo"]["hora"]))
    if dia in ag["short"]["dias"]:
        out.append(("short", ag["short"]["hora_com_longo"] if tem_longo else ag["short"]["hora"]))
    vagas = []
    for tipo, hora in out:
        h, m = map(int, hora.split(":"))
        quando = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=BRT)
        vagas.append(dict(id=f"{d.isoformat()}_{tipo}", data=d.isoformat(), tipo=tipo, hora=hora,
                          publicar_em=quando.isoformat(), formato=ag[tipo]["formato"]))
    return sorted(vagas, key=lambda v: v["hora"])


def vagas(de, ate):
    d, out = de, []
    while d <= ate:
        out += vagas_do_dia(d)
        d += dt.timedelta(days=1)
    return out


def caminho(id_):
    return os.path.join(FILA, f"{id_}.json")


def ler(id_):
    p = caminho(id_)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def salvar(item):
    os.makedirs(FILA, exist_ok=True)
    item["atualizado"] = agora().isoformat(timespec="seconds")
    with open(caminho(item["id"]), "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return item


def todos():
    if not os.path.isdir(FILA):
        return []
    return [json.load(open(os.path.join(FILA, f), encoding="utf-8")) for f in sorted(os.listdir(FILA)) if f.endswith(".json")]


def novo(id_):
    if ler(id_):
        return ler(id_)
    d = dt.date.fromisoformat(id_.split("_")[0])
    vaga = next((v for v in vagas_do_dia(d) if v["id"] == id_), None)
    if not vaga:
        sys.exit(f"{id_} não é uma vaga da agenda")
    item = dict(vaga, status="roteiro", pasta=f"eps/{id_}", tentativas_roteiro=0, historico=[])
    return salvar(item)


def preparar(id_):
    """copia o modelo/ para eps/<id>/ sem os caches (build/, bg/, voz_cache/) e sem apagar o que já está lá
    (roteiro.md, curadoria/); põe o FORMATO da vaga no config_ep.py"""
    it = ler(id_) or sys.exit(f"{id_} não existe na fila")
    dst = os.path.join(RAIZ, it["pasta"])
    pular = shutil.ignore_patterns("build", "bg", "voz_cache", "__pycache__", "*.mp4", "*.jpg")
    shutil.copytree(os.path.join(RAIZ, "modelo"), dst, ignore=pular, dirs_exist_ok=True)
    os.makedirs(os.path.join(dst, "voz_cache"), exist_ok=True)
    cfg = os.path.join(dst, "config_ep.py")
    txt = open(cfg, encoding="utf-8").read()
    txt = re.sub(r'^FORMATO = "\w+"', f'FORMATO = "{it["tipo"]}"', txt, flags=re.M)
    open(cfg, "w", encoding="utf-8", newline="\n").write(txt)
    fal = os.path.join(dst, "falas.py")
    txt = open(fal, encoding="utf-8").read()
    txt = re.sub(r"^VEL_VOZ = [\d.]+", f"VEL_VOZ = {1.10 if it['tipo'] == 'short' else 1.0}", txt, flags=re.M)
    open(fal, "w", encoding="utf-8", newline="\n").write(txt)
    return dst


def faltando(dias=None):
    dias = CFG["folga_dias"] if dias is None else dias
    out = []
    for v in vagas(hoje(), hoje() + dt.timedelta(days=dias)):
        it = ler(v["id"])
        st = it["status"] if it else None
        if st in PRONTOS or st in NA_MAO_DO_RENDER or st == "pausado":   # pausado: o dono mandou esperar
            continue
        if v["data"] == hoje().isoformat() and not it and agora() >= dt.datetime.fromisoformat(v["publicar_em"]):
            continue    # vaga de hoje que nem começou e cujo horário já passou: não vale correr atrás
        out.append(dict(v, status=st))
    # vaga criada de propósito além da folga (ex.: o dono pediu para adiantar um Short): também é trabalho
    ids = {v["id"] for v in out}
    fim_folga = (hoje() + dt.timedelta(days=dias)).isoformat()
    for it in todos():
        if it["data"] > fim_folga and it["id"] not in ids and it["status"] not in PRONTOS | NA_MAO_DO_RENDER | {"pausado"}:
            out.append({k: it[k] for k in ("id", "data", "tipo", "hora", "publicar_em", "formato", "status")})
    return sorted(out, key=lambda v: v["publicar_em"])


ESTADO = os.path.join(AQUI, "estado_rodada.json")
VIVA_MIN = 120   # sem sinal por mais que isso, a rodada morreu (quase sempre: limite do Claude acabou)


def estado():
    return json.load(open(ESTADO, encoding="utf-8")) if os.path.exists(ESTADO) else {}


def salvar_estado(e):
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False, indent=2)
        f.write("\n")


def rodada_viva(e=None):
    e = estado() if e is None else e
    if not e.get("ultimo_sinal") or e.get("fim"):
        return False
    return agora() - dt.datetime.fromisoformat(e["ultimo_sinal"]) < dt.timedelta(minutes=VIVA_MIN)


def rodada(acao, texto=""):
    e, t = estado(), agora().isoformat(timespec="seconds")
    if acao == "ativa":
        viva = rodada_viva(e)
        print("viva" if viva else "parada", e.get("passo", ""), e.get("ultimo_sinal", ""))
        sys.exit(0 if viva else 1)
    if acao == "inicio":
        e.update(inicio=t, fim=None, passo=texto or "inicio")
    elif acao == "passo":
        e["passo"] = texto
    elif acao == "fim":
        e.update(fim=t, passo=texto or "fim")
    else:
        sys.exit(__doc__)
    e["ultimo_sinal"] = t
    salvar_estado(e)
    print(f"rodada {acao}: ok")


def _valor(s):
    try:
        return json.loads(s)
    except ValueError:
        return s


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")    # títulos com emoji no console do Windows
    cmd = a[0] if a else "status"
    dias = int(a[a.index("--dias") + 1]) if "--dias" in a else None
    if cmd == "agenda":
        for v in vagas(hoje(), hoje() + dt.timedelta(days=(dias or 7) - 1)):
            print(f"{v['data']} {DIAS[dt.date.fromisoformat(v['data']).weekday()]} {v['hora']}  {v['tipo']}")
    elif cmd == "faltando":
        print(json.dumps(faltando(dias), ensure_ascii=False, indent=2))
    elif cmd == "status":
        for it in todos():
            print(f"{it['id']:22s} {it['status']:13s} {it.get('titulo', '')}")
    elif cmd == "novo":
        print(json.dumps(novo(a[1]), ensure_ascii=False, indent=2))
    elif cmd == "preparar":
        print(preparar(a[1]))
    elif cmd == "trabalho":
        if rodada_viva():
            print("não: outra rodada está viva")
            sys.exit(1)
        pend = [v for v in faltando(dias) if v["status"] != "erro"]
        print("sim: " + ", ".join(f"{v['id']} ({v['status'] or 'não começou'})" for v in pend) if pend else "não: nenhuma vaga por fazer (fora as em erro)")
        sys.exit(0 if pend else 1)
    elif cmd == "rodada":
        rodada(a[1], " ".join(a[2:]))
    elif cmd == "set":
        it = ler(a[1]) or sys.exit(f"{a[1]} não existe na fila")
        for kv in a[2:]:
            k, v = kv.split("=", 1)
            it[k] = _valor(v)
        if "status" in [kv.split("=", 1)[0] for kv in a[2:]]:
            it.setdefault("historico", []).append([agora().isoformat(timespec="seconds"), it["status"]])
        salvar(it)
        print(f"{a[1]}: ok")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
