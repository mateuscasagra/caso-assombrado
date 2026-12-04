# -*- coding: utf-8 -*-
"""Capas VERTICAIS (1080x1920) dos 4 Shorts do Ep. 6 "O Monitor".
Padrão do guia (seção 10 + regra 28): selo vermelho inclinado no topo, linha 1 branca, linha 2 amarela (ou vermelha
na virada), o elemento assustador no meio, personagem apavorado embaixo; o texto nunca cobre rosto.
Saída: shorts/capa_short_N.jpg"""
import os

os.environ.setdefault("EP6_SHORT", "1")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageEnhance  # noqa: E402

import ep6s as E  # noqa: E402
from cast import OUTRO1, OUTRO2, RACHEL, SALOMAO, THOMAS, THOMAS_U  # noqa: E402
from rig import POSES, draw_actor  # noqa: E402

OW, OH = 1080, 1920
BGV = os.path.join(E.HERE, "bg_v")


def fundo(nome, z, cx, cy, brilho=0.6, camadas=()):
    w = Image.open(os.path.join(BGV, nome + ".png")).convert("RGBA")
    for c in camadas:
        w.alpha_composite(Image.open(os.path.join(BGV, c + ".png")).convert("RGBA"))
    vw, vh = 1296 / z, 2304 / z
    x0 = min(max(cx - vw / 2, 0), 1296 - vw)
    y0 = min(max(cy - vh / 2, 0), 2304 - vh)
    img = w.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))
    return ImageEnhance.Brightness(img.convert("RGB")).enhance(brilho).convert("RGBA"), (x0, y0, OW / vw)


def ator(img, spec, h, pose, mood, x, pes_y, look=0.0, prop=None, eyes="open", flip=False, escuro=0.0):
    im, ax, ay = draw_actor(spec, h, dict(POSES[pose]), mood, eyes, look, False, prop, flip)
    if escuro:
        a = np.asarray(im, np.float32).copy()
        a[..., :3] *= 1 - escuro
        im = Image.fromarray(a.astype(np.uint8), "RGBA")
    img.alpha_composite(im, (int(x - ax), int(pes_y - ay)))


def topo_escuro(img, ate=0.42):
    t = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    a = np.clip(1 - np.linspace(0, 1, OH) / ate, 0, 1) ** 1.2
    t.putalpha(Image.fromarray((np.repeat(a[:, None], OW, 1) * 225).astype(np.uint8)))
    img.alpha_composite(t)


