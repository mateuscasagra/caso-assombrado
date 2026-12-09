# -*- coding: utf-8 -*-
"""Planos de detalhe (insertos em quadro de HQ) do longo "Trinta e oito entraram no simulacro", desenhados em código:
cadeado novo na corrente velha, mãos do Davi na grade, mão do Léo no braço da Yasmin, mãos tapando a boca do Davi, visor do depósito
com o Davi cópia, pés sob a porta, porta rachando em estágios, dedo no botão do microfone, dedo no papel de chamada, o garoto da foto de 2011.
Cada função devolve uma imagem RGBA; o visual.py cola na tela (cartao)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import cast as K
from rig import POSES, draw_actor

LINE = (22, 16, 14)
PELE_LEO = (242, 210, 182)
PELE_DAVI = (176, 124, 92)


class DS:
    """ImageDraw que desenha em ss× e recebe coordenadas em 1× (antialias barato)"""
    def __init__(self, im, k=2):
        self.d, self.k = ImageDraw.Draw(im), k

    def _p(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def poly(self, pts, fill, outline=LINE, w=3):
        self.d.polygon(self._p(pts), fill=fill)
        if outline:
            self.d.line(self._p(list(pts) + [pts[0]]), fill=outline, width=int(w * self.k), joint="curve")

    def rect(self, box, fill, r=0, outline=LINE, w=3):
        b = [v * self.k for v in box]
        self.d.rounded_rectangle(b, r * self.k, fill=fill, outline=outline, width=int(w * self.k) if outline else 0)

    def ell(self, box, fill, outline=LINE, w=3):
        b = [v * self.k for v in box]
        self.d.ellipse(b, fill=fill, outline=outline, width=int(w * self.k) if outline else 0)

    def line(self, pts, fill, w=3):
        self.d.line(self._p(pts), fill=fill, width=int(w * self.k), joint="curve")

    def arc(self, box, a0, a1, fill, w=3):
        self.d.arc([v * self.k for v in box], a0, a1, fill=fill, width=int(w * self.k))


def _quadro(wd, ht, fundo_fn, conteudo_fn, borda=(240, 236, 226)):
    """cria o quadro: fundo + conteúdo desenhados em 2×, reduz, recorta em cantos arredondados, contorno claro e sombra"""
    k = 2
    big = Image.new("RGBA", (wd * k, ht * k), (0, 0, 0, 255))
    fundo_fn(big, k)
    d = DS(big, k)
    conteudo_fn(big, d)
    im = big.resize((wd, ht), Image.LANCZOS)
    m = Image.new("L", (wd, ht), 0)
    ImageDraw.Draw(m).rounded_rectangle((8, 8, wd - 9, ht - 9), 22, fill=255)
    out = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    sd = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    sd.putalpha(m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.7)))
    fin = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    fin.alpha_composite(sd, (10, 14))
    fin.alpha_composite(out)
    ImageDraw.Draw(fin).rounded_rectangle((8, 8, wd - 9, ht - 9), 22, outline=borda + (255,), width=6)
    return fin


def _grad(im, c0, c1, k=2):
    a = np.linspace(0, 1, im.height)[:, None, None]
    arr = np.array(c0, np.float32) * (1 - a) + np.array(c1, np.float32) * a
    arr = np.repeat(arr, im.width, axis=1)
    im.paste(Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA"), (0, 0))


def _glow(im, cx, cy, r, cor, alfa, k=2):
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), fill=cor + (int(255 * alfa),))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(r * k * 0.45)))


def _ruido(im, forca=10, seed=3):
    rng = np.random.default_rng(seed)
    arr = np.asarray(im.convert("RGB"), np.float32)
    arr += rng.normal(0, forca, arr.shape[:2])[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(im.getchannel("A"))
    im.paste(out, (0, 0))


# ------------------------------------------------------------------ mãos
def _dedos(d, x, y, esc, cor, ang=0.0, n=4, abertura=1.0, comp=1.0):
    """mão aberta vista de frente (palma + dedos + polegar) com pulso em (x, y), apontando para cima (ang gira em graus)"""
    a = math.radians(ang)

    def R(px, py):
        return (x + (px * math.cos(a) - py * math.sin(a)) * esc, y + (px * math.sin(a) + py * math.cos(a)) * esc)
    d.poly([R(-34, 0), R(34, 0), R(40, -70), R(-40, -70)], cor, LINE, 3)
    for j in range(n):
        fx = -30 + j * (60 / max(1, n - 1)) * abertura
        ln = (50 + (12 if j in (1, 2) else 0) - (6 if j == 3 else 0)) * comp
        d.poly([R(fx - 9, -62), R(fx + 9, -62), R(fx + 8, -62 - ln), R(fx - 8, -62 - ln)], cor, LINE, 3)
        d.ell((R(fx, -62 - ln)[0] - 8 * esc, R(fx, -62 - ln)[1] - 8 * esc, R(fx, -62 - ln)[0] + 8 * esc, R(fx, -62 - ln)[1] + 8 * esc), cor, LINE, 3)
    d.poly([R(-34, -10), R(-62, -44), R(-50, -62), R(-24, -34)], cor, LINE, 3)


def _punho_na_barra(d, bx, y, esc, cor, manga=(238, 238, 232), lado=1):
    """mão fechada agarrando uma barra vertical em bx: dedos dobrados à frente da barra, polegar atrás, braço descendo"""
    d.poly([(bx - 34 * esc * lado, y + 520), (bx + 34 * esc * lado, y + 520), (bx + 46 * esc * lado, y + 60 * esc), (bx - 46 * esc * lado, y + 60 * esc)], manga, LINE, 3)
    d.poly([(bx - 40 * esc, y + 70 * esc), (bx + 40 * esc, y + 70 * esc), (bx + 36 * esc, y + 20 * esc), (bx - 36 * esc, y + 20 * esc)], cor, LINE, 3)
    for j in range(4):
        yy = y - 62 * esc + j * 24 * esc
        d.rect((bx - 50 * esc, yy, bx + 46 * esc, yy + 22 * esc), cor, int(10 * esc), LINE, 3)
        d.line([(bx - 34 * esc, yy + 12 * esc), (bx - 34 * esc, yy + 4 * esc)], (120, 80, 60), 2)
    d.rect((bx - 46 * esc, y - 74 * esc, bx - 16 * esc, y + 36 * esc), cor, int(12 * esc), LINE, 3)


# ------------------------------------------------------------------ 1. cadeado novo
def cadeado():
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (20, 24, 52), (60, 44, 60))
        _glow(im, 780, 120, 330, (255, 190, 110), 0.55)
        _glow(im, 150, 520, 260, (110, 130, 230), 0.25)

    def cont(im, d):
        # barras de ferro
        for i, bx in enumerate((150, 360, 640, 850)):
            d.rect((bx - 28, -20, bx + 28, 660), (44, 46, 54), 8, LINE, 4)
            d.rect((bx - 20, -20, bx - 8, 660), (86, 90, 104), 4, None, 0)
            d.rect((bx + 14, -20, bx + 24, 660), (22, 24, 30), 4, None, 0)
        # corrente velha e enferrujada (opaca) passando entre as barras
        elos = [(150 + q * 62, 250 + 20 * math.sin(q * 1.3)) for q in range(12)]
        for q, (ex, ey) in enumerate(elos):
            cor = (96, 80, 66) if q % 2 == 0 else (74, 62, 52)
            d.ell((ex - 38, ey - 22 + (q % 2) * 4, ex + 38, ey + 22 + (q % 2) * 4), None, cor, 9)
            d.line([(ex - 20, ey - 14), (ex + 18, ey - 14)], (140, 112, 80), 2)
        # cadeado dourado e brilhante, novo
        cx, cy = 500, 360
        d.arc((cx - 80, cy - 215, cx + 80, cy - 20), 180, 360, (30, 30, 36), 34)
        d.arc((cx - 80, cy - 215, cx + 80, cy - 20), 180, 360, (206, 210, 222), 24)
        d.arc((cx - 66, cy - 198, cx + 66, cy - 30), 200, 250, (255, 255, 255), 7)
        d.rect((cx - 150, cy - 70, cx + 150, cy + 150), (214, 164, 52), 30, LINE, 6)
        d.rect((cx - 134, cy - 56, cx + 134, cy + 30), (240, 200, 92), 24, None, 0)
        d.rect((cx - 134, cy + 80, cx + 134, cy + 136), (170, 118, 32), 22, None, 0)
        d.rect((cx - 118, cy - 44, cx - 60, cy + 120), (255, 232, 150), 20, None, 0)
        d.ell((cx - 22, cy + 8, cx + 22, cy + 52), (26, 20, 12), LINE, 3)
        d.poly([(cx - 8, cy + 44), (cx + 8, cy + 44), (cx + 14, cy + 98), (cx - 14, cy + 98)], (26, 20, 12), None, 0)
        # etiqueta de preço colada (cadeado novo em folha) e brilho de estrela
        d.poly([(cx + 70, cy + 90), (cx + 150, cy + 80), (cx + 160, cy + 140), (cx + 82, cy + 150)], (248, 246, 236), LINE, 3)
        d.line([(cx + 92, cy + 104), (cx + 140, cy + 100)], (180, 40, 40), 5)
        d.line([(cx + 94, cy + 122), (cx + 144, cy + 118)], (90, 90, 100), 4)
        for (sx, sy, sr) in ((cx - 100, cy - 36, 52), (cx + 60, cy - 24, 28)):
            d.poly([(sx, sy - sr), (sx + sr * 0.16, sy - sr * 0.16), (sx + sr, sy), (sx + sr * 0.16, sy + sr * 0.16), (sx, sy + sr),
                    (sx - sr * 0.16, sy + sr * 0.16), (sx - sr, sy), (sx - sr * 0.16, sy - sr * 0.16)], (255, 255, 250), None, 0)
        _glow(im, (cx - 100) * 1.0, cy - 36, 90, (255, 240, 190), 0.6)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 2. mãos do Davi na grade
def maos_grade():
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (14, 18, 44), (70, 50, 70))
        _glow(im, 500, 90, 380, (255, 170, 100), 0.5)

    def cont(im, d):
        for bx in (150, 330, 520, 700, 880):
            d.rect((bx - 26, -20, bx + 26, 660), (44, 46, 54), 8, LINE, 4)
            d.rect((bx - 18, -20, bx - 6, 660), (92, 96, 110), 4, None, 0)
        _punho_na_barra(d, 330, 250, 1.35, PELE_DAVI)
        _punho_na_barra(d, 700, 280, 1.35, PELE_DAVI)
        # tinta azul na manga do Davi (a pista da cópia) e riscos de impacto
        for bx in (330, 700):
            d.ell((bx - 14, 520, bx + 26, 560), (60, 150, 210), None, 0)
        for (x0, y0, x1, y1) in ((250, 140, 205, 90), (410, 150, 455, 98), (620, 168, 575, 118), (790, 170, 836, 120), (230, 220, 180, 208), (850, 250, 900, 240)):
            d.line([(x0, y0), (x1, y1)], (255, 244, 214), 6)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 3. mão do Léo no braço da Yasmin
def _cabeca(spec, H, pose, mood, eyes="open", prop=None, look=0.0):
    im, ax, ay = draw_actor(spec, H, POSES[pose], mood, eyes, look, False, prop, False)
    bb = im.getchannel("A").getbbox()
    return im, ax, ay, bb


def _poe(im, spec, H2, cx, cy, pose="stand", mood="calm", eyes="open", prop=None, look=0.0, escuro=1.0):
    """cola um boneco (altura H2 em px do canvas 2×) com o CENTRO DA CABEÇA em (cx, cy) (px 1×); devolve (raio 1×)"""
    a, ax, ay = draw_actor(spec, H2, POSES[pose], mood, eyes, look, False, prop, False)
    bb = a.getchannel("A").getbbox()
    if escuro < 1.0:
        arr = np.asarray(a, np.float32).copy()
        arr[..., :3] *= escuro
        a = Image.fromarray(arr.astype(np.uint8), "RGBA")
    hcy = bb[1] + 0.2 * H2 + H2 * 0.012
    im.alpha_composite(a, (int(cx * 2 - ax), int(cy * 2 - hcy))) if (cx * 2 - ax) >= 0 and (cy * 2 - hcy) >= 0 else im.alpha_composite(
        a.crop((max(0, int(ax - cx * 2)), max(0, int(hcy - cy * 2)), a.width, a.height)), (max(0, int(cx * 2 - ax)), max(0, int(cy * 2 - hcy))))
    return 0.2 * H2 / 2


def mao_braco():
    wd, ht = 1000, 640
    yas = K.ALUNOS[-1]

    def fundo(im, k):
        _grad(im, (26, 30, 62), (74, 62, 84))
        _glow(im, 250, 80, 340, (255, 190, 120), 0.35)

    def cont(im, d):
        # Yasmin grande: rosto e ombros, olhos abertos e secos
        _poe(im, yas, 1900, 250, 215, "stand", "calm", "open")
        # braço dela (a que o Léo segura): manga curta branca e ANTEBRAÇO NU (cor da pele dela), descendo do ombro
        pele_y = tuple(dict(yas).get("skin", (214, 168, 132)))
        d.poly([(436, 418), (532, 412), (536, 478), (444, 488)], (240, 240, 236), LINE, 4)          # manga curta, saindo do ombro dela
        d.poly([(450, 488), (526, 478), (590, 660), (520, 668)], pele_y, LINE, 4)                      # antebraço nu dela, descendo
        # a mão do Léo FECHADA em volta do antebraço dela: dedos dando a volta, polegar, e o braço dele vindo de baixo (esquerda)
        d.poly([(240, 660), (290, 610), (452, 570), (500, 630), (380, 668)], PELE_LEO, LINE, 4)         # antebraço do Léo
        d.poly([(150, 668), (210, 630), (290, 610), (320, 668)], (238, 238, 232), LINE, 4)                 # manga da camiseta dele
        d.rect((452, 536, 530, 636), PELE_LEO, 26, LINE, 4)                                            # costas da mão
        for j in range(4):
            yy = 500 + j * 30
            d.rect((508, yy + 22, 640, yy + 50), PELE_LEO, 14, LINE, 3)                                     # dedos envolvendo o antebraço
        d.poly([(478, 528), (552, 506), (568, 556), (494, 584)], PELE_LEO, LINE, 3)                      # polegar
        for yy in (500, 640):                                                                           # marcas vermelhas do aperto na pele dela
            d.line([(552, yy), (574, yy + 5)], (200, 110, 100), 4)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 4. mãos do Léo tapando a boca do Davi
def maos_boca(duas=True):
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (18, 26, 40), (36, 40, 56))
        _glow(im, 500, 40, 420, (200, 220, 255), 0.35)

    def cont(im, d):
        cx, cy = wd / 2, 270
        r = _poe(im, K.DAVI, 2700, cx, cy, "stand", "terrified", "open")
        my = cy + r * 0.5
        # mãos do Léo (pele clara) por cima da boca, uma vinda de cada lado
        _dedos(d, cx - 150, my + 190, 2.1, PELE_LEO, ang=58, abertura=1.0)
        if duas:
            _dedos(d, cx + 150, my + 190, 2.1, PELE_LEO, ang=-58, abertura=1.0)
        # suor
        for (sx, sy) in ((cx - 250, 130), (cx + 265, 190)):
            d.poly([(sx, sy - 26), (sx + 14, sy + 6), (sx, sy + 18), (sx - 14, sy + 6)], (120, 190, 250), (60, 120, 190), 2)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 5. visor do depósito com o Davi cópia
def silhueta(im):
    """vulto escuro de corpo inteiro com os olhos secos acesos e um fio de luar no contorno"""
    arr = np.asarray(im, np.float32).copy()
    a = arr[..., 3]
    ys = np.nonzero(a.max(axis=1) > 20)[0]
    y0, y1 = (ys[0], ys[-1]) if len(ys) else (0, 1)
    cab = np.zeros(a.shape, bool)
    cab[y0:y0 + int((y1 - y0) * 0.27)] = True
    olhos = cab & (arr[..., :3].min(axis=2) > 222) & (a > 200)
    out = np.zeros_like(arr)
    h_ = a.shape[0]
    v_ = np.clip((np.arange(h_, dtype=np.float32) - y0) / max(1, (y1 - y0)), 0, 1)[:, None, None]
    lum = arr[..., :3].mean(axis=2, keepdims=True) / 255.0
    col = np.array((44, 58, 102), np.float32) * (1 - v_) + np.array((14, 18, 40), np.float32) * v_          # azul-noite com degradê (não é preto chapado)
    out[..., :3] = col * (0.7 + 0.45 * lum)
    out[..., 3] = a
    borda = np.clip(a - np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.MinFilter(7)), np.float32), 0, 255) / 255.0
    dir_ = np.clip(a - np.roll(a, -9, axis=1), 0, 255) / 255.0
    topo_ = np.clip(a - np.roll(a, 9, axis=0), 0, 255) / 255.0
    rim = np.clip(borda * 0.5 + dir_ + topo_ * 0.8, 0, 1)
    for c, v in enumerate((120, 165, 255)):
        out[..., c] = out[..., c] * (1 - rim * 0.85) + v * rim * 0.85
    for c, v in enumerate((222, 236, 255)):
        out[..., c] = np.where(olhos, v, out[..., c])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def sil_fila():
    """plano da fila: três alunos de frente em primeiro plano e, logo atrás de cada um, uma silhueta de corpo inteiro,
    pés no chão do pátio, cabeça inclinada, olhos secos acesos; luar azul no contorno, poça de luz laranja do poste no chão"""
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (16, 20, 48), (40, 36, 56))
        _glow(im, 820, 120, 260, (150, 170, 255), 0.25)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 470 * k, wd * k, ht * k), fill=(70, 60, 66, 255))
        _glow(im, 500, 560, 520, (255, 160, 90), 0.35)
        _ruido(im, 6)

    def cont(im, d):
        # as silhuetas (mais altas que os alunos), cada uma logo atrás de um aluno: corpo inteiro, pés no chão, cabeça inclinada
        for j, cx in enumerate((300, 570, 840)):
            a, ax, ay = draw_actor(K.ALUNOS[(j * 5 + 2) % len(K.ALUNOS)], 840, POSES["cab_lado" if j % 2 == 0 else "cab_lado2"], "calm", "open", 0.0, False, None, False)
            a = silhueta(a)
            bb = a.getchannel("A").getbbox()
            im.alpha_composite(a, (int(cx * 2 - ax), int(500 * 2 - bb[3])))
            d.ell((cx - 70, 492, cx + 70, 508), (20, 18, 30), None, 0)
        # os alunos da fila, de frente para a câmera, parados (cabeça e ombros, cortados embaixo); a silhueta fica atrás do ombro de cada um
        for j, cx in enumerate((170, 440, 710)):
            a, ax, ay = draw_actor(K.ALUNOS[(j * 3) % len(K.ALUNOS)], 900, POSES["stand"], "worried", "open", 0.0, False, None, False)
            bb = a.getchannel("A").getbbox()
            im.alpha_composite(a, (int(cx * 2 - ax), int(2 * 420 - bb[1])))

    return _quadro(wd, ht, fundo, cont)


def visor_sil():
    wd, ht = 900, 640

    def fundo(im, k):
        _grad(im, (14, 20, 56), (70, 70, 96))
        _glow(im, 200, 420, 300, (255, 170, 100), 0.55)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 450 * k, wd * k, ht * k), fill=(66, 66, 84, 255))

    def cont(im, d):
        for (cx, H2, pose) in ((200, 760, "cab_lado"), (470, 940, "cab_lado2"), (730, 760, "cab_lado")):
            a, ax, ay = draw_actor(K.ALUNOS[(cx // 90) % len(K.ALUNOS)], H2, POSES[pose], "calm", "open", 0.0, False, None, False)
            a = silhueta(a)
            bb = a.getchannel("A").getbbox()
            im.alpha_composite(a, (int(cx * 2 - ax), int(500 * 2 - bb[3] - 10)))
        for bx in (120, 300, 480, 660, 800):
            d.rect((bx - 15, 0, bx + 15, ht), (14, 16, 20), 4, None, 0)
            d.rect((bx - 15, 0, bx - 8, ht), (60, 64, 76), 2, None, 0)
        d.rect((0, 0, wd, 34), (30, 34, 42), 0, None, 0)
        d.rect((0, ht - 36, wd, ht), (30, 34, 42), 0, None, 0)

    return _quadro(wd, ht, fundo, cont)


def visor_davi():
    wd, ht = 900, 640

    def fundo(im, k):
        _grad(im, (14, 20, 56), (70, 70, 96))
        _glow(im, 250, 420, 300, (255, 170, 100), 0.55)
        _glow(im, 700, 100, 260, (120, 150, 255), 0.35)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 440 * k, wd * k, ht * k), fill=(70, 70, 86, 255))

    def cont(im, d):
        _poe(im, K.DAVI, 2000, wd / 2, 230, "parado", "grin", "open", escuro=0.8)
        # a camiseta SUJA DE TINTA (respingos e escorridos de várias cores no peito, como a do Davi de verdade depois da aula de artes)
        rng = np.random.default_rng(21)
        for (sx, sy, r, cor) in ((395, 500, 26, (60, 150, 210)), (500, 470, 20, (230, 120, 40)), (450, 560, 30, (200, 40, 60)),
                                 (535, 545, 18, (80, 180, 90)), (370, 585, 16, (230, 200, 40)), (480, 610, 22, (60, 150, 210))):
            cc = tuple(int(c * 0.82) for c in cor)
            d.ell((sx - r, sy - r * 0.8, sx + r, sy + r * 0.8), cc, None, 0)
            for q in range(5):
                a_ = rng.uniform(0, 6.28)
                dd = r * rng.uniform(1.2, 1.9)
                rr = r * rng.uniform(0.15, 0.3)
                d.ell((sx + math.cos(a_) * dd - rr, sy + math.sin(a_) * dd - rr, sx + math.cos(a_) * dd + rr, sy + math.sin(a_) * dd + rr), cc, None, 0)
            d.rect((sx - 4, sy, sx + 4, sy + r * 1.6), cc, 4, None, 0)
        # as grades do visor e a moldura de ferro (as barras do meio afastadas: dá pra ver o rosto e a camiseta)
        for bx in (110, 260, 640, 790):
            d.rect((bx - 15, 0, bx + 15, ht), (14, 16, 20), 4, None, 0)
            d.rect((bx - 15, 0, bx - 8, ht), (60, 64, 76), 2, None, 0)
        d.rect((0, 0, wd, 34), (30, 34, 42), 0, None, 0)
        d.rect((0, ht - 36, wd, ht), (30, 34, 42), 0, None, 0)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 6. pés sob a porta (n pares)
def pes_porta(n=5):
    wd, ht = 1000, 560

    def fundo(im, k):
        _grad(im, (84, 92, 104), (60, 66, 78))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 330 * k, wd * k, ht * k), fill=(40, 44, 52, 255))
        # a luz do pátio passando pela fresta embaixo da porta
        d.rectangle((0, 400 * k, wd * k, 470 * k), fill=(226, 196, 150, 255))
        _glow(im, 500, 440, 340, (255, 200, 130), 0.4)

    def cont(im, d):
        for q in range(0, 1000, 110):
            d.line([(q, 0), (q, 330)], (50, 58, 70), 3)
        d.rect((-10, 330, wd + 10, 396), (110, 120, 136), 0, LINE, 4)                 # a porta (parte de baixo)
        d.rect((-10, 470, wd + 10, ht + 10), (44, 48, 58), 0, LINE, 4)                # soleira
        for k in range(n):
            xx = 110 + k * (780 / max(1, 4)) + (14 if k % 2 else -8)
            for sg in (-1, 1):                                                      # cada par: meia clara, tênis escuro, sola na luz da fresta
                d.rect((xx + sg * 44 - 15, 400, xx + sg * 44 + 15, 438), (196, 200, 214), 6, None, 0)
                d.rect((xx + sg * 44 - 36, 424, xx + sg * 44 + 36, 468), (14, 12, 18), 18, None, 0)
            d.poly([(xx - 76, 478), (xx + 76, 478), (xx + 130, 552), (xx - 130, 552)], (26, 28, 36), None, 0)   # a sombra deles no chão
    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 7. porta de madeira rachando (estágios 1..3)
def porta_racha(estagio=1):
    wd, ht = 900, 640

    def fundo(im, k):
        _grad(im, (110, 70, 44), (84, 52, 34))
        _ruido(im, 8)

    def cont(im, d):
        for q in range(0, wd, 90):                                                    # tábuas verticais
            d.line([(q, 0), (q, ht)], (60, 36, 22), 4)
            d.line([(q + 22, 0), (q + 22, ht)], (130, 88, 58), 2)
        d.rect((250, 250, 650, 320), (170, 130, 60), 8, LINE, 4)                      # chave/placa
        rng = np.random.default_rng(estagio * 5)
        for c in range(1 + estagio * 3):
            x, y = 220 + rng.uniform(0, 460), 40 + rng.uniform(0, 160)
            pts = [(x, y)]
            for j in range(6 + estagio * 2):
                x += rng.uniform(-28, 28)
                y += rng.uniform(30, 60)
                pts.append((x, y))
            d.line(pts, (16, 8, 6), 5 + estagio * 3)
            d.line([(px + 3, py) for px, py in pts], (232, 190, 130), 2)
        if estagio >= 2:                                                              # lascas saltando
            for (x, y, s_) in ((420, 300, 34), (520, 380, 28), (350, 420, 22)):
                d.poly([(x, y), (x + s_, y - s_ * 0.3), (x + s_ * 0.6, y + s_)], (200, 150, 96), LINE, 2)
        if estagio >= 3:                                                              # um buraco: dedos pálidos passam por ele
            d.poly([(380, 230), (470, 210), (520, 300), (460, 380), (390, 340)], (12, 10, 18), LINE, 5)
            for j in range(4):
                d.rect((408 + j * 22, 270 - j % 2 * 14, 424 + j * 22, 346), (196, 174, 156), 7, LINE, 3)

    return _quadro(wd, ht, fundo, cont)


def tranca(estagio=1):
    """close da fechadura da diretoria: a mão do Davi (manga do uniforme) gira a chave; estágio 2 = chave virada, trinco fechado"""
    wd, ht = 900, 640

    def fundo(im, k):
        _grad(im, (120, 78, 48), (80, 50, 32))
        _glow(im, 620, 200, 300, (255, 220, 160), 0.18)
        _ruido(im, 8)

    def cont(im, d):
        for q in range(0, wd, 90):                                                    # tábuas da porta
            d.line([(q, 0), (q, ht)], (60, 36, 22), 4)
            d.line([(q + 22, 0), (q + 22, ht)], (136, 92, 60), 2)
        d.rect((330, 120, 520, 560), (196, 156, 80), 18, LINE, 4)                     # espelho da fechadura (latão gasto)
        d.rect((346, 136, 504, 544), (214, 176, 98), 14, None, 0)
        d.ell((385, 170, 465, 250), (150, 112, 52), LINE, 3)                          # maçaneta
        d.ell((398, 183, 452, 237), (226, 192, 116), None, 0)
        d.ell((410, 380, 440, 410), (24, 16, 12), None, 0)                            # buraco da chave
        d.poly([(416, 400), (434, 400), (440, 440), (410, 440)], (24, 16, 12), None, 0)
        d.rect((520, 300, 640, 330) if estagio == 2 else (520, 300, 560, 330), (176, 178, 186), 6, LINE, 3)   # trinco saindo
        # a chave na fechadura e a mão girando (estágio 2: chave deitada)
        if estagio == 1:
            d.rect((418, 300, 432, 420), (200, 196, 160), 4, LINE, 3)
            d.ell((395, 250, 455, 310), (210, 200, 150), LINE, 3)
            hx, hy = 470, 300
        else:
            d.rect((425, 396, 545, 410), (200, 196, 160), 4, LINE, 3)
            d.ell((540, 372, 600, 432), (210, 200, 150), LINE, 3)
            hx, hy = 600, 430
        d.poly([(hx + 40, hy - 40), (wd + 40, hy + 120), (wd + 40, hy + 260), (hx + 20, hy + 60)], (214, 214, 204), LINE, 4)     # manga
        d.poly([(hx + 20, hy - 36), (hx + 60, hy - 50), (hx + 70, hy + 70), (hx + 28, hy + 76)], (40, 80, 160), LINE, 3)       # punho azul
        d.ell((hx - 70, hy - 60, hx + 40, hy + 60), PELE_DAVI, LINE, 4)                                                     # mão fechada na chave
        for q in range(3):
            d.ell((hx - 92, hy - 46 + q * 32, hx - 44, hy - 10 + q * 32), (160, 110, 80), LINE, 3)
        d.ell((hx - 60, hy - 78, hx - 10, hy - 36), PELE_DAVI, LINE, 3)                                                       # polegar

    return _quadro(wd, ht, fundo, cont)


def marta_dedo():
    """close da Marta agachada na porta da cantina: descabelada, olheiras, dedo indicador em pé sobre os lábios (silêncio);
    a lanterna na outra mão aponta para o chão (o feixe ilumina o piso, não o rosto de ninguém)"""
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (14, 16, 26), (30, 30, 40))
        _glow(im, 760, 600, 300, (255, 236, 180), 0.45)          # poça da lanterna no chão
        _glow(im, 200, 120, 260, (120, 150, 230), 0.2)           # luar no batente
        _ruido(im, 6)

    def cont(im, d):
        d.rect((40, 0, 120, 640), (70, 60, 52), 0, LINE, 3)      # batente da porta dos fundos
        cx, cy = 470, 250
        r = _poe(im, K.MARTA_SOLTA, 2700, cx, cy, "stand", "worried", "open", look=0.0)
        my = 412                                                  # a boca
        # mão esquerda: punho fechado embaixo do queixo e o indicador em pé, cruzando os lábios
        d.poly([(cx - 170, ht + 20), (cx - 90, my + 120), (cx - 20, my + 150), (cx - 60, ht + 20)], (160, 50, 80), LINE, 4)   # manga
        d.ell((cx - 66, my + 50, cx + 34, my + 146), (236, 200, 170), LINE, 4)
        d.rect((cx - 18, my - 50, cx + 14, my + 70), (236, 200, 170), 16, LINE, 4)
        d.ell((cx - 16, my - 46, cx + 10, my - 28), (248, 222, 204), None, 0)
        # mão direita com a lanterna, apontada pra baixo (cone pro chão)
        lx, ly = 760, 470
        d.poly([(wd + 20, 330), (wd + 20, 420), (lx + 30, ly + 10), (lx + 20, ly - 40)], (160, 50, 80), LINE, 4)
        d.poly([(lx - 30, ly - 50), (lx + 20, ly - 70), (lx + 50, ly + 40), (lx, ly + 60)], (30, 30, 34), LINE, 4)
        d.ell((lx - 10, ly + 30, lx + 60, ly + 80), (255, 244, 200), LINE, 3)
        d.ell((lx - 40, ly - 60, lx + 30, ly + 10), (236, 200, 170), LINE, 4)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 8. dedo no botão do microfone
def mic_botao():
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (44, 34, 30), (24, 20, 22))
        _glow(im, 780, 130, 300, (120, 255, 170), 0.35)
        _glow(im, 200, 100, 260, (110, 130, 240), 0.25)

    def cont(im, d):
        # mesa e fio
        d.rect((-10, 520, wd + 10, ht + 10), (96, 60, 40), 0, LINE, 4)
        d.line([(580, 520), (700, 560), (900, 540), (1020, 580)], (16, 14, 14), 9)
        # microfone de mesa antigo: base, haste, cabeça com grade
        d.rect((250, 470, 590, 540), (58, 60, 68), 22, LINE, 5)
        d.rect((250, 470, 590, 490), (120, 124, 138), 10, None, 0)
        d.rect((405, 250, 435, 480), (110, 112, 122), 6, LINE, 4)
        d.ell((320, 70, 520, 290), (72, 74, 84), LINE, 6)
        d.ell((340, 90, 500, 270), (30, 32, 38), None, 0)
        for q in range(-3, 4):
            d.line([(420 + q * 22, 96), (420 + q * 22, 266)], (120, 124, 136), 3)
            d.line([(346, 180 + q * 24), (494, 180 + q * 24)], (120, 124, 136), 3)
        # o botão grande vermelho na base e o dedo do Léo vindo de cima
        d.ell((440, 484, 520, 526), (150, 24, 28), LINE, 4)
        d.ell((452, 488, 490, 504), (240, 110, 100), None, 0)
        d.rect((464, 150, 560, 470), PELE_LEO, 40, LINE, 4)                           # o indicador
        d.rect((476, 160, 496, 440), (255, 232, 210), 10, None, 0)
        d.ell((476, 440, 548, 480), (226, 190, 160), LINE, 3)
        d.rect((430, 20, 640, 170), PELE_LEO, 40, LINE, 4)                            # o resto da mão
        d.rect((560, 100, 760, 160), (238, 238, 232), 20, LINE, 4)                    # a manga
        for q in range(3):
            d.rect((610 + q * 54, 70 - q * 6, 660 + q * 54, 150), PELE_LEO, 22, LINE, 3)

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 9. dedo descendo no papel de chamada
def _mao_aponta(d, ponta, punho):
    """antebraço (manga branca do uniforme com punho azul) saindo da borda de baixo, mão fechada e o indicador até 'ponta'"""
    px, py = ponta
    fx, fy = punho
    vx, vy = px - fx, py - fy
    n = math.hypot(vx, vy)
    ux, uy = vx / n, vy / n                       # direção do dedo
    nx, ny = -uy, ux                              # perpendicular
    # antebraço: do punho até fora do quadro, na direção oposta ao dedo
    bx, by = fx - ux * 420, fy - uy * 420
    lw = 62
    d.poly([(fx + nx * lw, fy + ny * lw), (bx + nx * (lw + 8), by + ny * (lw + 8)), (bx - nx * (lw + 8), by - ny * (lw + 8)), (fx - nx * lw, fy - ny * lw)],
           (238, 238, 232), LINE, 4)
    cx, cy = fx - ux * 30, fy - uy * 30
    d.poly([(cx + nx * (lw + 4), cy + ny * (lw + 4)), (cx + nx * (lw + 4) - ux * 36, cy + ny * (lw + 4) - uy * 36),
            (cx - nx * (lw + 4) - ux * 36, cy - ny * (lw + 4) - uy * 36), (cx - nx * (lw + 4), cy - ny * (lw + 4))], (40, 80, 160), LINE, 3)
    # mão fechada (punho) e dedos dobrados
    hx, hy = fx + ux * 40, fy + uy * 40
    d.ell((hx - 64, hy - 58, hx + 64, hy + 58), PELE_LEO, LINE, 4)
    for q in (-1, 0, 1):
        kx, ky = hx + ux * 40 - nx * (q * 30 + 14), hy + uy * 40 - ny * (q * 30 + 14)
        d.ell((kx - 22, ky - 20, kx + 22, ky + 20), (232, 196, 168), LINE, 3)
    # polegar por cima
    tx, ty = hx + nx * 44 + ux * 10, hy + ny * 44 + uy * 10
    d.ell((tx - 26, ty - 20, tx + 26, ty + 20), PELE_LEO, LINE, 3)
    # o indicador esticado
    sx_, sy_ = hx + ux * 50 + nx * 34, hy + uy * 50 + ny * 34
    fw = 19
    d.poly([(sx_ + nx * fw, sy_ + ny * fw), (px + nx * (fw - 3), py + ny * (fw - 3)), (px - nx * (fw - 3), py - ny * (fw - 3)), (sx_ - nx * fw, sy_ - ny * fw)],
           PELE_LEO, LINE, 4)
    d.ell((px - fw + 2, py - fw + 2, px + fw - 2, py + fw - 2), PELE_LEO, LINE, 3)
    d.ell((px - 10 + ux * 2, py - 10 + uy * 2, px + 8 + ux * 2, py + 8 + uy * 2), (250, 226, 214), None, 0)


def papel_dedo(estagio=1):
    wd, ht = 1000, 640

    def fundo(im, k):
        _grad(im, (96, 62, 42), (64, 40, 28))
        _glow(im, 200, 560, 330, (120, 255, 170), 0.3)
        _ruido(im, 6)

    def cont(im, d):
        d.poly([(120, 40), (860, 60), (880, 600), (100, 580)], (246, 242, 228), (40, 36, 34), 4)
        d.line([(190, 50), (180, 590)], (220, 120, 120), 3)
        for q in range(0, 9):
            d.line([(110, 110 + q * 56), (870, 118 + q * 56)], (170, 190, 220), 2)
        from motor import font
        f1, f2, f3 = font("Black", 40), font("SemiBold", 34), font("ExtraBold", 54)
        dd = d.d
        k = d.k
        dd.text((220 * k, 80 * k), "CHAMADA DA DIRETORIA", font=font("Black", 34 * k), fill=(40, 60, 140, 255))
        dd.text((220 * k, 150 * k), "Turma 2011 · aluno 21:", font=font("SemiBold", 34 * k), fill=(30, 30, 46, 255))
        dd.text((220 * k, 232 * k), "R. S.", font=font("Black", 64 * k), fill=(30, 30, 46, 255))
        dd.text((220 * k, 360 * k), "Assinatura da diretora:", font=font("SemiBold", 30 * k), fill=(30, 30, 46, 255))
        dd.text((220 * k, 430 * k), "Rafael Sampaio", font=font("ExtraBold", 58 * k), fill=(30, 30, 100, 255))
        alvo_y = 346 if estagio == 1 else 572
        if estagio == 2:
            d.line([(220, 508), (700, 508)], (200, 30, 36), 6)
        else:
            d.line([(220, 316), (352, 316)], (200, 30, 36), 6)
        # a mão do Léo, presa ao braço dele (manga do uniforme vindo de baixo, à direita): punho fechado e só o indicador apontando,
        # no tamanho de uma mão de verdade em relação à folha (estágio 1: em "R. S."; estágio 2: logo abaixo de "Rafael Sampaio")
        if estagio == 1:
            _mao_aponta(d, (392, 300), (520, 430))
        else:
            _mao_aponta(d, (560, 528), (660, 640))

    return _quadro(wd, ht, fundo, cont)


# ------------------------------------------------------------------ 10. o garoto do canto na foto de 2011
def garoto_2011():
    wd, ht = 760, 760

    def fundo(im, k):
        _grad(im, (150, 176, 206), (96, 132, 108))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 520 * k, wd * k, ht * k), fill=(52, 100, 108, 255))
        _ruido(im, 7)

    def cont(im, d):
        # colegas vizinhos, cortados: o garoto do canto é o mais claro, sorriso normal, mão do colega no ombro
        _poe(im, K.ALUNOS[3], 1500, 110, 400, "stand", "calm", "open", escuro=0.85)
        _poe(im, K.EXTRA_LIMPO, 2300, 430, 290, "stand", "happy", "open")
        d.rect((640, 520, 770, 640), PELE_DAVI, 30, LINE, 3)                          # a mão do colega no ombro
        # o aro dourado de destaque e a legenda
        d.ell((200, 30, 660, 520), None, (255, 204, 32), 7)
        from motor import font
        d.d.text((wd * d.k / 2, 700 * d.k), "O GAROTO DO CANTO · 2011", font=font("Black", 40 * d.k), fill=(250, 240, 214, 255), anchor="mm")
        # sépia de foto antiga
        arr = np.asarray(im.convert("RGB"), np.float32)
        arr = arr * np.array([1.06, 0.98, 0.86])
        im.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA"), (0, 0))

    return _quadro(wd, ht, fundo, cont, borda=(206, 184, 126))


def _sombra_proj(a, dirx, sq=0.2, comp=1.25):
    """sombra no chão a partir do alfa do boneco: cada linha (dos pés para cima) vem para a frente (sq) e para o lado (dirx·comp)"""
    al = np.asarray(a.getchannel("A"), np.float32)
    bb = a.getchannel("A").getbbox()
    h = bb[3] - bb[1]
    W = a.width + int(h * comp * 1.1) * 2
    Hs = int(h * sq) + 8
    out = np.zeros((Hs, W), np.float32)
    off = (W - a.width) // 2
    for j in range(h):
        row = al[bb[3] - 1 - j]
        yy = int(j * sq)
        dx = off + int(dirx * j * comp)
        lo, hi = max(0, dx), min(W, dx + a.width)
        out[yy, lo:hi] = np.maximum(out[yy, lo:hi], row[lo - dx:hi - dx])
    m = Image.fromarray(out.astype(np.uint8), "L").filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
    return m, off, Hs


def sombra_poste():
    """chão do pátio rente aos pés: o poste de sódio à direita; as sombras dos alunos caem para a esquerda (longe do poste)
    e a sombra do Extra (21) se estica para a direita, até o pé do poste"""
    wd, ht = 1000, 640
    PE = 470

    def fundo(im, k):
        _grad(im, (58, 44, 66), (104, 76, 70))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 260 * k, wd * k, ht * k), fill=(132, 102, 86, 255))
        for i in range(-6, 14):                                      # juntas do piso em perspectiva
            d.line(((500 + i * 40) * k, 300 * k, (500 + i * 150) * k, ht * k), fill=(100, 78, 70, 255), width=2 * k)
        for yy in (340, 400, 480, 580):
            d.line((0, yy * k, wd * k, yy * k), fill=(104, 82, 72, 255), width=2 * k)
        d.rectangle((0, 214 * k, wd * k, 260 * k), fill=(84, 70, 84, 255))     # mureta da quadra ao fundo
        _glow(im, 880, 470, 420, (255, 170, 80), 0.5)
        _glow(im, 820, 60, 200, (255, 200, 110), 0.55)
        _glow(im, 120, 120, 260, (150, 160, 240), 0.18)
        _ruido(im, 7)

    def cont(im, d):
        # poste de sódio à direita: coluna, braço e luminária acesa
        d.rect((890, 20, 922, PE + 10), (62, 66, 74), 6, LINE, 4)
        d.poly([(906, 50), (906, 70), (770, 92), (770, 76)], (62, 66, 74), LINE, 3)
        d.ell((716, 80, 820, 112), (255, 214, 140), LINE, 3)
        d.ell((870, PE - 6, 944, PE + 18), (40, 34, 40), None, 0)
        figs = [(K.ALUNOS[3], 110, "stand", "worried", -1), (K.ALUNOS[8], 300, "stand", "worried", -1),
                (K.LEO, 470, "stand", "worried", -1), (K.EXTRA, 650, "cab_lado", "grin", 1)]
        bonecos = []
        for spec, cx, pose, mood, dirx in figs:
            a, ax, ay = draw_actor(spec, 600, POSES[pose], mood, "open", 0.0, False, None, False)
            bb = a.getchannel("A").getbbox()
            m, off, Hs = _sombra_proj(a, dirx, 0.26 if dirx < 0 else 0.08, 0.85 if dirx < 0 else 0.42)
            sh = Image.new("RGBA", m.size, (16, 8, 22, 0))
            sh.putalpha(m.point(lambda v: int(v * 0.92)))
            im.alpha_composite(sh, (int(cx * 2 - ax - off), int(PE * 2 - 10)))
            bonecos.append((a, int(cx * 2 - ax), int(PE * 2 - bb[3])))
        for a, x, y in bonecos:
            im.alpha_composite(a, (x, y))

    return _quadro(wd, ht, fundo, cont)


def olhos_secos():
    """close do rosto da Yasmin na fila do portão: olhos arregalados, parados, sem lágrima, sem piscar, veias vermelhas e
    olheiras; luar azul de um lado e a luz amarela do poste do outro"""
    wd, ht = 1000, 640
    yas = K.ALUNOS[-1]

    def fundo(im, k):
        _grad(im, (20, 24, 54), (54, 46, 70))
        d = ImageDraw.Draw(im)
        for i in range(14):                                          # grade do portão desfocada atrás
            x = (40 + i * 74) * k
            d.rectangle((x, 0, x + 16 * k, ht * k), fill=(34, 36, 58, 255))
        _glow(im, 120, 80, 300, (150, 170, 255), 0.3)
        _glow(im, 900, 120, 280, (255, 190, 110), 0.25)
        _ruido(im, 6)

    def cont(im, d):
        r = _poe(im, yas, 3000, 500, 300, "stand", "calm", "open")
        for ex in (395, 605):                                        # olhos secos: veias finas vermelhas na parte branca, olheira roxa
            for a0 in (-30, 10, 160, 200):
                ang = math.radians(a0)
                x0, y0 = ex + 54 * math.cos(ang), 325 + 54 * math.sin(ang)
                x1, y1 = ex + 34 * math.cos(ang + 0.2), 325 + 34 * math.sin(ang + 0.2)
                d.line([(x0, y0), (x1, y1)], (210, 90, 96), 2)
            d.arc((ex - 66, 330, ex + 66, 400), 20, 160, (150, 110, 150), 5)
        _glow(im, 500, 300, 360, (120, 150, 255), 0.12)

    return _quadro(wd, ht, fundo, cont)


TIPOS = {"visor_sil": visor_sil, "maos_boca1": lambda: maos_boca(False), "cadeado": cadeado, "maos_grade": maos_grade, "mao_braco": mao_braco, "maos_boca": maos_boca, "visor_davi": visor_davi,
         "mic_botao": mic_botao, "garoto_2011": garoto_2011,
         "pes1": lambda: pes_porta(1), "pes2": lambda: pes_porta(2), "pes3": lambda: pes_porta(3), "pes4": lambda: pes_porta(4), "pes5": lambda: pes_porta(5),
         "porta1": lambda: porta_racha(1), "porta2": lambda: porta_racha(2), "porta3": lambda: porta_racha(3),
         "papel1": lambda: papel_dedo(1), "papel2": lambda: papel_dedo(2),
         "tranca1": lambda: tranca(1), "tranca2": lambda: tranca(2), "marta_dedo": marta_dedo, "sil_fila": sil_fila, "sombra_poste": sombra_poste, "olhos_secos": olhos_secos}


def gerar(tipo):
    return TIPOS[tipo]()
