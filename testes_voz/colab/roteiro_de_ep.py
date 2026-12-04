# -*- coding: utf-8 -*-
"""Converte as falas (SHOTS) de um epN.py no roteiro .json do Colab (gerar.py / narracao_chatterbox.ipynb).

Uso:
    python roteiro_de_ep.py ../../vid-3/ep3.py roteiro_assobiador.json --vozes N=voz_base_dono.wav P=voz_base_antonio.wav ...

- Cada fala vira [voz, texto, {ajustes}]; as pausas ("PAUSE", s) continuam iguais.
- Entre uma cena e outra entra uma pausa curta (PAUSA_CENA), só para a narração completa soar natural.
  O vídeo usa os trechos separados, então isso não muda o tempo das cenas.
- Velocidade/tom por trecho da edge-tts viram ajustes do Chatterbox:
  fala com "!" -> mais emoção; trecho bem mais lento (rate <= -10%) -> vel menor e mais contido.
"""
import argparse
import importlib.util
import json
import os
import re
import sys

PAUSA_CENA = 0.35
PAUSA_TITULO = 1.2


def carregar_ep(caminho):
    caminho = os.path.abspath(caminho)
    sys.path.insert(0, os.path.dirname(caminho))
    spec = importlib.util.spec_from_file_location("ep_mod", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ajustes(seg):
    texto = seg[1]
    a = {}
    if "!" in texto:
        a.update(exaggeration=0.7, cfg_weight=0.35)
    if len(seg) >= 3 and seg[2]:
        r = int(re.sub(r"[^-\d]", "", seg[2]) or 0)
        if r <= -10:
            a.update(exaggeration=0.35, vel=round(max(0.85, 1 + r / 200), 2))
        elif r >= 10 and "!" not in texto:
            a.update(vel=round(min(1.1, 1 + r / 200), 2))
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("saida")
    ap.add_argument("--vozes", nargs="+", required=True, help="CODIGO=arquivo.wav")
    a = ap.parse_args()

    vozes = dict(v.split("=", 1) for v in a.vozes)
    mod = carregar_ep(a.ep)
    segs, usadas = [], set()
    for sh in mod.SHOTS:
        if sh.get("title"):
            segs.append(["PAUSE", PAUSA_TITULO])
            continue
        falas = sh.get("segs", [])
        if not falas:
            continue
        if segs and segs[-1][0] != "PAUSE":
            segs.append(["PAUSE", PAUSA_CENA])
        for s in falas:
            if s[0] == "PAUSE":
                if segs and segs[-1][0] == "PAUSE":
                    segs[-1][1] = max(segs[-1][1], float(s[1]))
                else:
                    segs.append(["PAUSE", float(s[1])])
                continue
            if s[0] not in vozes:
                sys.exit(f"ERRO: a voz '{s[0]}' aparece no episódio mas não foi passada em --vozes")
            usadas.add(s[0])
            aj = ajustes(s)
            segs.append([s[0], s[1], aj] if aj else [s[0], s[1]])

    nome = os.path.splitext(os.path.basename(a.ep))[0]
    roteiro = {
        "_sobre": f"Falas de {nome} convertidas por roteiro_de_ep.py. Formato: [voz, texto, {{ajustes}}] ou [\"PAUSE\", segundos].",
        "_ajustes": "exaggeration: emoção (0.3 contido ... 0.8 dramático). cfg_weight: menor = mais pausado (0.3-0.6). "
                    "temperature: variação (0.6-0.9). vel: velocidade final sem mudar o tom (0.85-1.15). seed: outra leitura do trecho.",
        "lingua": "pt",
        "respiro": 0.08,
        "padrao": {"exaggeration": 0.45, "cfg_weight": 0.5, "temperature": 0.75, "vel": 1.0, "seed": 7},
        "vozes": {k: {"voz_base": vozes[k]} for k in sorted(usadas)},
        "segs": segs,
    }
    with open(a.saida, "w", encoding="utf-8") as f:
        f.write("{\n")
        for k in ("_sobre", "_ajustes", "lingua", "respiro", "padrao", "vozes"):
            f.write(f" {json.dumps(k)}: {json.dumps(roteiro[k], ensure_ascii=False)},\n")
        f.write(' "segs": [\n')
        f.write(",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in segs))
        f.write("\n ]\n}\n")
    n_pal = sum(len(s[1].split()) for s in segs if s[0] != "PAUSE")
    n_fal = sum(1 for s in segs if s[0] != "PAUSE")
    print(f"{n_fal} falas, {n_pal} palavras, vozes {sorted(usadas)} -> {a.saida}")


if __name__ == "__main__":
    main()
