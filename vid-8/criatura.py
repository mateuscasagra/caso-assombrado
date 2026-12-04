# -*- coding: utf-8 -*-
"""O Chupa-Cabra, desenhado em código com detalhe (feedback de 01/12/2026: o primeiro parecia "desenho de criança").
Corpo magro e corcunda de pele cinza-esverdeada, pelagem escura e eriçada nas costas, fileira de espinhos compridos,
cabeça alongada com olhos vermelhos, mandíbula aberta com dentes compridos, garras, rabo longo e fino.
Poses: 'agachado' (no telhado, olhando pra esquerda) e 'em_pe' (de pé, arranhando a porta à esquerda).
Desenha em 2x e reduz (bordas lisas). Devolve (RGBA, âncora_x, âncora_y) com a âncora nos pés."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

LINE = (14, 10, 12, 255)
PELE = (74, 82, 66, 255)
PELE_ESC = (44, 50, 40, 255)
BARRIGA = (112, 116, 96, 255)
PELO = (30, 30, 28, 255)
ESPINHO = (58, 40, 50, 255)
ESPINHO_PONTA = (150, 120, 120, 255)
DENTE = (236, 228, 200, 255)
BOCA = (90, 14, 20, 255)
SS = 2


def _bez(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


def _membro(d, pts, w0, w1, cor=PELE):
    """membro magro de várias juntas, afinando (w0 -> w1), com contorno"""
    n = len(pts) - 1
    for k in range(n):
        wa = w0 + (w1 - w0) * k / n
        wb = w0 + (w1 - w0) * (k + 1) / n
        a, b = pts[k], pts[k + 1]
        d.line((*a, *b), fill=LINE, width=int(max(wa, wb) + 8))
    for k in range(n):
        wa = w0 + (w1 - w0) * k / n
        a, b = pts[k], pts[k + 1]
        d.line((*a, *b), fill=cor, width=int(wa))
        r = wa / 2
        d.ellipse((a[0] - r, a[1] - r, a[0] + r, a[1] + r), fill=cor)


def _garras(d, x, y, ang, L, n=3, abre=0.5):
    for k in range(n):
        a = ang + (k - (n - 1) / 2) * abre
        p1 = (x + math.cos(a) * L * 0.55, y + math.sin(a) * L * 0.55)
        p2 = (x + math.cos(a + 0.35) * L, y + math.sin(a + 0.35) * L)
        d.line((x, y, *p1), fill=LINE, width=12)
        d.line((*p1, *p2), fill=LINE, width=9)
        d.line((x, y, *p1), fill=(58, 60, 52, 255), width=6)
        d.line((*p1, *p2), fill=(200, 190, 170, 255), width=4)


def _pelagem(d, cx, cy, rx, ry, ang0, ang1, n, L, seed, cor=PELO):
    """tufos de pelo eriçado saindo da borda de uma elipse (as costas)"""
    rng = np.random.default_rng(seed)
    for k in range(n):
        a = ang0 + (ang1 - ang0) * (k + rng.random() * 0.6) / n
        bx, by = cx + math.cos(a) * rx * 0.92, cy + math.sin(a) * ry * 0.92
        Lk = L * (0.6 + 0.6 * rng.random())
        da = rng.uniform(-0.35, 0.35)
        tx, ty = bx + math.cos(a + da) * Lk, by + math.sin(a + da) * Lk
        d.line((bx, by, tx, ty), fill=cor, width=int(rng.integers(5, 10)))


def _espinhos(d, base_pts, normais, alturas, k_esp):
    for (bx, by), (nx, ny), h in zip(base_pts, normais, alturas):
        h *= k_esp
        tx_, ty_ = -ny, nx
        w = 34
        tip = (bx + nx * h + tx_ * h * 0.25, by + ny * h + ty_ * h * 0.25)        # curvado pra trás
        poly = [(bx - tx_ * w, by - ty_ * w), tip, (bx + tx_ * w, by + ty_ * w)]
        d.polygon(poly, fill=LINE)
        inner = [(bx - tx_ * (w - 8), by - ty_ * (w - 8)), (tip[0] - nx * 6, tip[1] - ny * 6), (bx + tx_ * (w - 8), by + ty_ * (w - 8))]
        d.polygon(inner, fill=ESPINHO)
        d.line((bx + tx_ * 6, by + ty_ * 6, tip[0] - nx * 10, tip[1] - ny * 10), fill=ESPINHO_PONTA, width=5)


def _cabeca(d, hx, hy, s, boca, olho_k, ang=0.0):
    """cabeça alongada virada pra esquerda: crânio, focinho comprido, orelha pontuda pra trás, olho grande,
    mandíbula aberta (boca 0..1) com dentes compridos"""
    c, si = math.cos(ang), math.sin(ang)

    def R(x, y):
        return (hx + (x * c - y * si) * s, hy + (x * si + y * c) * s)
    # orelha
    d.polygon([R(40, -40), R(120, -120), R(85, -20)], fill=PELE_ESC, outline=LINE)
    d.polygon([R(55, -42), R(105, -100), R(82, -30)], fill=(110, 70, 70, 255))
    # mandíbula de baixo (abre)
    ab = 20 + 55 * boca
    jaw = [R(30, 10), R(-150, 20 + ab), R(-170, 34 + ab), R(-40, 60), R(40, 40)]
    d.polygon(jaw, fill=PELE_ESC, outline=LINE)
    # boca por dentro
    d.polygon([R(10, 12), R(-150, 4), R(-150, 22 + ab), R(-20, 40)], fill=BOCA)
    # dentes compridos (de cima pra baixo e de baixo pra cima)
    for k in range(6):
        x = -140 + k * 26
        d.polygon([R(x - 8, 2), R(x + 8, 2), R(x, 2 + 26 + (k % 2) * 16)], fill=DENTE, outline=LINE)
        d.polygon([R(x + 4 - 8, 22 + ab), R(x + 4 + 8, 22 + ab), R(x + 4, 22 + ab - 22 - (k % 2) * 10)], fill=DENTE, outline=LINE)
    # crânio + focinho
    d.polygon([R(70, -10), R(40, -70), R(-30, -78), R(-120, -40), R(-175, -12), R(-168, 6), R(-40, 14), R(60, 30)],
              fill=PELE, outline=LINE)
    d.polygon([R(-60, -60), R(-150, -30), R(-60, -40)], fill=(96, 104, 86, 255))          # brilho do focinho
    d.ellipse((*R(-178, -16), *R(-158, -2)), fill=LINE)                                    # narina
    # sobrancelha pesada + olho grande vermelho
    d.polygon([R(-80, -70), R(-10, -86), R(10, -60), R(-70, -50)], fill=PELE_ESC, outline=LINE)
    ex, ey = R(-40, -46)
    re = 26 * s
    d.ellipse((ex - re * 1.25, ey - re * 0.8, ex + re * 1.25, ey + re * 0.8), fill=(int(120 + 135 * olho_k), 20, 18, 255), outline=LINE, width=6)
    d.ellipse((ex - re * 0.35, ey - re * 0.62, ex + re * 0.1, ey + re * 0.62), fill=(20, 4, 4, 255))      # pupila de fenda
    d.ellipse((ex + re * 0.3, ey - re * 0.5, ex + re * 0.6, ey - re * 0.2), fill=(255, 220, 200, 255))
    # rugas e pelos no pescoço
    for k in range(3):
        d.arc((*R(-10 + k * 18, -30), *R(30 + k * 18, 10)), 250, 330, fill=LINE, width=4)
    return (ex, ey)


@lru_cache(maxsize=256)
def criatura_img(pose="agachado", fase=0, k_esp=1.0, olho_k=1.0, boca=0.6, H=520):
    """fase: 0..23 (animação de respiração/arranhão em passos, pro cache funcionar)"""
    W_, H_ = int(H * 2.0) * SS, int(H * (1.5 if pose == 'agachado' else 2.1)) * SS
    img = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = H / 520 * SS
    ph = fase / 24 * 2 * math.pi
    resp = math.sin(ph) * 6 * s
    if pose == "agachado":
        fx, fy = W_ * 0.5, H_ - 40 * s                                  # pés no telhado
        # rabo comprido e fino (atrás de tudo), balançando devagar
        tb = (fx + 150 * s, fy - 230 * s)
        tail = _bez(tb, (fx + 470 * s, fy - 330 * s + math.sin(ph) * 30 * s), (fx + 560 * s, fy - 40 * s))
        tail += _bez((fx + 560 * s, fy - 40 * s), (fx + 600 * s, fy + 10 * s), (fx + 640 * s, fy - 50 * s), 8)
        _membro(d, tail, 30 * s, 8 * s, PELE_ESC)
        # perna de trás (a do fundo, mais escura)
        _membro(d, [(fx + 120 * s, fy - 170 * s), (fx + 210 * s, fy - 80 * s), (fx + 150 * s, fy - 10 * s), (fx + 70 * s, fy)], 46 * s, 20 * s, PELE_ESC)
        # braço do fundo apoiado no telhado
        _membro(d, [(fx - 120 * s, fy - 230 * s), (fx - 230 * s, fy - 120 * s), (fx - 250 * s, fy - 6 * s)], 26 * s, 16 * s, PELE_ESC)
        _garras(d, fx - 250 * s, fy - 6 * s, math.pi * 0.85, 46 * s)
        # corpo corcunda (tronco + costela)
        bx, by, brx, bry = fx + 10 * s, fy - 250 * s - resp, 200 * s, 125 * s + resp * 0.5
        d.ellipse((bx - brx, by - bry, bx + brx, by + bry), fill=PELE, outline=LINE, width=int(7 * s / SS * 2))
        d.chord((bx - brx * 0.8, by - bry * 0.1, bx + brx * 0.6, by + bry * 0.95), 0, 180, fill=BARRIGA)
        for k in range(4):                                              # costelas aparecendo
            x = bx - 90 * s + k * 42 * s
            d.arc((x - 30 * s, by + 10 * s, x + 30 * s, by + 90 * s), 200, 320, fill=PELE_ESC, width=int(6 * s))
        # pelagem escura e eriçada nas costas
        _pelagem(d, bx, by, brx, bry, math.pi * 1.05, math.pi * 1.95, 70, 46 * s, 3)
        d.chord((bx - brx * 0.95, by - bry * 1.0, bx + brx * 0.95, by + bry * 0.2), 180, 360, fill=(36, 38, 32, 255))
        _pelagem(d, bx, by - 10 * s, brx * 0.9, bry * 0.9, math.pi * 1.1, math.pi * 1.9, 50, 30 * s, 7, (52, 54, 46, 255))
        # espinhos ao longo da coluna (do pescoço até a base do rabo)
        bases, normais, alt = [], [], []
        for k in range(9):
            a = math.pi * (1.12 + 0.76 * k / 8)
            bases.append((bx + math.cos(a) * brx * 0.95, by + math.sin(a) * bry * 0.95))
            normais.append((math.cos(a), math.sin(a)))
            alt.append((70 + 70 * math.sin(math.pi * (k + 0.5) / 9)) * s)
        _espinhos(d, bases, normais, alt, k_esp)
        # perna de trás da frente (coxa forte, canela fina, pé comprido com garras)
        _membro(d, [(fx + 90 * s, fy - 200 * s), (fx + 200 * s, fy - 90 * s), (fx + 120 * s, fy - 14 * s), (fx + 20 * s, fy)], 70 * s, 22 * s)
        _garras(d, fx + 20 * s, fy, math.pi * 0.95, 40 * s)
        # pescoço e cabeça pra frente (olhando pra baixo, pra lanterna)
        _membro(d, [(bx - 150 * s, by - 40 * s), (bx - 230 * s, by - 60 * s)], 80 * s, 64 * s)
        _pelagem(d, bx - 190 * s, by - 50 * s, 60 * s, 40 * s, math.pi * 1.0, math.pi * 1.9, 26, 34 * s, 11)
        _pelagem(d, fx + 140 * s, fy - 150 * s, 60 * s, 60 * s, -math.pi * 0.6, math.pi * 0.2, 22, 26 * s, 13, (40, 44, 36, 255))
        olho = _cabeca(d, bx - 260 * s, by - 60 * s, s, boca, olho_k, ang=0.18)
        # braço da frente, comprido, garras agarrando a telha
        _membro(d, [(bx - 120 * s, by + 10 * s), (bx - 210 * s, by + 120 * s), (fx - 200 * s, fy - 4 * s)], 34 * s, 20 * s)
        _garras(d, fx - 200 * s, fy - 4 * s, math.pi * 0.8, 54 * s)
    else:                                                               # em pé, arranhando a porta (à esquerda)
        fx, fy = W_ * 0.58, H_ - 30 * s
        arr = math.sin(ph * 2)
        bx, by, brx, bry = fx - 10 * s, fy - 520 * s - resp, 125 * s, 215 * s
        # rabo comprido saindo do quadril pra direita
        tb = (bx + 60 * s, by + 170 * s)
        tail = _bez(tb, (bx + 340 * s, by + 120 * s + math.sin(ph) * 40 * s), (bx + 380 * s, fy - 30 * s))
        tail += _bez((bx + 380 * s, fy - 30 * s), (bx + 400 * s, fy + 5 * s), (bx + 450 * s, fy - 40 * s), 8)
        _membro(d, tail, 30 * s, 8 * s, PELE_ESC)
        # perna do fundo
        _membro(d, [(bx + 40 * s, by + 160 * s), (bx + 150 * s, by + 300 * s), (bx + 60 * s, fy - 70 * s), (bx + 100 * s, fy)], 48 * s, 20 * s, PELE_ESC)
        # braço do fundo arranhando (sobe e desce, fora de fase)
        y_m = by - 230 * s + arr * 80 * s
        _membro(d, [(bx - 50 * s, by - 150 * s), (bx - 170 * s, by - 60 * s + arr * 30 * s), (bx - 330 * s, y_m)], 28 * s, 16 * s, PELE_ESC)
        _garras(d, bx - 330 * s, y_m, math.pi * 1.05, 56 * s, 4, 0.35)
        # tronco em pé
        d.ellipse((bx - brx, by - bry, bx + brx, by + bry), fill=PELE, outline=LINE, width=int(7 * s))
        d.chord((bx - brx * 0.95, by - bry * 0.7, bx + brx * 0.3, by + bry * 0.9), 90, 270, fill=BARRIGA)
        for k in range(4):
            y = by - 80 * s + k * 45 * s
            d.arc((bx - 110 * s, y - 25 * s, bx - 10 * s, y + 25 * s), 110, 250, fill=PELE_ESC, width=int(6 * s))
        d.chord((bx - brx * 0.05, by - bry * 0.98, bx + brx * 1.0, by + bry * 0.95), 270, 450, fill=(36, 38, 32, 255))
        _pelagem(d, bx, by, brx, bry, -math.pi * 0.6, math.pi * 0.5, 80, 48 * s, 5)
        _pelagem(d, bx, by, brx * 0.9, bry * 0.9, -math.pi * 0.5, math.pi * 0.4, 50, 30 * s, 9, (52, 54, 46, 255))
        bases, normais, alt = [], [], []
        for k in range(9):
            a = -math.pi * 0.55 + math.pi * 0.9 * k / 8
            bases.append((bx + math.cos(a) * brx * 0.95, by + math.sin(a) * bry * 0.95))
            normais.append((math.cos(a), math.sin(a)))
            alt.append((70 + 70 * math.sin(math.pi * (k + 0.5) / 9)) * s)
        _espinhos(d, bases, normais, alt, k_esp)
        # perna da frente (coxa forte, pé comprido)
        _membro(d, [(bx + 10 * s, by + 150 * s), (bx + 120 * s, by + 290 * s), (bx + 10 * s, fy - 70 * s), (bx - 60 * s, fy)], 72 * s, 22 * s)
        _garras(d, bx - 60 * s, fy, math.pi * 0.95, 40 * s)
        _pelagem(d, bx + 70 * s, by + 220 * s, 60 * s, 60 * s, -math.pi * 0.6, math.pi * 0.2, 22, 26 * s, 13, (40, 44, 36, 255))
        # pescoço e cabeça virada pra porta
        _membro(d, [(bx - 40 * s, by - 180 * s), (bx - 120 * s, by - 250 * s)], 80 * s, 64 * s)
        _pelagem(d, bx - 80 * s, by - 220 * s, 60 * s, 40 * s, math.pi * 1.0, math.pi * 1.9, 26, 34 * s, 11)
        olho = _cabeca(d, bx - 150 * s, by - 262 * s, s, boca, olho_k, ang=-0.05)
        # braço da frente arranhando
        y_m2 = by - 210 * s - arr * 80 * s
        _membro(d, [(bx - 40 * s, by - 130 * s), (bx - 190 * s, by - 40 * s - arr * 30 * s), (bx - 350 * s, y_m2)], 34 * s, 20 * s)
        _garras(d, bx - 350 * s, y_m2, math.pi * 1.0, 60 * s, 4, 0.35)
    # luz de contorno quente (a lanterna/porta) na borda de baixo-esquerda + sombra interna
    a = img.getchannel("A")
    sh = ImageChops.offset(a, int(10 * s), int(-8 * s))
    borda = ImageChops.subtract(a, sh).filter(ImageFilter.GaussianBlur(1.5 * s))
    rim = Image.new("RGBA", img.size, (255, 196, 130, 0))
    rim.putalpha(borda.point(lambda v: int(v * 0.32)))
    img.alpha_composite(rim)
    img = img.resize((W_ // SS, H_ // SS), Image.LANCZOS)
    return img, int(fx / SS), int(fy / SS), (olho[0] / SS, olho[1] / SS)


if __name__ == "__main__":
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    bg = Image.open(os.path.join(HERE, "bg", "curral.png")).convert("RGBA").crop((0, 0, 1296, 1100))
    for pose, x, k, b in (("agachado", 760, 1.0, 0.7), ("em_pe", 760, 1.0, 0.4)):
        im, ax, ay, _ = criatura_img(pose, 3, k, 1.0, b, 520)
        c = bg.copy()
        c.alpha_composite(im, (x - ax, 900 - ay))
        c.convert("RGB").save(os.path.join(HERE, "build", f"_criatura_{pose}.png"))
    print("ok")
