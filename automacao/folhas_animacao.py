# -*- coding: utf-8 -*-
"""Folhas de quadros para a curadoria da animação (uma imagem por cena).

Uso (dentro de eps/<id>/, depois de `python cenas.py`):
    python ../../automacao/folhas_animacao.py [--voz-falsa]
    (--voz-falsa: sem rede para a voz, usa tempos estimados, como o qc_voz_falsa.py)
Grava build/curadoria_anim/cena_NN.jpg e build/curadoria_anim/indice.md.

Cada folha mostra a cena em 4 momentos (15%, 40%, 65%, 90%) e um PAR de quadros com 0,5 s de diferença no meio da
cena (para ver o que está se mexendo: estrada passando no vidro = carro andando), com o texto falado na cena embaixo.
O agente `curador-animacao` lê as folhas e procura erros de coerência entre a imagem e a história.
"""
import os
import sys
import textwrap

sys.path.insert(0, os.getcwd())
import ep  # noqa: E402  (monta motor.SHOTS a partir de falas/visual/sons)
import motor  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

SAIDA = os.path.join(motor.BUILD, "curadoria_anim")
MOMENTOS = (0.15, 0.40, 0.65, 0.90)


def fonte(t):
    for f in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, t)
        except OSError:
            pass
    return ImageFont.load_default()


def miniatura(img, larg):
    return img.convert("RGB").resize((larg, int(img.height * larg / img.width)))


def folha(sh):
    g = motor.caption_groups(sh["words"])
    n, fps = sh["nframes"], motor.FPS if hasattr(motor, "FPS") else 30
    quadros = [(f"{sh['start'] + sh['dur'] * m:.1f}s", min(n - 1, int(n * m))) for m in MOMENTOS]
    meio = min(n - 1, int(n * 0.5))
    par = [(f"{sh['start'] + meio / fps:.1f}s", meio), (f"+0,5 s", min(n - 1, meio + fps // 2))]
    vertical = motor.OH > motor.OW
    larg = 300 if vertical else 460
    imgs = [(t, miniatura(motor.render_frame(sh, i, g), larg)) for t, i in quadros + par]
    h = imgs[0][1].height
    pad, rot = 12, 30
    fl, ft = fonte(22), fonte(26)
    texto = " ".join(str(sg[1]) for sg in sh.get("segs", []) if sg[0] != "PAUSE").replace("/", " ").replace("**", "")
    linhas = textwrap.wrap(texto, 150 if not vertical else 120)[:8]
    W = pad + 4 * (larg + pad)
    H = 50 + 2 * (h + rot + pad) + 30 + 30 * len(linhas) + pad
    out = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(out)
    d.text((pad, 10), f"Cena {sh.get('cena')} (#{sh['i']}): {sh['start']:.1f}s a {sh['start'] + sh['dur']:.1f}s", fill=(255, 220, 120), font=ft)
    y = 50
    for k, (t, im) in enumerate(imgs[:4]):
        x = pad + k * (larg + pad)
        d.text((x, y), t, fill=(200, 200, 200), font=fl)
        out.paste(im, (x, y + rot))
    y += h + rot + pad
    for k, (t, im) in enumerate(imgs[4:]):
        x = pad + k * (larg + pad)
        d.text((x, y), t, fill=(200, 200, 200), font=fl)
        out.paste(im, (x, y + rot))
    xt = pad + 2 * (larg + pad)
    for k, ln in enumerate(("<- PAR PARA VER MOVIMENTO", "os dois quadros têm 0,5 s de", "diferença: o que mudou entre", "eles está se mexendo (fundo", "passando no vidro = veículo", "andando)")):
        d.text((xt, y + rot + 30 * k), ln, fill=(140, 200, 255), font=fl)
    y += h + rot + pad
    d.text((pad, y), "Falado nesta cena:", fill=(140, 200, 255), font=fl)
    for k, ln in enumerate(linhas):
        d.text((pad, y + 30 + 30 * k), ln, fill=(235, 235, 235), font=fl)
    return out


def main():
    if "--voz-falsa" in sys.argv:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import re
        import numpy as np

        def tts_falsa(vk, text, enf=False):
            limpo = re.sub(r"\[[^\]]*\]", "", text)
            pal = [p for p in limpo.split() if p.strip(".,;:!?…\"“”()-")]
            dur = max(0.35, len(limpo) / 15.5)
            tot = sum(len(p) + 1 for p in pal) or 1
            t, ws = 0.0, []
            for p in pal:
                d = dur * (len(p) + 1) / tot
                ws.append([t, t + d * 0.9, p.strip(".,;:!?…\"“”()")])
                t += d
            return np.zeros(int(dur * motor.SR), np.float32) + 1e-3, ws
        motor.tts = tts_falsa
        motor.tts_el = lambda vk, text: tts_falsa(vk, text)
    motor.plan()
    os.makedirs(SAIDA, exist_ok=True)
    indice = ["# Folhas da curadoria da animação", ""]
    for sh in motor.SHOTS:
        if sh.get("title"):
            continue
        nome = f"cena_{sh['i']:02d}.jpg"
        folha(sh).save(os.path.join(SAIDA, nome), quality=82)
        texto = " ".join(str(sg[1]) for sg in sh.get("segs", []) if sg[0] != "PAUSE").replace("/", " ").replace("**", "")
        indice.append(f"- `{nome}` cena {sh.get('cena')} ({sh['start']:.1f}–{sh['start'] + sh['dur']:.1f}s): {texto}")
        print(nome, flush=True)
    open(os.path.join(SAIDA, "indice.md"), "w", encoding="utf-8").write("\n".join(indice) + "\n")
    print("folhas em", SAIDA)


if __name__ == "__main__":
    main()
