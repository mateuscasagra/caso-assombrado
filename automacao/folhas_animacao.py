# -*- coding: utf-8 -*-
"""Folhas de quadros para a curadoria da animação (uma imagem por cena).

Uso (dentro de eps/<id>/, depois de `python cenas.py`):
    python ../../automacao/folhas_animacao.py [--voz-falsa]
    (--voz-falsa: sem rede para a voz, usa tempos estimados, como o qc_voz_falsa.py)
Grava build/curadoria_anim/cena_NN.jpg e build/curadoria_anim/indice.md.

Cada folha mostra a cena em ordem, um quadro a cada ~2,5 s (4 a 16), e pares de quadros com 0,5 s de diferença
(para ver o que está se mexendo: estrada passando no vidro = carro andando), com o texto falado na cena embaixo.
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
    n, fps = sh["nframes"], motor.FPS
    k = max(4, min(16, round(sh["dur"] / 2.5)))            # um quadro a cada ~2,5 s (pega o que surge do nada)
    momentos = [(m + 0.5) / k for m in range(k)]
    quadros = [(f"{sh['start'] + sh['dur'] * m:.1f}s", min(n - 1, int(n * m))) for m in momentos]
    pares = []
    for m in (0.33, 0.66) if sh["dur"] > 8 else (0.5,):     # pares com 0,5 s de diferença: o que mudou está se mexendo
        i0 = min(n - 1, int(n * m))
        pares += [(f"{sh['start'] + i0 / fps:.1f}s (par)", i0), (f"+0,5 s", min(n - 1, i0 + fps // 2))]
    vertical = motor.OH > motor.OW
    larg = 300 if vertical else 460
    cols = 4
    imgs = [(t, miniatura(motor.render_frame(sh, i, g), larg)) for t, i in quadros + pares]
    h = imgs[0][1].height
    pad, rot = 12, 30
    fl, ft = fonte(22), fonte(26)
    texto = " ".join(str(sg[1]) for sg in sh.get("segs", []) if sg[0] != "PAUSE").replace("/", " ").replace("**", "")
    linhas = textwrap.wrap(texto, 150 if not vertical else 120)[:10]
    lin_q = -(-len(quadros) // cols)
    lin_p = -(-len(pares) // cols)
    W = pad + cols * (larg + pad)
    H = 50 + (lin_q + lin_p) * (h + rot + pad) + 40 + 30 + 30 * len(linhas) + pad
    out = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(out)
    d.text((pad, 10), f"Cena {sh.get('cena')} (#{sh['i']}): {sh['start']:.1f}s a {sh['start'] + sh['dur']:.1f}s"
                      f"  ({len(quadros)} momentos em ordem + pares de movimento)", fill=(255, 220, 120), font=ft)
    y = 50

    def grade(lista, y, cor):
        for k_, (t, im) in enumerate(lista):
            x = pad + (k_ % cols) * (larg + pad)
            yy = y + (k_ // cols) * (h + rot + pad)
            d.text((x, yy), t, fill=cor, font=fl)
            out.paste(im, (x, yy + rot))
        return y + (-(-len(lista) // cols)) * (h + rot + pad)
    y = grade(imgs[:len(quadros)], y, (200, 200, 200))
    d.text((pad, y), "PARES PARA VER MOVIMENTO (0,5 s de diferença entre os dois de cada par: o que mudou está se mexendo; "
                     "fundo passando no vidro = veículo andando)", fill=(140, 200, 255), font=fl)
    y = grade(imgs[len(quadros):], y + 40, (140, 200, 255))
    d.text((pad, y), "Falado nesta cena:", fill=(140, 200, 255), font=fl)
    for k_, ln in enumerate(linhas):
        d.text((pad, y + 30 + 30 * k_), ln, fill=(235, 235, 235), font=fl)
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
