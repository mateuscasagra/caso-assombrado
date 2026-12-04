# -*- coding: utf-8 -*-
"""Converte um roteiro em Markdown (ex.: vid-4/roteiro_vigia.md) no .json do Colab, aplicando as ênfases.

Marcas do roteiro:
    **N:** texto        fala (N, G, X, M... = código da voz)
    **palavra**         ênfase: vira um trecho próprio, com mais emoção, um pouco mais lento e com pausa antes
    /                   respiro curto entre pedaços da mesma fala
    `(PAUSA)`           silêncio de ~1 s
    ## TÍTULO           seção (GANCHO, CAPÍTULO UM...). Entre seções entra uma pausa.

Uso:
    python roteiro_de_md.py ../../vid-4/roteiro_vigia.md saida.json --nivel animado [--secoes "GANCHO,CAPÍTULO UM"]
        --vozes N=voz_base_dono.wav G=voz_base_antonio.wav X=voz_base_antonio.wav M=voz_base_francisca.wav

Níveis de energia (valem para todas as vozes; a ênfase soma em cima):
    moderado  exaggeration 0.55, cfg 0.40, vel 1.05
    animado   exaggeration 0.70, cfg 0.30, vel 1.10
    intenso   exaggeration 0.85, cfg 0.25, vel 1.12
"""
import argparse
import json
import re
import sys

NIVEIS = {
    "moderado": dict(exaggeration=0.55, cfg_weight=0.40, temperature=0.8, vel=1.05),
    "animado": dict(exaggeration=0.70, cfg_weight=0.30, temperature=0.8, vel=1.10),
    "intenso": dict(exaggeration=0.85, cfg_weight=0.25, temperature=0.85, vel=1.12),
}
RESPIRO = 0.25        # pausa no "/"
PRE_ENFASE = 0.15     # pausa logo antes da palavra de impacto
PAUSA = 1.0           # `(PAUSA)`
ENTRE_SECOES = 0.6
DEPOIS_GANCHO = 1.2   # espaço do cartão de título


def enfase(base):
    """ajustes da palavra de impacto, em cima do nível"""
    return dict(exaggeration=round(min(1.0, base["exaggeration"] + 0.15), 2),
                cfg_weight=round(max(0.2, base["cfg_weight"] - 0.05), 2),
                vel=round(base["vel"] - 0.12, 2))


def limpa(t):
    return re.sub(r"\s+", " ", t.replace("**", "")).strip()


PAUSA_ESCRITA = re.compile(r"(\.\.\.|…|,|:|;|—)$")