def selo(img, txt, y=120, rot=-6):
    f = E.font("Black", 58)
    w = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(txt, font=f)) + 90
    st = Image.new("RGBA", (w, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle((6, 6, w - 6, 114), 26, fill=(220, 30, 38), outline=(255, 255, 255), width=7)
    d.text((w / 2, 62), txt, font=f, fill=(255, 255, 255), anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(st, (int(OW / 2 - st.width / 2), int(y - st.height / 2)))


def titulo(img, l1, l2, cor2=(255, 214, 40), glow2=(255, 120, 0), y=330, t1=118, t2=124):
    E.paste_center(img, E.text_img(l1, E.font("Black", t1), (255, 255, 255)), OW / 2, y)
    E.paste_center(img, E.text_img(l2, E.font("Black", t2), cor2, glow=glow2), OW / 2, y + 150)


def rodape(img):
    E.paste_center(img, E.text_img("@CasoAssombrados", E.font("SemiBold", 40), (255, 255, 255)), OW / 2, OH - 70, 0.8)


def salvar(img, n):
    img.alpha_composite(E.vignette())
    rodape(img)
    out = os.path.join(E.HERE, "shorts", f"capa_short_{n}.jpg")
    img.convert("RGB").save(out, quality=92)
    print(out)


def capa1():
    """o anúncio: R$ 200 por hora, sem perguntas"""
    img, _ = fundo("loja", 1.25, 648, 1250, 0.55, ("lj_balcao",))
    E.paste_center(img, E.glow_sprite(420, (255, 190, 90)), OW * 0.62, OH * 0.55, 0.35)
    ator(img, THOMAS, 1150, "phone", "worried", OW * 0.33, OH + 330, look=0.6)
    E.paste_center(img, E.anuncio_img(E.ANUNCIO, True), OW * 0.7, OH * 0.6, 1.0, 1.15, 4)
    topo_escuro(img)
    selo(img, "PARTE 1 DE 4")
    titulo(img, "R$ 200 POR HORA", "SEM PERGUNTAS", t1=110)
    salvar(img, 1)


def capa2():
    """as regras: nada entra, nada sai — o senhor Salomão sorrindo, o botão vermelho aceso"""
    img, (x0, y0, sc) = fundo("sala_modelo", 1.3, 700, 1150, 0.5)
    bx, by = (1028 - x0) * sc, (1262 - y0) * sc
    E.paste_center(img, E.glow_sprite(260, (255, 30, 20)), bx, by - 8, 0.9)
    ImageDraw.Draw(img).ellipse((bx - 30, by - 30, bx + 30, by + 14), fill=(255, 70, 60, 255))
    E.paste_center(img, E.glow_sprite(520, (150, 20, 20)), OW * 0.38, OH * 0.62, 0.45)
    ator(img, SALOMAO, 1250, "rule", "grin", OW * 0.36, OH + 360, look=0.3)
    ator(img, THOMAS, 980, "flinch", "terrified", OW * 0.82, OH + 420, look=-0.8)
    topo_escuro(img)
    selo(img, "PARTE 2 DE 4")
    titulo(img, "NADA ENTRA.", "NADA SAI.", cor2=(255, 50, 40), glow2=(255, 20, 10))
    salvar(img, 2)


def capa3():
    """os outros: gente de macacão branco e máscara levando a Rachel, vistos pela câmera"""
    img, _ = fundo("quarto_rachel", 1.45, 760, 1180, 0.62, ("qr_cavalete",))
    E.paste_center(img, E.glow_sprite(480, (150, 20, 20)), OW * 0.5, OH * 0.66, 0.45)
    ator(img, OUTRO1, 880, "hold_hand", "calm", OW * 0.24, OH * 0.97, look=0.6, flip=False)
    ator(img, OUTRO2, 880, "stand", "calm", OW * 0.78, OH * 0.97, look=-0.6)
    ator(img, RACHEL, 860, "flinch", "terrified", OW * 0.51, OH * 0.99, look=0.0)
    img = E.camhd(img, dict(camhd=dict(cam="CAM 01", relogio=18 * 3600 + 41 * 60), i=3), 0.2)
    topo_escuro(img)
    selo(img, "PARTE 3 DE 4")
    titulo(img, "ELA NUNCA", "SAI DO QUARTO", t2=118)
    salvar(img, 3)


def capa4():
    """a virada: o nome THOMAS escondido na pintura, aceso; o Thomas com a mão na boca"""
    w = Image.open(os.path.join(BGV, "pinturas.png")).convert("RGBA")
    for i, a in ((0, 0.4), (1, 0.4), (2, 0.4)):
        p = Image.open(os.path.join(BGV, f"pal_{i}.png")).convert("RGBA")
        p.putalpha(p.getchannel("A").point(lambda v, a=a: int(v * a)))
        w.alpha_composite(p)
    z, cx, cy = 1.55, 942, 1420
    vw, vh = 1296 / z, 2304 / z
    x0, y0 = min(max(cx - vw / 2, 0), 1296 - vw), min(max(cy - vh / 2, 0), 2304 - vh)
    box = (x0, y0, x0 + vw, y0 + vh)
    img = ImageEnhance.Brightness(w.resize((OW, OH), Image.LANCZOS, box=box).convert("RGB")).enhance(0.55).convert("RGBA")
    img.alpha_composite(Image.open(os.path.join(BGV, "pal_3.png")).convert("RGBA").resize((OW, OH), Image.LANCZOS, box=box))
    E.paste_center(img, E.glow_sprite(460, (230, 20, 20)), OW * 0.62, OH * 0.5, 0.4)
    img = E.camhd(img, dict(camhd=dict(cam="CAM 01", relogio=17 * 3600 + 43 * 60), i=4), 0.2)
    E.paste_center(img, E.glow_sprite(480, (90, 140, 210)), OW * 0.3, OH * 0.86, 0.35)
    ator(img, THOMAS_U, 1250, "senta_boca", "terrified", OW * 0.3, OH + 700, look=0.5, prop="mao_boca")
    topo_escuro(img, 0.36)
    selo(img, "PARTE 4 · FINAL")
    titulo(img, "ELA PINTOU", "O MEU NOME", cor2=(255, 50, 40), glow2=(255, 20, 10))
    salvar(img, 4)


if __name__ == "__main__":
    capa1(); capa2(); capa3(); capa4()
    ims = [Image.open(os.path.join(E.HERE, "shorts", f"capa_short_{n}.jpg")).resize((360, 640)) for n in (1, 2, 3, 4)]
    folha = Image.new("RGB", (1440, 640))
    for k, im in enumerate(ims):
        folha.paste(im, (360 * k, 0))
    folha.save(os.path.join(E.HERE, "build_s", "_capas.jpg"), quality=85)
