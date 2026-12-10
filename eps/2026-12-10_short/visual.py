# -*- coding: utf-8 -*-
"""IMAGEM do Short "O galo da vizinha" (quem escreve: o agente animador). Formato vertical 1080x1920 (plano dos bonecos 1296x2304).

VISUAL = {cena: dict(...)}   (cena = a mesma chave de falas.FALAS)
  bg="quintal"|"quarto"|"quarto_vazio"|"corredor"|"quieto"   cenário 2.5D (chave de cenas.C25)
  cam25=[(deixa, cx, cy, zoom, avanço), ...]   câmera em px do plano dos bonecos (zoom 1 = o plano inteiro); cortes secos = dois keyframes
                               separados por 0,01 s
  foco=0..1                    0 tudo nítido, 1 fundo desfocado
  actors=[...]                 bonecos e desenhos (do fundo pra frente dentro do mesmo d25)
  tensao=0..1                  intensidade da trilha de suspense
TITULO: cartão de título (a fala não tem cena de título; fica só por compatibilidade). LUZ_BG: luz da cena nos bonecos.
Desenhos próprios (registrados em DESENHOS): png (camada de cenário com respiração), galo25, velha25 (a vó do quintal, de costas),
sombra_jan25 (a sombra e depois o rosto no vidro), relogio25 (3:10 -> 3:11), vent_teto25, mao25 (a mão do dedo levantado),
fresta25 (o quintal visto pela fresta), pe_galo25 (o pé de galo saindo do lençol).
Conferência: python ep.py --frames e olhar build/frames/."""
from motor import *  # noqa: F401,F403
from motor import _cache, _fx, _fy

import rig

import cenas as C
from cast import DUDA, VO

TITULO = dict(linhas=("QUANDO O GALO CANTA", "DEPOIS DAS TRÊS", "NÃO RESPONDA"), fundo="quintal25_fundo")

LUZ_BG = dict(quarto=((0.96, 1.0, 1.12), (0.6, 0.66, 0.9), 1, (150, 185, 255)),
              quarto_vazio=((0.96, 1.0, 1.12), (0.6, 0.66, 0.9), 1, (150, 185, 255)),
              corredor=((0.9, 0.96, 1.12), (0.58, 0.64, 0.88), 1, (120, 165, 255)))

# poses novas: a vó dormindo (cabeça pendida), a vó sentada rígida de cabeça pra trás (olhando o teto) e a meia-volta do rosto
rig.POSES["dorme"] = dict(lean=-9, tilt=17, la=(-10, -4), ra=(10, 4), ll=(-6, 0), rl=(6, 0))
rig.POSES["olha_teto"] = dict(lean=0, tilt=-15, la=(-8, -4), ra=(8, 4), ll=(-6, 0), rl=(6, 0))
rig.POSES["teto_meio"] = dict(lean=0, tilt=-7, la=(-8, -4), ra=(8, 4), ll=(-6, 0), rl=(6, 0))
rig.POSES["rigida"] = dict(lean=0, tilt=0, la=(-8, -4), ra=(8, 4), ll=(-6, 0), rl=(6, 0))
rig.POSES["segura_rede"] = dict(lean=2, tilt=-2, la=(-125, -20), ra=(125, 20), ll=(-12, 0), rl=(12, 0))

LINEC = (22, 16, 14, 255)


def _interp(sh, keys, t, default=0.0):
    """keyframes [(deixa, valor)] -> valor suavizado no tempo t"""
    if not keys:
        return default
    ks = [(cue(sh, c), v) for c, v in keys]
    if t <= ks[0][0]:
        return ks[0][1]
    for (ta, va), (tb, vb) in zip(ks, ks[1:]):
        if t <= tb:
            return va + (vb - va) * ease((t - ta) / max(tb - ta, 1e-6))
    return ks[-1][1]


def _img(nome):
    key = ("png_v", nome)
    if key not in _cache:
        im = Image.open(os.path.join(BG, nome + ".png")).convert("RGBA")
        txt = os.path.join(BG, nome + ".txt")
        off = tuple(map(int, open(txt).read().split())) if os.path.exists(txt) else (0, 0)
        _cache[key] = (im, off)
    return _cache[key]


# ------------------------------------------------------------------ camada de cenário (cama com a colcha respirando, cabideiro...)
def d_png(w, sh, a, t):
    im, (ox, oy) = _img(a["nome"])
    dy = a.get("resp", 0) * math.sin(2 * math.pi * 0.27 * t + a.get("fase", 0))
    if abs(dy) < 0.3 and not ox and not oy:
        w.alpha_composite(im)
        return
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    lay.paste(im, (int(ox), int(oy + dy)))
    w.alpha_composite(lay)