def pedacos(texto):
    """divide uma fala em pedaços [(texto, enfase, tipo)] seguindo / e **negrito**.

    enfase: True = palavra de impacto (mais lenta e grave), "frase" = a frase inteira que termina na palavra de impacto,
            "leve" = negrito no meio da frase, False = normal.
    REGRA (feedback do dono, 29/11/2026): só existe pausa antes da palavra de impacto quando o ROTEIRO já tem uma pausa
    escrita ali (reticências, vírgula, dois-pontos). Sem isso a frase NÃO é cortada ("Começa hoje", "Te chama só de novato"):
    a ênfase vai na última frase inteira, sem pausa no meio.
    """
    out = []
    for parte in [p.strip() for p in texto.split(" / ") if p.strip()]:
        m = re.match(r"^(.*?)\s*\*\*([^*]+)\*\*([.?!…,]*)\s*$", parte)
        pre = limpa(m.group(1)) if m else ""
        if m and pre and PAUSA_ESCRITA.search(pre):         # "pelo nome... **não responde**." -> pausa já escrita
            out.append((pre, False, "pre"))
            out.append((limpa(m.group(2) + m.group(3)), True, None))
        elif m and len(pre.split()) > 2:                     # "Sem experiência. Começa **hoje**." -> frase inteira
            cortes = [mm.end() for mm in re.finditer(r"[.?!…]\s+", pre)]
            if cortes:
                out.append((pre[:cortes[-1]].strip(), False, None))
                out.append((limpa(pre[cortes[-1]:] + " " + m.group(2) + m.group(3)), "frase", None))
            else:
                out.append((limpa(parte), "frase", None))
        elif m:                                              # pedaço curto todo em ênfase: "E **obedece**."
            out.append((limpa(parte), True, None))
        elif "**" in parte:                         # negrito no meio da frase: frase inteira um pouco mais intensa
            out.append((limpa(parte), "leve", None))
        else:
            out.append((limpa(parte), False, None))
        out.append(("/", None, None))
    return out[:-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("saida")
    ap.add_argument("--nivel", choices=NIVEIS, default="animado")
    ap.add_argument("--secoes", default="", help='ex.: "GANCHO,CAPÍTULO UM" (vazio = tudo)')
    ap.add_argument("--vozes", nargs="+", required=True)
    a = ap.parse_args()

    vozes = dict(v.split("=", 1) for v in a.vozes)
    base = NIVEIS[a.nivel]
    quero = [s.strip().upper() for s in a.secoes.split(",") if s.strip()]
    segs, usadas, secao, dentro = [], set(), None, not quero

    def pausa(s):
        if not segs:
            return
        if segs[-1][0] == "PAUSE":
            segs[-1][1] = max(segs[-1][1], s)
        else:
            segs.append(["PAUSE", s])

    for linha in open(a.md, encoding="utf-8"):
        linha = linha.rstrip("\n")
        h = re.match(r"^##\s+(.+)$", linha)
        if h:
            ant, secao = secao, h.group(1).strip()
            dentro = not quero or any(secao.upper().startswith(q) for q in quero)
            if dentro and segs:
                pausa(DEPOIS_GANCHO if ant and ant.upper().startswith("GANCHO") else ENTRE_SECOES)
            continue
        if not dentro:
            continue
        if re.match(r"^`\(PAUSA", linha):
            pausa(PAUSA)
            continue
        f = re.match(r"^\*\*([A-Z]):\*\*\s*(.+)$", linha)
        if not f:
            continue
        vk, texto = f.group(1), f.group(2)
        if vk not in vozes:
            sys.exit(f"ERRO: voz '{vk}' no roteiro, mas não foi passada em --vozes")
        usadas.add(vk)
        for t, enf, tipo in pedacos(texto):
            if t == "/":
                pausa(RESPIRO)
                continue
            if enf is True:
                if segs and segs[-1][0] != "PAUSE":
                    pausa(PRE_ENFASE)
                segs.append([vk, t, enfase(base)])
            elif enf in ("leve", "frase"):
                segs.append([vk, t, dict(exaggeration=round(min(1.0, base["exaggeration"] + 0.08), 2))])
            else:
                segs.append([vk, t])
    while segs and segs[-1][0] == "PAUSE":
        segs.pop()

    roteiro = {
        "_sobre": f"Gerado de {a.md} por roteiro_de_md.py (nível {a.nivel}). [voz, texto, {{ajustes}}] ou [\"PAUSE\", s].",
        "lingua": "pt", "respiro": 0.08,
        "padrao": dict(base, seed=7),
        "vozes": {k: {"voz_base": vozes[k]} for k in sorted(usadas)},
        "segs": segs,
    }
    with open(a.saida, "w", encoding="utf-8") as fo:
        fo.write("{\n")
        for k in ("_sobre", "lingua", "respiro", "padrao", "vozes"):
            fo.write(f" {json.dumps(k)}: {json.dumps(roteiro[k], ensure_ascii=False)},\n")
        fo.write(' "segs": [\n' + ",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in segs) + "\n ]\n}\n")
    falas = [s for s in segs if s[0] != "PAUSE"]
    print(f"{a.nivel}: {len(falas)} trechos ({sum(1 for s in falas if len(s) > 2)} com ênfase), "
          f"{sum(len(s[1].split()) for s in falas)} palavras -> {a.saida}")


if __name__ == "__main__":
    main()