# ------------------------------------------------------------------ o galo (perfil olhando pra esquerda; de frente quando "olha")
def d_galo25(w, sh, a, t):
    S = 2
    h = a["h"]
    u = h / 100.0
    cw, ch = int(80 * u), int(125 * u)
    ox, oy = 40 * u, 112 * u                                       # pés dentro do recorte
    lay = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    LW = max(2, int(0.9 * u * S))

    def p(x, y):
        return ((ox + x * u) * S, (oy + y * u) * S)

    def poly(pts, fill, out=True):
        d.polygon([p(*q) for q in pts], fill=fill, outline=LINEC if out else None, width=LW)
    # canto: pulso suave entre os pares (t0, t1)
    k = 0.0
    for t0, t1 in a.get("canta", []):
        t0, t1 = cue(sh, t0), cue(sh, t1)
        if t0 <= t <= t1:
            k = max(k, math.sin(math.pi * (t - t0) / (t1 - t0)) ** 0.5)
    olha = a.get("olha") is not None and t >= cue(sh, a["olha"])
    breath = math.sin(t * 2.2) * 0.35
    # pernas e esporão
    for lx in (-5, 6):
        d.line((*p(lx, -32), *p(lx, -2)), fill=(214, 168, 50, 255), width=int(2.4 * u * S))
        d.line((*p(lx, -32), *p(lx, -2)), fill=LINEC, width=max(1, LW // 2))
        for dx in (-9, -4, 3):
            d.line((*p(lx, -1), *p(lx + dx, 1.5)), fill=(214, 168, 50, 255), width=int(1.6 * u * S))
    # cauda: penas longas verde-escuro e ruivas, balançando
    sw = math.sin(t * 1.3) * 1.2
    for i, (cor_, ex_, ey_) in enumerate((((26, 84, 70), 46 + sw, -96), ((130, 44, 26), 41, -90), ((20, 62, 62), 50 + sw, -84), ((26, 84, 70), 36, -98))):
        pts = []
        for s_ in np.linspace(0, 1, 12):
            bx = 22 + (ex_ - 22) * s_ + 8 * math.sin(math.pi * s_) * (1 if i % 2 else 0.6)
            by = -56 + (ey_ + 56) * s_
            pts.append(p(bx, by))
        d.line(pts, fill=LINEC, width=int(5.6 * u * S), joint="curve")
        d.line(pts, fill=cor_ + (255,), width=int(4.2 * u * S), joint="curve")
    # corpo, peito inflado ao cantar, asa
    pf = 1 + 0.07 * k
    poly([(-23 * pf, -54), (-15, -68 + breath), (6, -68 + breath), (23, -62), (27, -48), (15, -33), (-6, -29), (-21, -38 + 0)], (176, 54, 30))
    poly([(-20, -42), (-6, -31), (14, -34), (22, -46), (4, -40)], (120, 34, 24), out=False)
    poly([(-8, -62), (10, -62), (18, -50), (8, -40), (-8, -46)], (130, 40, 24))
    for j in range(4):
        d.line((*p(-4 + j * 5, -58), *p(-2 + j * 5, -44)), fill=(80, 22, 16, 220), width=max(1, LW // 2))
    # pescoço com penas douradas
    hy = -88 - 6 * k
    hx = -20 - 3 * k
    poly([(-23, -54), (-26, -72), (hx - 2, hy + 4), (hx + 8, hy + 4), (-8, -62)], (214, 132, 40))
    for j in range(5):
        d.line((*p(-22 + j * 3, -58 - j * 3), *p(-27 + j * 3, -52 - j * 3)), fill=(150, 80, 20, 255), width=max(1, LW // 2))
    # cabeça
    if not olha:
        d.ellipse((*p(hx - 7.5, hy - 7.5), *p(hx + 7.5, hy + 7.5)), fill=(196, 84, 40, 255), outline=LINEC, width=LW)
        for cx_, cy_, r_ in ((0, -8.5, 3.6), (4, -8.8, 3.4), (-3.6, -8, 3.2)):
            d.ellipse((*p(hx + cx_ - r_, hy + cy_ - r_), *p(hx + cx_ + r_, hy + cy_ + r_)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
        op = 6.5 * k
        poly([(hx - 6, hy - 3.2), (hx - 18, hy - 1.5 - op * 0.2), (hx - 6, hy + 0.6)], (236, 190, 50))
        poly([(hx - 6, hy + 0.9), (hx - 16, hy + 1.8 + op), (hx - 6, hy + 3.6)], (226, 176, 44))
        d.ellipse((*p(hx - 9, hy + 3.5), *p(hx - 4.8, hy + 9.5 + 1.5 * k)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
        d.ellipse((*p(hx - 4.5, hy - 4.6), *p(hx - 0.2, hy - 0.4)), fill=(250, 240, 200, 255), outline=LINEC, width=max(1, LW // 2))
        d.ellipse((*p(hx - 3.6, hy - 3.6), *p(hx - 1.4, hy - 1.4)), fill=(20, 10, 10, 255))
        if k > 0.15:                                               # ondas do canto saindo do bico
            for i in range(3):
                r_ = (8 + i * 6 + 4 * k) * u * S
                cx0, cy0 = p(hx - 17, hy + 1)
                d.arc((cx0 - r_, cy0 - r_, cx0 + r_, cy0 + r_), 150, 210, fill=(255, 245, 210, int(180 * k / (1 + i * 0.5))), width=max(2, int(0.8 * u * S)))
    else:                                                          # de frente: dois olhos, bico pra baixo, duas barbelas, crista
        d.ellipse((*p(hx - 8.5 - 2, hy - 8.5), *p(hx + 8.5 - 2, hy + 8.5)), fill=(196, 84, 40, 255), outline=LINEC, width=LW)
        for cx_ in (-6, -2, 2):
            d.ellipse((*p(hx - 2 + cx_ - 3.2, hy - 12), *p(hx - 2 + cx_ + 3.2, hy - 6)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
        for sx_ in (-4.2, 4.2):
            ex_ = hx - 2 + sx_
            d.ellipse((*p(ex_ - 2.6, hy - 4.2), *p(ex_ + 2.6, hy + 0.8)), fill=(250, 240, 200, 255), outline=LINEC, width=max(1, LW // 2))
            d.ellipse((*p(ex_ - 1.2, hy - 3), *p(ex_ + 1.2, hy - 0.4)), fill=(20, 10, 10, 255))
        poly([(hx - 4.4, hy + 1.8), (hx + 0.4, hy + 1.8), (hx - 2, hy + 7.5 + 3 * k)], (236, 190, 50))
        for sx_ in (-5.6, 1.6):
            d.ellipse((*p(hx - 2 + sx_ - 1.8, hy + 5.6), *p(hx - 2 + sx_ + 1.8, hy + 11.5)), fill=(214, 30, 40, 255), outline=LINEC, width=max(1, LW // 2))
    im = lay.resize((cw, ch), Image.LANCZOS)
    esc = a.get("escuro", 0.78)
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] *= np.array((esc * 0.92, esc * 0.98, esc * 1.12), np.float32)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    if a.get("flip"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    w.alpha_composite(im, (int(a["x"] - 40 * u), int(a["y"] - 112 * u)))
    # luz do luar em cima das penas (contorno de luz) e brilho
    return None


# ------------------------------------------------------------------ a velha de camisola, de costas (vira o rosto devagar, sem nunca mostrar a cara)
def d_velha25(w, sh, a, t):
    S = 2
    h = a["h"]
    u = h / 100.0
    cw, ch = int(60 * u), int(122 * u)
    ox, oy = 30 * u, 114 * u
    lay = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    LW = max(2, int(0.8 * u * S))
    v = float(np.clip(_interp(sh, a.get("virar", []), t, 0.0), 0, 1))
    baixa = a.get("baixa", 2.5) * (1 - 0.6 * v)
    sway = math.sin(t * 0.9) * 0.5

    def p(x, y):
        return ((ox + (x + sway * (-y) / 100.0) * u) * S, (oy + y * u) * S)

    def poly(pts, fill, out=True):
        d.polygon([p(*q) for q in pts], fill=fill, outline=LINEC if out else None, width=LW)
    gown = a.get("camisola", (178, 168, 196))
    poly([(-11, -78), (11, -78), (14, -60), (22, -3), (-22, -3), (-14, -60)], gown)
    poly([(2, -78), (11, -78), (14, -60), (22, -3), (7, -3)], tuple(min(255, int(c * 1.14)) for c in gown), out=False)
    for xx in (-14, -7, 0, 8, 15):
        d.line((*p(xx * 0.6, -62), *p(xx * 1.3, -6)), fill=(110, 100, 130, 160), width=max(1, LW // 2))
    skin = (198, 166, 144, 255)
    for sg in (-1, 1):
        d.line((*p(sg * 11, -76), *p(sg * 16, -52), *p(sg * 14.5, -30)), fill=LINEC, width=int(3.0 * u * S), joint="curve")
        d.line((*p(sg * 11, -76), *p(sg * 16, -52), *p(sg * 14.5, -30)), fill=skin, width=int(1.9 * u * S), joint="curve")
        d.ellipse((*p(sg * 14.5 - 2, -32), *p(sg * 14.5 + 2, -28)), fill=skin, outline=LINEC, width=max(1, LW // 2))
    d.rectangle((*p(-3, -82), *p(3, -77)), fill=skin)
    hc = (0.0 - 1.2 * v, -89 + baixa)
    d.ellipse((*p(hc[0] - 9.4, hc[1] - 9.8), *p(hc[0] + 9.4, hc[1] + 9.8)), fill=skin, outline=LINEC, width=LW)
    cab = (216, 218, 228, 255)
    hx0 = hc[0] - 5.6 * v
    d.ellipse((*p(hx0 - 9.8, hc[1] - 10.4), *p(hx0 + 9.8, hc[1] + 9.2)), fill=cab, outline=LINEC, width=LW)
    d.ellipse((*p(hx0 - 4.8 - 2 * v, hc[1] - 16), *p(hx0 + 4.8 - 2 * v, hc[1] - 7.4)), fill=cab, outline=LINEC, width=LW)           # o coque
    for j in range(4):
        d.arc((*p(hx0 - 8 + j * 2, hc[1] - 9), *p(hx0 + 8 - j * 1, hc[1] + 8)), 200, 330, fill=(150, 152, 168, 200), width=max(1, LW // 2))
    im = lay.resize((cw, ch), Image.LANCZOS)
    tom = a.get("tom", 0.7)
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] *= np.array((tom * 0.9, tom * 0.97, tom * 1.12), np.float32)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    w.alpha_composite(im, (int(a["x"] - 30 * u), int(a["y"] - 114 * u)))


# ------------------------------------------------------------------ rádio-relógio (3:10 -> 3:11)
def d_relogio25(w, sh, a, t):
    cx, cy = C.QT_RADIO
    txt = a.get("txt", "3:10")
    flash = 0.0
    if a.get("muda") is not None and t >= cue(sh, a["muda"]):
        txt = a.get("txt2", "3:11")
        flash = math.exp(-(t - cue(sh, a["muda"])) * 3.0)
    lay = Image.new("RGBA", (220, 100), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((110, 50), txt, font=font("Bold", 38), fill=(255, 66, 50, 255), anchor="mm")
    gl = lay.filter(ImageFilter.GaussianBlur(7))
    w.alpha_composite(gl, (cx - 110, cy - 50 - 4))
    if flash > 0.02:
        w.alpha_composite(Image.eval(gl, lambda v: int(v * min(1.0, flash * 1.4))), (cx - 110, cy - 54))
    w.alpha_composite(lay, (cx - 110, cy - 54))


# ------------------------------------------------------------------ ventilador de teto (parado; começa a girar sozinho, devagar)
def d_vent_teto25(w, sh, a, t):
    cx, cy = C.QT_VENT
    t0 = cue(sh, a["gira"]) if a.get("gira") is not None else 1e9
    dt = max(0.0, t - t0)
    ang = 0.35 + (0.5 * 1.6 * dt * dt if dt < 1.6 else 0.5 * 1.6 * 1.6 * 1.6 + 2.56 * (dt - 1.6))
    lay = Image.new("RGBA", (900, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = (450, 60)
    d.line((c[0], 0, c[0], 40), fill=(60, 56, 56, 255), width=8)
    d.polygon([(c[0] - 26, 40), (c[0] + 26, 40), (c[0] + 36, 66), (c[0] - 36, 66)], fill=(70, 62, 60, 255), outline=LINEC)
    bl = sorted(range(4), key=lambda i: math.sin(ang + i * math.pi / 2))
    for i in bl:
        a0 = ang + i * math.pi / 2
        ex, ey = c[0] + math.cos(a0) * 360, c[1] + 10 + math.sin(a0) * 46
        mx, my = c[0] + math.cos(a0) * 150, c[1] + 10 + math.sin(a0) * 20
        nx, ny = -math.sin(a0) * 0.15, math.cos(a0) * 28
        d.polygon([(c[0], c[1] + 8), (mx + nx * 30, my + 14), (ex, ey + 8), (ex, ey - 6), (mx - nx * 30, my - 14)], fill=(122, 86, 60, 255), outline=LINEC)
    d.ellipse((c[0] - 30, c[1] - 6, c[0] + 30, c[1] + 40), fill=(84, 72, 68, 255), outline=LINEC, width=3)
    d.ellipse((c[0] - 18, c[1] + 22, c[0] + 18, c[1] + 54), fill=(196, 188, 160, 255), outline=LINEC, width=3)
    arr = np.asarray(lay, np.float32).copy()
    arr[..., :3] *= np.array((0.7, 0.76, 0.95), np.float32)
    w.alpha_composite(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"), (cx - 450, cy - 60))


# ------------------------------------------------------------------ a sombra (depois o rosto) no vidro da janela do quarto
def d_sombra_jan25(w, sh, a, t):
    vx0, vy0, vx1, vy1 = C.QT_VIDRO
    cx = a.get("cx", 705)
    hy = _interp(sh, a["alt"], t)
    jit = 0.0
    for kc in a.get("bate", []):
        dt = t - cue(sh, kc)
        if 0 <= dt < 0.22:
            jit += math.sin(dt * 90) * 6 * (1 - dt / 0.22)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cor = (6, 8, 18, 240)
    x0 = cx + jit
    d.ellipse((x0 - 62, hy - 66, x0 + 62, hy + 66), fill=cor)
    d.ellipse((x0 - 30, hy - 112, x0 + 30, hy - 56), fill=cor)
    d.rectangle((x0 - 20, hy + 50, x0 + 20, hy + 90), fill=cor)
    d.polygon([(x0 - 34, hy + 70), (x0 + 34, hy + 70), (x0 + 150, hy + 150), (x0 + 205, hy + 900), (x0 - 205, hy + 900), (x0 - 150, hy + 150)], fill=cor)
    for sg in (-1, 1):                                              # braços e as mãos de unha comprida no vidro
        d.line((x0 + sg * 130, hy + 150, x0 + sg * 175, hy + 330), fill=cor, width=34)
    lay = lay.filter(ImageFilter.GaussianBlur(2.5))
    if a.get("rosto") is not None and t >= cue(sh, a["rosto"]):
        mouth = any(wd[3] == "Q" and wd[0] <= t < wd[1] for wd in sh["words"])
        hi, hcx, hcy = rig.head_part(VO, 200, "grin", "open", 0.0, bool(mouth))
        arr = np.asarray(hi, np.float32).copy()
        arr[..., :3] *= np.array((0.78, 0.88, 1.0), np.float32)
        hi = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        k = ease((t - cue(sh, a["rosto"])) / 0.5)
        hi = Image.eval(hi.split()[3], lambda v: int(v * 0.96 * k))
        face = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        face.putalpha(hi)
        lay.alpha_composite(face, (int(x0 - hcx), int(hy + 6 - hcy)))
        glow = Image.new("RGBA", w.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((x0 - 90, hy - 80, x0 + 90, hy + 100), fill=(150, 180, 255, int(36 * k)))
        lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(20)))
    m = Image.new("L", w.size, 0)
    ImageDraw.Draw(m).rectangle((vx0, vy0, vx1, vy1), fill=255)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
    w.alpha_composite(lay)
    for kc in a.get("bate", []):                                    # brilho curto da unha batendo no vidro
        dt = t - cue(sh, kc)
        if 0 <= dt < 0.18:
            fl = Image.new("RGBA", w.size, (0, 0, 0, 0))
            ImageDraw.Draw(fl).ellipse((cx + 90, 880, cx + 130, 920), fill=(210, 225, 255, int(220 * (1 - dt / 0.18))))
            w.alpha_composite(fl.filter(ImageFilter.GaussianBlur(6)))


# ------------------------------------------------------------------ flash: a mão da vó com o dedo levantado (regra do galo), sem cenário
def d_mao25(w, sh, a, t):
    ww, hh = w.size
    bgk = ("mao_bg",)
    if bgk not in _cache:
        n = np.zeros((hh, ww, 3), np.float32)
        yy = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
        xx = np.linspace(-1, 1, ww, dtype=np.float32)[None, :, None]
        base = (1 - yy) * np.array((92, 66, 52), np.float32) + yy * np.array((36, 24, 22), np.float32)
        n = base * (1 - 0.35 * xx ** 2)
        n += np.random.default_rng(4).normal(0, 3, (hh, ww, 1))
        _cache[bgk] = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8)).convert("RGBA")
    w.alpha_composite(_cache[bgk])
    S = 1
    lay = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    skin, pele_esc = (224, 192, 164, 255), (176, 140, 118, 255)
    cx = 640
    d.polygon([(cx - 130, hh), (cx + 130, hh), (cx + 96, 1700), (cx - 96, 1700)], fill=skin, outline=LINEC)                  # antebraço
    d.polygon([(cx - 150, hh), (cx + 150, hh), (cx + 130, 2040), (cx - 130, 2040)], fill=(236, 208, 218, 255), outline=LINEC)  # manga da camisola
    d.rounded_rectangle((cx - 130, 1480, cx + 130, 1740), 70, fill=skin, outline=LINEC, width=6)                               # palma/punho
    for i, fx in enumerate((-86, -34, 34)):                                                                                   # dedos dobrados
        d.rounded_rectangle((cx + fx - 28, 1420, cx + fx + 28, 1560), 28, fill=skin, outline=LINEC, width=5)
    d.rounded_rectangle((cx - 170, 1540, cx - 100, 1620), 34, fill=skin, outline=LINEC, width=5)                               # polegar
    for k in range(5):
        d.arc((cx - 100 + k * 40, 1520, cx - 60 + k * 40, 1560), 190, 350, fill=pele_esc, width=3)
    dedo = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dedo)
    dd.rounded_rectangle((cx + 80 - 30, 840, cx + 80 + 30, 1560), 30, fill=skin, outline=LINEC, width=6)
    for yk in (1000, 1060, 1180):
        dd.line((cx + 56, yk, cx + 104, yk), fill=pele_esc, width=3)
    dd.rounded_rectangle((cx + 80 - 20, 846, cx + 80 + 20, 910), 20, fill=(240, 214, 200, 255), outline=LINEC, width=3)         # unha
    ang = math.sin((t - cue(sh, a["de"])) * 9) * 7
    dedo = dedo.rotate(ang, center=(cx + 80, 1520), resample=Image.BILINEAR)
    lay.alpha_composite(dedo)
    w.alpha_composite(lay)
    vg = Image.new("RGBA", (ww, hh), (0, 0, 0, 0))
    ImageDraw.Draw(vg).rectangle((0, 0, ww, hh), outline=(0, 0, 0, 255), width=140)
    w.alpha_composite(vg.filter(ImageFilter.GaussianBlur(70)))


# ------------------------------------------------------------------ o quintal visto pela fresta da porta dos fundos
def d_fresta25(w, sh, a, t):
    fundo, _ = _img("fresta25_fundo")
    w.alpha_composite(fundo)
    # névoa passando
    mist = Image.new("RGBA", w.size, (0, 0, 0, 0))
    dm = ImageDraw.Draw(mist)
    for i in range(5):
        x = (i * 330 + t * 14 * (1 + i % 2)) % 1700 - 200
        dm.ellipse((x - 260, 1380 + i * 60, x + 260, 1460 + i * 60), fill=(120, 142, 196, 54))
    w.alpha_composite(mist.filter(ImageFilter.GaussianBlur(40)))
    d_velha25(w, sh, dict(x=648, y=2050, h=1100, tom=0.82, virar=a["virar"], baixa=0, camisola=(190, 180, 206)), t)
    frente, _ = _img("fresta25_frente")
    w.alpha_composite(frente)
    mold, _ = _img("fresta25_moldura")
    w.alpha_composite(mold)
    # pulso de luz fria na borda da fresta (o olho encostado)
    lat = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(lat).rectangle((0, 0, w.size[0], w.size[1]), outline=(0, 0, 0, 255), width=60)
    w.alpha_composite(lat.filter(ImageFilter.GaussianBlur(50)))


# ------------------------------------------------------------------ o último segundo: o pé de galo saindo do lençol da vó da cama
def d_pe_galo25(w, sh, a, t):
    fundo, _ = _img("pe_cama25_fundo")
    w.alpha_composite(fundo)
    k = ease((t - cue(sh, a["de"])) / 0.55)
    S = 2
    lay = Image.new("RGBA", (w.size[0] * S // 2, w.size[1] * S // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    amar, esc = (236, 190, 64, 255), (120, 84, 24, 255)
    top = 1600
    bx = 640
    tip = top + 440 * k
    tw = math.sin(t * 7) * 3 * k
    d.line((bx, top - 10, bx + 8, tip - 70), fill=LINEC, width=62)                                                              # canela
    d.line((bx, top - 10, bx + 8, tip - 70), fill=amar, width=48)
    for yk in range(int(top + 20), int(tip - 70), 26):                                                                          # escamas
        d.arc((bx - 22, yk, bx + 30, yk + 30), 20, 160, fill=esc, width=4)
    fx, fy = bx + 8, tip - 70
    d.ellipse((fx - 50, fy - 18, fx + 50, fy + 34), fill=amar, outline=LINEC, width=5)                                           # junta
    for dx, dyy in ((-170, 18), (-56 + tw, 84), (130, 34)):                                                                      # três dedos pra frente
        d.line((fx, fy + 6, fx + dx, fy + 18 + dyy), fill=LINEC, width=52)
        d.line((fx, fy + 6, fx + dx, fy + 18 + dyy), fill=amar, width=36)
        d.polygon([(fx + dx - 12, fy + 18 + dyy - 14), (fx + dx + 20 * (1 if dx > 0 else -1), fy + 18 + dyy + 4), (fx + dx - 6, fy + 18 + dyy + 16)], fill=(70, 52, 30, 255))
    d.line((fx + 20, fy - 30, fx + 62, fy - 82), fill=LINEC, width=22)                                                           # esporão
    d.line((fx + 20, fy - 30, fx + 62, fy - 82), fill=(200, 196, 180, 255), width=12)
    arr = np.asarray(lay, np.float32).copy()
    arr[..., :3] *= np.array((0.82, 0.9, 1.08), np.float32)
    foot = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    # a barra do lençol por cima da canela (a perna sai de baixo dele)
    w.alpha_composite(foot)
    hem = Image.new("RGBA", w.size, (0, 0, 0, 0))
    dh = ImageDraw.Draw(hem)
    dh.polygon([(170, 1480), (1296, 1450), (1296, 1630), (900, 1646), (640, 1618), (400, 1652), (170, 1630)], fill=(226, 222, 210, 255), outline=LINEC)
    dh.polygon([(560, 1580), (720, 1580), (700, 1626), (580, 1632)], fill=(150, 150, 168, 255))
    arr = np.asarray(hem, np.float32).copy()
    arr[..., :3] *= np.array((0.8, 0.87, 1.0), np.float32)
    w.alpha_composite(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))
    sh_ = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rectangle((0, 0, w.size[0], w.size[1]), outline=(0, 0, 0, 255), width=90)
    w.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(60)))


DESENHOS.update(png=d_png, galo25=d_galo25, velha25=d_velha25, relogio25=d_relogio25, vent_teto25=d_vent_teto25, sombra_jan25=d_sombra_jan25,
                mao25=d_mao25, fresta25=d_fresta25, pe_galo25=d_pe_galo25)

# ================================================================== cenas
GALO_Q = (870, C.QU_MURO)          # o galo no muro do quintal (pés)
GALO_JAN = (775, 1043)             # o galo no muro, visto pelo vidro do quarto
VELHA_Q = (470, 1505)              # a velha no capim ao lado do galinheiro
VELHA_JAN = (606, 1042)            # a velha vista pelo vidro


def VELHA_Q_(virar=None, **kw):
    return dict(desenho="velha25", x=VELHA_Q[0], y=VELHA_Q[1], h=360, tom=0.72, virar=virar or [], baixa=3.5, d25=1.9, **kw)


def GALO_Q_(**kw):
    return dict(desenho="galo25", x=GALO_Q[0], y=GALO_Q[1], h=420, d25=1.35, **kw)


def VELHA_J_(virar=None):
    return dict(desenho="velha25", x=VELHA_JAN[0], y=VELHA_JAN[1], h=118, tom=0.62, virar=virar or [], baixa=3.0, d25=1.3)


def GALO_J_(**kw):
    return dict(desenho="galo25", x=GALO_JAN[0], y=GALO_JAN[1], h=118, d25=1.3, **kw)


def CAMA_VO(pose, eyes_closed, **kw):
    """a cama da vó (esquerda): fundo da cama -> a vó (cabeça sobre o travesseiro) -> a colcha respirando (cobre o corpo)"""
    y_dorme = 1722
    y_sent = 1522
    base = dict(spec=VO, x=_fx(160), y=_fy(y_dorme if eyes_closed else y_sent), h=480, keys=[(0, pose)], corte_y=1500, mood="calm")
    if eyes_closed:
        base["eyes_at"] = 0.001
    base.update(kw)
    return [dict(layer="qt_cama_v_tras", d25=1.25), base]


def MANTA_VO():
    return dict(desenho="png", nome="qt_cama_v_manta", resp=3, d25=1.25)


def CAMA_DUDA(pose="sit", **kw):
    base = dict(spec=DUDA, x=_fx(1075), y=_fy(1400 + 0.255 * 520), h=520, keys=[(0, pose)], corte_y=1408, mood="scared", look=-0.9, d25=1.25,
                vivo=True)
    base.update(kw)
    return [dict(layer="qt_cama_d_tras", d25=1.25), base, dict(layer="qt_cama_d_manta", d25=1.25)]


def CAMA_D_VAZIA():
    return [dict(layer="qt_cama_d_tras", d25=1.25), dict(layer="qt_cama_d_manta", d25=1.25)]


def JANELA_QUARTO(vulto=True, galo=False, **galo_kw):
    out = []
    if vulto:
        out.append(VELHA_J_(**({"virar": galo_kw.pop("virar")} if "virar" in galo_kw else {})))
    if galo:
        out.append(GALO_J_(**galo_kw))
    return out


VISUAL = {
    # 0 — gancho: o quintal visto da janela, galo cantando no muro contra a lua, a velha de costas no capim, o relógio 3:10 no peitoril
    0: dict(bg="quintal", tensao=0.4, foco=0.25,
            cam25=[(0, 700, 1400, 1.12, 0.0), ("end", 700, 1330, 1.28, 0.1)],
            actors=[VELHA_Q_(), GALO_Q_(canta=[(0.1, 1.35)])]),
    # 1 — o quarto: a vó deitada de olhos e boca fechados (close na boca), Duda sentada de olhos arregalados; no fim a câmera volta pra janela
    1: dict(bg="quarto", tensao=0.4, foco=0.3,
            cam25=[(0, 1040, 1200, 1.35, 0.0), ("w:deitada-0.2", 1000, 1230, 1.3, 0.0), ("w:deitada+0.3", 300, 1290, 1.4, 0.0),
                   ("w:olhos", 240, 1290, 2.0, 0.0), ("w:boca-0.1", 200, 1300, 2.2, 0.0), ("w:boca+0.2", 190, 1318, 3.1, 0.0),
                   ("end-1.0", 190, 1318, 3.1, 0.0), ("end", 690, 1000, 1.5, 0.0)],
            actors=JANELA_QUARTO(vulto=True) + CAMA_VO("dorme", True) + [MANTA_VO()] + CAMA_DUDA() + [dict(desenho="relogio25", d25=1.3)]),
    # 2 — a regra: close na vó, flash da mão com o dedo, o galo olha pra janela e canta, a velha vira de lado, Duda segura o mosquiteiro
    2: dict(bg="quarto", tensao=0.6, foco=0.3,
            cam25=[(0, 200, 1300, 2.0, 0.0), ("w:ninguém-0.2", 190, 1308, 2.25, 0.0), ("w:ninguém-0.19", 648, 1152, 1.0, 0.0),
                   ("w:responde+0.34", 648, 1152, 1.0, 0.0), ("w:responde+0.35", 706, 1010, 2.9, 0.0), ("w:cantou", 706, 1005, 3.1, 0.0), ("w:já-0.05", 706, 1005, 3.1, 0.0),
                   ("w:já", 1040, 1180, 1.7, 0.0), ("end", 1020, 1200, 1.9, 0.0)],
            actors=([VELHA_J_(virar=[("w:ele", 0.0), ("end-0.6", 0.9)]),
                     GALO_J_(olha="w:ele+0.1", canta=[("w:cantou-0.2", "w:novo+0.4")])]
                    + CAMA_VO("dorme", True) + [MANTA_VO()]
                    + CAMA_DUDA("sit", keys=[(0, "sit"), ("w:já-0.4", "segura_rede")], mood="scared", look=-0.6)
                    + [dict(desenho="relogio25", d25=1.3),
                       dict(desenho="mao25", de="w:ninguém-0.15", some="w:responde+0.34", d25=1.0)])),
    # 3 — o pedido: o ventilador começa a girar, a sombra sobe no vidro, Duda tapa a boca, o pé da vó dormindo, a sombra mais alta
    3: dict(bg="quarto", tensao=0.7, foco=0.3,
            cam25=[(0, 648, 1150, 1.0, 0.0), ("w:janela+0.4", 660, 1060, 1.2, 0.0), ("w:duda-0.1", 700, 1000, 1.25, 0.0),
                   ("w:duda-0.09", 1050, 1220, 1.7, 0.0), ("w:vem-0.05", 1060, 1230, 1.85, 0.0),
                   ("w:vem", 470, 1430, 2.1, 0.0), ("w:vó-0.05", 480, 1430, 2.2, 0.0), ("w:vó", 706, 960, 1.5, 0.0), ("end", 706, 930, 1.65, 0.0)],
            actors=([VELHA_J_(virar=[(0, 0.7)]), dict(desenho="vent_teto25", gira="w:janela", d25=1.3),
                     dict(desenho="sombra_jan25", de="w:janela-0.2", d25=1.3, alt=[(0, 1160), ("w:janela+0.2", 1040), ("w:vó-0.2", 1040), ("w:vó+0.6", 780)])]
                    + CAMA_VO("dorme", True) + [MANTA_VO()]
                    + CAMA_DUDA("sit", keys=[(0, "sit"), ("w:duda-0.3", "cobre_boca")], mood="scared", look=-0.9)
                    + [dict(desenho="relogio25", d25=1.3)])),
    # 4 — a porta: o corredor escuro, Duda de costas na ponta dos pés até a cozinha; o olho na fresta; a velha de costas, a cabeça virando; o pé de galo
    4: dict(bg="corredor", tensao=0.8, foco=0.35, fx=dict(shake=("end-1.0", "end-0.7")),
            cam25=[(0, 700, 1520, 1.05, 0.0), ("w:cozinha", 712, 1380, 1.5, 0.05), ("w:fresta", 712, 1300, 2.0, 0.1), ("w:vi-1.3", 713, 1260, 2.4, 0.1),
                   ("w:vi-1.19", 648, 1152, 1.0, 0.0), ("end", 648, 1152, 1.0, 0.0)],
            actors=[dict(spec=DUDA, x=_fx(700), y=_fy(2150), h=980, keys=[(0.1, "stand"), ("w:olhar", "inclina")], costas=True, vivo=True,
                         passos=(0.3, "w:olhar+0.3"), look=0.0,
                         mov=[(0.3, _fx(700), _fy(2150), 980), ("w:cozinha", _fx(706), _fy(1560), 420), ("w:olhar+0.2", _fx(713), _fy(1355), 235)]),
                    dict(desenho="png", nome="corredor25_cabideiro", d25=0.62, some="w:vi-1.19"),
                    dict(desenho="fresta25", de="w:vi-1.19", some="end-1.0", virar=[("w:cabeça", 0.0), ("w:devagar+0.9", 0.85)]),
                    dict(desenho="pe_galo25", de="end-1.0")]),
    # 5 — atrás de mim: Duda corre pro quarto e para na frente da vó, que está sentada, rígida, de olhos abertos no teto; a sombra enorme no vidro bate
    5: dict(bg="quarto", tensao=0.9, foco=0.3, fx=dict(shake=("w:responde+0.5", "end")),
            cam25=[(0, 648, 1152, 1.0, 0.0), ("end", 648, 1152, 1.0, 0.0)],
            actors=([VELHA_J_(virar=[(0, 0.7)]), dict(desenho="sombra_jan25", d25=1.3, alt=[(0, 740)], bate=["w:responde+0.5", "w:responde+0.8", "w:responde+1.1"])]
                    + CAMA_VO("rigida", False, keys=[(0, "olha_teto")], talk_voice="V", look=0.0, noblink=True, mood="calm")
                    + [MANTA_VO()] + CAMA_D_VAZIA()
                    + [dict(desenho="relogio25", d25=1.3),
                       dict(spec=DUDA, x=_fx(1330), y=_fy(2150), h=880, keys=[(0, "run"), ("w:volta+0.8", "hands_face")], d25=1.0,
                            walk=(0.1, "w:volta+0.9", _fx(1330), _fx(960)), mood="terrified", noblink=True,
                            looks=[(0, -0.6), ("w:cama", -1.0), ("w:responde-0.2", 0.7)], vivo=True)])),
    # 6 — qual é a vó? Duda de costas em primeiro plano; a vó vira o rosto sorrindo; a sombra com o rosto da vó colado no vidro; 3:11; o galo canta
    6: dict(bg="quarto", tensao=1.0, foco=0.4,
            cam25=[(0, 648, 1152, 1.0, 0.0), ("end", 648, 1152, 1.0, 0.0)],
            actors=([VELHA_J_(virar=[(0, 0.8)]),
                     GALO_J_(olha=0.01, canta=[("w:vó-0.1", "w:vó+1.2")]),
                     dict(desenho="sombra_jan25", d25=1.3, alt=[(0, 790)], rosto="w:falou", bate=[])]
                    + CAMA_VO("olha_teto", False, keys=[(0, "olha_teto"), ("w:janela", "teto_meio"), ("w:palavra-0.2", "rigida")],
                              mood="calm", moods=[("w:palavra", "grin")], talk_voice="Q", noblink=True, looks=[(0, 0.0), ("w:palavra", 0.9)])
                    + [MANTA_VO()] + CAMA_D_VAZIA()
                    + [dict(desenho="relogio25", muda="w:abre", d25=1.3),
                       dict(spec=DUDA, x=_fx(860), y=_fy(2285), h=980, keys=[(0, "stand"), ("w:abre", "flinch")], costas=True, d25=1.0, vivo=True,
                            mov=[(0, _fx(860), _fy(2285), 980), ("w:abre-0.1", _fx(860), _fy(2285), 980), ("w:abre+0.5", _fx(862), _fy(2300), 1010)])])),
    # 7 — chamada: Duda de costas no centro, as duas vós de braço estendido, o quarto escuro desfocado; cartão no alto, longe dos rostos
    7: dict(bg="quarto_vazio", tensao=0.9, foco=1.0, cta_short="w:Qual", cta_txt=("QUAL É", "A VÓ?"), cta_y=330,
            cam25=[(0, 648, 1300, 1.12, 0.0), ("end", 648, 1300, 1.18, 0.0)],
            actors=[dict(spec=VO, x=_fx(330), y=_fy(2150), h=800, keys=[(0, "point_r")], mood="grin", look=0.7, noblink=True, vivo=True, d25=1.0),
                    dict(spec=VO, x=_fx(966), y=_fy(2150), h=800, keys=[(0, "point_l")], mood="grin", look=-0.7, noblink=True, vivo=True, d25=1.0),
                    dict(spec=DUDA, x=_fx(648), y=_fy(2180), h=850, keys=[(0, "stand")], costas=True, vivo=True, d25=1.0)]),
}
