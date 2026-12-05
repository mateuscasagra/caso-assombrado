# -*- coding: utf-8 -*-
"""Cenários do Short "As pegadas do meu irmão" (lenda do Curupira), desenhados 100% em código e em CAMADAS para o motor 2.5D.
Nada de Figma ou imagem de IA. Formato Short: plano dos bonecos 1296x2304, fundo 1536 de largura (a câmera anda).

Perspectiva do chão (vale pra todos os cenários): horizonte em y=1100; a escala de quem pisa na linha y é (y-1100)/980
(1.0 em y=2080) e a profundidade de paralaxe é 980/(y-1100). Os bonecos do visual.py usam essas duas fórmulas.

Cenários (cada um com fundo + camadas soltas de profundidade própria, descritos em C25 no fim):
  mata_tarde   trilha na mata no fim de tarde (sol baixo laranja entre as árvores, a pegada grande na lama com a poça)
  mata_noite   a mesma mata de noite (lua, neblina, vaga-lumes)
  acude        a beira do açude no fim da tarde (vara de bambu, balde com lambaris, chinelo, varal) e a boca da trilha com o barbante
  clareira     clareira de lua cheia, com o tronco caído onde o Caio senta
  clareira_p   a mesma clareira com a trilha de pegadas da Dani (viradas pra trás) vindo da entrada da mata
Uso: python cenas.py [nome ...]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import config_ep
from materiais import Tela, bloom, escurecer, grade, grao, linhas, luz, mask_ellipse, mask_poly, mask_rect, neblina, pintar, poca, sombra, vinheta
from materiais import _ruido

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bg")
os.makedirs(OUT, exist_ok=True)
CURTO = config_ep.FORMATO == "short"
WW, H = (1296, 2304) if CURTO else (2304, 1296)     # plano dos bonecos
W = 1536 if CURTO else 2688                          # fundo mais largo (a câmera anda)

HOR, KK = 1100, 980                                   # horizonte e constante de perspectiva


def esc(y):
    """escala de quem pisa na linha y (1.0 em y=2080)"""
    return (y - HOR) / KK


def prof(y):
    """profundidade (paralaxe) do chão na linha y"""
    return KK / max(y - HOR, 120)


def trilha_x(y):
    """centro da trilha na linha y (serpenteia)"""
    return 800 + 110 * math.sin((y - HOR) / 520.0)


def R(box, raio=0, w=None):
    return mask_rect(w or W, H, box, raio)


def P(pts, w=None):
    return mask_poly(w or W, H, pts)


def E(box, w=None):
    return mask_ellipse(w or W, H, box)


def _salvar_sprite(lay, nome, blur=0):
    """RGBA do tamanho do fundo -> PNG recortado + .txt com a posição do recorte"""
    if blur:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    bb = lay.getchannel("A").getbbox()
    lay.crop(bb).save(os.path.join(OUT, nome + ".png"))
    with open(os.path.join(OUT, nome + ".txt"), "w") as f:
        f.write(f"{bb[0]} {bb[1]}")
    print("ok", nome)


def _comp(t, lay, k=1.0):
    """compõe uma camada RGBA (detalhes desenhados com ImageDraw) na Tela"""
    l = np.asarray(lay, np.float32)
    al = l[..., 3:4] / 255 * k
    t.a = t.a * (1 - al) + l[..., :3] * al


# ------------------------------------------------------------------ pedaços de natureza
def _faixa(t, y0, y1, stops):
    f = np.linspace(0, 1, y1 - y0)
    xs = [s[0] for s in stops]
    cols = np.stack([np.interp(f, xs, [s[1][c] for s in stops]) for c in range(3)], -1)
    t.a[y0:y1] = cols[:, None, :]


def _copas(y_base, alt, seed, raio=(36, 80), w=None):
    """máscara de uma linha de copas de árvore (recorte irregular) de 'y_base' pra cima"""
    w = w or W
    m = Image.new("L", (w, H), 0)
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(seed)
    x = -60
    while x < w + 60:
        r = rng.uniform(*raio)
        cy = y_base - alt * rng.uniform(0.3, 1.0)
        d.ellipse((x - r, cy - r * 0.8, x + r, cy + r * 0.8), fill=255)
        for _ in range(3):                                     # folhas soltas na borda
            ex, ey = x + rng.uniform(-r, r), cy - r * rng.uniform(0.5, 0.95)
            d.ellipse((ex - r * 0.25, ey - r * 0.2, ex + r * 0.25, ey + r * 0.2), fill=255)
        x += r * rng.uniform(0.55, 1.0)
    d.rectangle((-60, y_base - alt * 0.45, w + 60, y_base), fill=255)
    return m


def _tronco(t, x, base, topo, w0, w1, cor, seed, lado=0.6, rim=None, curva=0.0, w=None, contorno=2, gasto=0.4):
    """tronco de árvore (afunila, curva de leve, raiz aberta na base, casca com textura e musgo); devolve a máscara"""
    w = w or W
    n = 16
    ys = np.linspace(base, topo, n)
    cs = [x + curva * math.sin(i / n * 2.4 + seed) * (w0 + w1) * 0.5 for i in range(n)]
    ws = [w0 + (w1 - w0) * i / (n - 1) for i in range(n)]
    L = [(c - wd / 2, y) for c, wd, y in zip(cs, ws, ys)]
    Rr = [(c + wd / 2, y) for c, wd, y in zip(cs, ws, ys)]
    raiz = [(x - w0 * 1.1, base + w0 * 0.12), (x - w0 * 0.5, base - w0 * 0.5), (x + w0 * 0.5, base - w0 * 0.5), (x + w0 * 1.1, base + w0 * 0.12)]
    m = P(L + Rr[::-1], w)
    mr = P(raiz, w)
    mm = Image.fromarray(np.maximum(np.asarray(m), np.asarray(mr)))
    pintar(t, mm, cor, tex="madeira_v", seed=seed, escala=1.6, grad=(1.0, 0.78), lado=lado, ao=0.4, contorno=contorno, var=0.2, gasto=gasto)
    if rim:
        lado_pts = Rr if lado > 0 else L
        linhas(t, lambda d: d.line(lado_pts, fill=rim + (210,), width=max(3, int(w0 * 0.07)), joint="curve"), blur=1)
    return mm


def _folhas(d, cx, cy, r, cores, rng, n=60):
    """tufo de folhas pequenas (elipses inclinadas)"""
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = r * math.sqrt(rng.random())
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.7
        s = rng.uniform(5, 11)
        c = cores[int(rng.integers(0, len(cores)))]
        d.ellipse((x - s, y - s * 0.45, x + s, y + s * 0.45), fill=c + (230,))


def _capim(d, x, y, alt, cor, rng, n=7, abre=0.5):
    for k in range(n):
        bx = x + (k - n / 2) * alt * 0.05
        topo = (bx + rng.uniform(-1, 1) * alt * abre, y - alt * rng.uniform(0.6, 1.0))
        c = tuple(int(v * rng.uniform(0.8, 1.15)) for v in cor)
        d.polygon([(bx - alt * 0.025, y), topo, (bx + alt * 0.025, y)], fill=c + (255,))


def _samambaia(d, cx, base, alt, cor, rng, folhas=9):
    """samambaia: frondes em arco com folíolos dos dois lados"""
    for k in range(folhas):
        ang = -math.pi / 2 + (k - (folhas - 1) / 2) * 0.34 + rng.uniform(-0.08, 0.08)
        L = alt * rng.uniform(0.7, 1.05)
        pts = []
        for i in range(13):
            u = i / 12
            px = cx + math.cos(ang) * L * u
            py = base + math.sin(ang) * L * u + (u ** 2) * L * 0.35
            pts.append((px, py))
        c = tuple(int(v * rng.uniform(0.85, 1.12)) for v in cor)
        d.line(pts, fill=tuple(int(v * 0.6) for v in c) + (255,), width=max(2, int(alt * 0.012)))
        for i in range(2, 13):
            u = i / 12
            px, py = pts[i]
            ls = L * 0.2 * (1 - u * 0.65)
            tx, ty = pts[min(12, i + 1)][0] - pts[i - 1][0], pts[min(12, i + 1)][1] - pts[i - 1][1]
            nl = math.hypot(tx, ty) or 1
            nx, ny = -ty / nl, tx / nl
            for sg in (-1, 1):
                d.polygon([(px, py), (px + nx * sg * ls + tx / nl * ls * 0.55, py + ny * sg * ls + ty / nl * ls * 0.55 + ls * 0.25),
                           (px + tx / nl * ls * 0.25, py + ty / nl * ls * 0.25)], fill=c + (255,))


def _pegada_nitida(d, cx, cy, L, cor, rim, fy=0.8):
    """a pegada grande do gancho: sola + CINCO dedos redondos, cada um separado e com a borda clara (lida de longe). Dedos virados pra câmera (embaixo)."""
    perfil = [(0.0, 0.0), (0.04, 0.12), (0.14, 0.16), (0.32, 0.12), (0.5, 0.15), (0.66, 0.2), (0.8, 0.205), (0.88, 0.16), (0.92, 0.0)]

    def pt(u, v):
        return (cx + v * L, cy + (u - 0.5) * L * fy)
    sola = [pt(u, -w) for u, w in perfil] + [pt(u, w) for u, w in perfil][::-1]
    g = max(3, L * 0.03)
    d.polygon([(x + g * 0.6, y + g * 0.9) for x, y in sola], fill=rim + (255,))
    d.polygon(sola, fill=cor + (255,))
    d.ellipse((cx - 0.12 * L, cy + 0.12 * L * fy, cx + 0.12 * L, cy + 0.3 * L * fy), fill=tuple(min(255, int(v * 1.35)) for v in cor) + (255,))
    # contorno claro dentro da sola (a água na borda da marca)
    d.line(sola + [sola[0]], fill=tuple(int(v * 0.8) for v in rim) + (255,), width=int(g * 0.8), joint="curve")
    toes = [(-0.15, 0.93, 0.07), (-0.05, 0.985, 0.054), (0.04, 1.005, 0.05), (0.12, 0.99, 0.046), (0.19, 0.95, 0.04)]
    for v, u, r in toes:
        x, y = pt(u, v)
        rx, ry = r * L, r * L * fy * 1.15
        d.ellipse((x - rx - g, y - ry - g, x + rx + g, y + ry + g), fill=rim + (255,))
        d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=cor + (255,))
        d.ellipse((x - rx * 0.55, y - ry * 0.75, x + rx * 0.1, y - ry * 0.1), fill=tuple(min(255, int(v * 1.5)) for v in cor) + (255,))


def _pegada(d, cx, cy, L, sentido, cor, rim, fy=0.62, esq=False):
    """pegada de pé de criança na lama: sentido=+1 dedos pra BAIXO da tela (virados pra câmera), -1 dedos pra cima.
    L = comprimento total; fy = achatamento da perspectiva; esq=True espelha (pé esquerdo)"""
    lx = -1 if esq else 1
    # perfil da sola: (posição de 0=calcanhar a 1=ponta da planta, meia-largura)
    perfil = [(0.0, 0.0), (0.04, 0.12), (0.14, 0.16), (0.32, 0.12), (0.5, 0.15), (0.66, 0.2), (0.8, 0.205), (0.88, 0.16), (0.92, 0.0)]
    toes = [(-0.15, 1.0, 0.075), (-0.05, 1.08, 0.054), (0.04, 1.1, 0.05), (0.12, 1.08, 0.046), (0.19, 1.03, 0.04)]

    def pt(u, v):
        return (cx + lx * v * L, cy + sentido * (u - 0.5) * L * fy)

    def tudo(off, cc):
        esquerda = [pt(u, -w) for u, w in perfil]
        direita = [pt(u, w) for u, w in perfil][::-1]
        d.polygon([(x + off, y + off) for x, y in esquerda + direita], fill=cc)
        for v, u, r in toes:
            x, y = pt(u, v)
            d.ellipse((x + off - r * L, y + off - r * L * fy * 1.15, x + off + r * L, y + off + r * L * fy * 1.15), fill=cc)
    tudo(max(2, L * 0.035), rim + (255,))
    tudo(0, cor + (255,))


# ================================================================== MATA / CLAREIRA
PALETAS = dict(
    tarde=dict(ceu=[(0, (54, 62, 128)), (0.45, (150, 90, 130)), (0.8, (252, 150, 72)), (1.0, (255, 205, 130))],
               far=[(124, 92, 128), (92, 70, 104), (60, 50, 76)], neb=(255, 170, 110), chao=(100, 72, 44), chao2=(66, 46, 30),
               trilha=(150, 108, 70), tronco=(70, 52, 42), rim=(255, 176, 96), folha=[(120, 84, 40), (150, 100, 44), (96, 100, 44), (74, 60, 36)],
               verde=(52, 84, 46), verde2=(86, 110, 52)),
    noite=dict(ceu=[(0, (6, 12, 34)), (0.5, (18, 34, 78)), (1.0, (44, 74, 128))],
               far=[(34, 52, 96), (22, 34, 66), (12, 20, 42)], neb=(90, 120, 180), chao=(34, 44, 52), chao2=(16, 22, 30),
               trilha=(62, 74, 84), tronco=(22, 28, 44), rim=(150, 180, 235), folha=[(40, 52, 50), (56, 66, 56), (34, 44, 60), (28, 34, 40)],
               verde=(20, 46, 44), verde2=(36, 70, 62)),
)


def _ceu(t, pal, clareira=False):
    ytopo = 1500
    _faixa(t, 0, ytopo, pal["ceu"])
    n = _ruido(ytopo, W, 240, 5)
    n2 = _ruido(ytopo, W, 60, 6)
    cl = np.clip((n - 0.45) * 2.2, 0, 1) * np.clip((n2 - 0.3) * 1.5, 0, 1) * np.linspace(0.2, 1.0, ytopo)[:, None]
    cor = np.array(pal["neb"], np.float32)
    t.a[:ytopo] = t.a[:ytopo] * (1 - cl[..., None] * 0.42) + cor * cl[..., None] * 0.42


def _floresta_fundo(nome, var, trilha=True, clareira=False, pegadas=None, hero=False):
    pal = PALETAS["tarde" if var == "tarde" else "noite"]
    tarde = var == "tarde"
    rng = np.random.default_rng(sum(map(ord, nome)) % 1000 + 7)
    t = Tela(W, H, (40, 40, 50))
    _ceu(t, pal, clareira)
    # sol baixo (tarde) ou lua (noite)
    if tarde:
        luz(t, 860, 1060, 260, (255, 200, 120), 0.85, ry=240)
        luz(t, 860, 1060, 70, (255, 244, 210), 1.0)
        luz(t, 860, 1120, 700, (255, 140, 80), 0.28, ry=300)
    else:
        mx, my = (700, 520) if clareira else (360, 300)
        luz(t, mx, my, 360, (110, 150, 230), 0.32)
        luz(t, mx, my, 120, (200, 220, 255), 0.5)
        pintar(t, E((mx - 66, my - 66, mx + 66, my + 66)), (244, 242, 226), cor2=(214, 218, 220), ao=0.0, contorno=0, var=0.1)
        for (cx_, cy_, r_) in ((mx - 20, my - 14, 14), (mx + 22, my + 18, 11), (mx + 4, my - 30, 8), (mx - 28, my + 26, 7)):
            pintar(t, E((cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_)), (214, 214, 204), ao=0.0, contorno=0, var=0.05)
        for _ in range(70):
            x, y = rng.uniform(0, W), rng.uniform(0, 800)
            r_ = rng.uniform(1, 2.3)
            pintar(t, E((x - r_, y - r_, x + r_, y + r_)), (230, 235, 255), ao=0, contorno=0, var=0)
    # chão da mata (desenhado antes da última camada de árvores, que o esconde no horizonte): terra, folhas, sombras compridas
    pintar(t, R((0, 1180, W, H)), pal["chao"], cor2=pal["chao2"], tex="reboco", escala=1.3, grad=(0.95, 0.85), ao=0.0, contorno=0, var=0.22, gasto=0.35, seed=70)
    if clareira:                                           # clareira: terra batida clara no meio
        pintar(t, Image.fromarray(np.asarray(E((60, 1380, W - 60, 2420)).filter(ImageFilter.GaussianBlur(90)))), pal["trilha"], cor2=pal["chao"], tex="reboco", escala=1.0, ao=0.0, contorno=0, var=0.24, gasto=0.3, seed=71)
    if trilha and not clareira:
        pts_l, pts_r = [], []
        for y in range(1130, H + 41, 40):
            c = trilha_x(y)
            wd = (560 * esc(y) + 30) / 2
            pts_l.append((c - wd + 8 * math.sin(y * 0.1), y))
            pts_r.append((c + wd + 8 * math.cos(y * 0.13), y))
        pintar(t, P(pts_l + pts_r[::-1]), pal["trilha"], cor2=tuple(int(v * 0.8) for v in pal["trilha"]), tex="reboco", escala=0.8, grad=(0.95, 0.9),
               ao=0.0, contorno=0, var=0.26, gasto=0.45, seed=72)
    # faixas de sombra das árvores (vêm do horizonte em direção à câmera) alternando com faixas de luz
    def sombras(dd):
        for k in range(11):
            x0 = rng.uniform(-100, W + 100)
            wd = rng.uniform(30, 90)
            dx = (x0 - W / 2) * 1.6
            dd.polygon([(x0 - wd * 0.2, 1200), (x0 + wd * 0.2, 1200), (x0 + dx + wd * 3.2, H + 60), (x0 + dx - wd * 3.2, H + 60)],
                       fill=(8, 6, 14, 92 if tarde else 60))
    linhas(t, sombras, blur=10)
    # árvores do fundo: camadas de copas em tons cada vez mais escuros, troncos altos e neblina entre elas
    bases = (1210, 1300, 1420)
    alts = (260, 330, 400)
    alt_cl = -60 if clareira else 0
    for k in range(3):
        m = _copas(bases[k] + (60 if clareira else 0), alts[k] + alt_cl, 10 + k, raio=(34 + k * 10, 70 + k * 18))
        if k == 2 and trilha and not clareira:             # a trilha atravessa a parede de folhas e some na luz lá no fundo
            cor_ = Image.new("L", (W, H), 0)
            ImageDraw.Draw(cor_).polygon([(trilha_x(1100) - 40, 1000), (trilha_x(1100) + 40, 1000), (trilha_x(1500) + 220, 1500), (trilha_x(1500) - 220, 1500)], fill=255)
            m = Image.fromarray(np.minimum(np.asarray(m), 255 - np.asarray(cor_.filter(ImageFilter.GaussianBlur(12)))))
        pintar(t, m, pal["far"][k], cor2=tuple(int(v * 0.8) for v in pal["far"][k]), ao=0.0, contorno=0, var=0.1, tex="reboco", escala=0.5, seed=40 + k)
        if k < 2:
            neblina(t, bases[k] - 120, bases[k] + 90, cor=pal["neb"], k=0.32 if tarde else 0.28, seed=50 + k)
        for j in range(9 + k * 3):                          # troncos esguios subindo até o alto (as copas ficam fora do quadro)
            x = rng.uniform(0, W)
            if k == 2 and trilha and not clareira and abs(x - trilha_x(1300)) < 130:
                continue
            wd = (18 + k * 12) * rng.uniform(0.6, 1.6)
            cv = rng.uniform(0.78, 1.1)
            _tronco(t, x, bases[k] + rng.uniform(-50, 30), -60, wd, wd * 0.75, tuple(int(v * 0.9 * cv) for v in pal["far"][k]), 60 + k * 20 + j, lado=0.8 if tarde else -0.7,
                    rim=tuple(int(v * 0.7) for v in pal["rim"]), contorno=0, gasto=0.1, curva=rng.uniform(-0.05, 0.05))
        if k == 2:                                           # moita escura escondendo o pé das árvores (e o horizonte)
            mb = _copas(1470, 150, 77, raio=(40, 90))
            if trilha and not clareira:
                cor_ = Image.new("L", (W, H), 0)
                ImageDraw.Draw(cor_).polygon([(trilha_x(1100) - 70, 1000), (trilha_x(1100) + 70, 1000), (trilha_x(1500) + 260, 1520), (trilha_x(1500) - 260, 1520)], fill=255)
                mb = Image.fromarray(np.minimum(np.asarray(mb), 255 - np.asarray(cor_.filter(ImageFilter.GaussianBlur(14)))))
            pintar(t, mb, tuple(int(v * 0.8) for v in pal["verde"]), cor2=tuple(int(v * 0.5) for v in pal["verde"]), tex="reboco", escala=0.4, ao=0, contorno=0, var=0.2, seed=88)
            neblina(t, 1380, 1520, cor=pal["neb"], k=0.16, seed=58)
        if k == 1:
            neblina(t, 1250, 1450, cor=pal["neb"], k=0.2, seed=59)
    # copas de cima (a mata fecha por cima): folhas escuras penduradas nas bordas do quadro
    for k in range(2):
        ch = Image.new("L", (W, H), 0)
        dd = ImageDraw.Draw(ch)
        x = -80
        while x < W + 80:
            r = rng.uniform(60, 130)
            dd.ellipse((x - r, 20 - r * (0.6 + 0.5 * rng.random()) - 40 * k, x + r, 20 + r * rng.uniform(0.5, 1.4) + 120 * (1 - k) * rng.random() * (abs(x - W / 2) / (W / 2) + 0.2)), fill=255)
            x += r * 0.9
        pintar(t, ch, tuple(int(v * (0.55 - 0.15 * k)) for v in pal["far"][2]), tex="reboco", escala=0.5, ao=0, contorno=0, var=0.1, seed=80 + k)
    # a luz no chão: faixa de sol entrando pela mata (tarde) ou luar em manchas (noite)
    if tarde:
        for k in range(5):
            luz(t, 720 + k * 90, 1500 + k * 110, 220, (255, 170, 90), 0.20, ry=60)
        luz(t, 840, 1300, 240, (255, 170, 90), 0.4, ry=70)
    else:
        for k in range(4):
            luz(t, 420 + k * 260, 1600 + (k % 2) * 260, 200, (110, 150, 220), 0.17, ry=70)
    # detalhes do chão (folhas secas, galhos, capim, pedras, pegadas) numa camada só
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(230):
        y = rng.uniform(1220, H)
        x = rng.uniform(0, W)
        e = esc(y)
        s = 24 * e
        _folhas(d, x, y, s, pal["folha"], rng, n=3)
    for _ in range(26):                                     # galhos caídos
        y = rng.uniform(1300, H - 40)
        x = rng.uniform(0, W)
        e = esc(y)
        a = rng.uniform(-0.5, 0.5)
        L = rng.uniform(60, 160) * e
        d.line((x, y, x + math.cos(a) * L, y + math.sin(a) * L * 0.3), fill=tuple(int(v * 0.8) for v in pal["tronco"]) + (255,), width=max(2, int(5 * e)))
    for _ in range(60):                                      # tufos de capim e pedrinhas
        y = rng.uniform(1260, H - 30)
        x = rng.uniform(0, W)
        if trilha and not clareira and abs(x - trilha_x(y)) < 280 * esc(y) * 0.9:
            continue
        _capim(d, x, y, 90 * esc(y) + 14, pal["verde2"], rng, n=7)
    for _ in range(26):
        y = rng.uniform(1300, H - 20)
        x = rng.uniform(0, W)
        e = esc(y)
        d.ellipse((x - 18 * e, y - 9 * e, x + 18 * e, y + 8 * e), fill=tuple(int(v * 0.8) for v in pal["chao"]) + (255,))
    # pegadas do Caio na trilha (dedos virados pra câmera = o pé está virado pra trás, o caminho vai pra dentro da mata)
    if trilha and not clareira:
        k = 0
        for y in range(1230, 2200, 62):
            if hero and 1600 < y < 1790:
                continue
            e = esc(y)
            lado = -1 if k % 2 else 1
            _pegada(d, trilha_x(y) + lado * 52 * e, y, 150 * e, 1, tuple(int(v * 0.5) for v in pal["trilha"]), tuple(int(min(255, v * 1.1)) for v in pal["trilha"]),
                    esq=lado < 0)
            k += 1
    if hero:                                                  # a pegada grande, bem na frente: lama, dedos nítidos, poça com o céu
        _pegada_nitida(d, 930, 1690, 360, (50, 30, 20), (236, 176, 116))
    if pegadas:                                               # a trilha da Dani (clareira): dedos pra fora, pra trás (viradas pra saída)
        for (px, py, L, lado) in pegadas:
            _pegada(d, px, py, L, 1, (22, 26, 36), (150, 178, 214), fy=0.8, esq=lado < 0)       # lama escura com a borda iluminada pela lua: dedos legíveis
    _comp(t, lay)
    if pegadas:                                               # luar mais forte sobre a trilha dela (as marcas precisam aparecer)
        luz(t, 640, 2130, 520, (130, 168, 230), 0.22, ry=300)
    if hero:
        poca(t, (1050, 1660, 1230, 1740), (255, 170, 100), k=0.9, seed=3)
        poca(t, (640, 1760, 780, 1810), (255, 190, 120), k=0.75, seed=4)
    # luzes e acabamento
    if tarde:
        # raios de sol (faixas translúcidas saindo do sol)
        def raios(dd):
            for k in range(9):
                a = math.radians(-70 + k * 16 + rng.uniform(-3, 3))
                x0, y0 = 860, 1060
                L = 1900
                dd.polygon([(x0 - 18, y0), (x0 + 18, y0), (x0 + math.sin(a) * L + 90, y0 + math.cos(a) * L * -1 + 2300), (x0 + math.sin(a) * L - 90, y0 + math.cos(a) * L * -1 + 2300)],
                           fill=(255, 190, 110, 26))
        linhas(t, raios, blur=14)
        grade(t, sombra=(0.86, 0.9, 1.2), luzes=(1.12, 1.0, 0.86))
        bloom(t, 200, 34, 0.6)
    else:
        neblina(t, 1500, 1900, cor=(80, 110, 160), k=0.22, seed=9)
        grade(t, sombra=(0.78, 0.9, 1.25), luzes=(0.95, 1.02, 1.1))
        bloom(t, 190, 30, 0.7)
    grao(t, 4, 33 + len(nome))
    t.salvar(os.path.join(OUT, nome + "_fundo.png"))
    print("ok", nome + "_fundo")


def _floresta_sprites(nome, var, clareira=False):
    """árvores do meio (d=1.6, atrás dos bonecos) e primeiro plano desfocado (d=0.62, na frente)"""
    pal = PALETAS["tarde" if var == "tarde" else "noite"]
    tarde = var == "tarde"
    rng = np.random.default_rng(99 + len(nome))
    base = 1712
    # --- meio
    t = Tela(W, H, (0, 0, 0))
    ms = []
    xs = ((90, 150), (330, 112), (1330, 140), (1490, 100)) if not clareira else ((70, 150), (250, 110), (1360, 140), (1500, 110))
    for i, (x, wd) in enumerate(xs):
        ms.append(_tronco(t, x, base, -200, wd, wd * 0.7, pal["tronco"], 110 + i, lado=0.8 if tarde else -0.7, rim=pal["rim"], curva=0.04))
    # galhos grossos e cipós
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x, wd in xs:
        for k in range(3):
            y = base - 360 - k * 330
            sg = 1 if x < W / 2 else -1
            d.line((x, y, x + sg * rng.uniform(110, 220), y - rng.uniform(40, 120)), fill=pal["tronco"] + (255,), width=int(wd * 0.22))
        cx_ = x + (1 if x < W / 2 else -1) * wd * 0.9
        for k in range(4):
            d.line((cx_ + k * 10, 0, cx_ + k * 10 + rng.uniform(-30, 30), base - 500 - k * 200), fill=pal["verde"] + (255,), width=5)
    _comp(t, lay)
    ma = Image.new("L", (W, H), 0)
    for m in ms:
        ma = Image.fromarray(np.maximum(np.asarray(ma), np.asarray(m)))
    ma = Image.fromarray(np.maximum(np.asarray(ma), np.asarray(lay.getchannel("A"))))
    t.a *= 0.95
    im = t.rgba()
    im.putalpha(ma)
    _salvar_sprite(im, nome + "_meio")
    # --- primeiro plano
    t = Tela(W, H, (0, 0, 0))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for cx_ in (-30, 120, 1380, 1560):
        _samambaia(d, cx_, H + 40, 640 if cx_ in (-30, 1560) else 440, pal["verde"], rng, folhas=10)
    for _ in range(80):
        x = rng.uniform(-40, W + 40) if rng.random() < 0.5 else rng.choice([rng.uniform(-40, 260), rng.uniform(1280, W + 40)])
        if nome == "clareira_p" and 300 < x < 1230:                # o meio do chão fica livre: as pegadas dela têm de aparecer
            continue
        _capim(d, x, H + 20, rng.uniform(260, 520), pal["verde2"], rng, n=4, abre=0.3)
    tr = _tronco(t, 20, H + 60, -100, 280, 200, tuple(int(v * 0.7) for v in pal["tronco"]), 150, lado=0.7 if tarde else -0.7, rim=pal["rim"], contorno=3)
    for k in range(5):                                       # cipós pendurados no alto
        x = 260 + k * 230 + rng.uniform(-40, 40)
        d.line((x, -20, x + rng.uniform(-40, 40), 300 + rng.uniform(0, 260)), fill=pal["verde"] + (255,), width=int(rng.uniform(6, 12)))
    _comp(t, lay)
    ma = Image.fromarray(np.maximum(np.asarray(tr), np.asarray(lay.getchannel("A"))))
    t.a *= 0.55 if not tarde else 0.62
    if tarde:
        luz(t, 90, 900, 220, (255, 150, 80), 0.1, ry=500)
    im = t.rgba()
    im.putalpha(ma)
    _salvar_sprite(im, nome + "_frente", blur=8)


def mata_tarde():
    _floresta_fundo("mata_tarde", "tarde", hero=True)
    _floresta_sprites("mata_tarde", "tarde")


def mata_noite():
    _floresta_fundo("mata_noite", "noite")
    _floresta_sprites("mata_noite", "noite")


# ------------------------------------------------------------------ clareira de lua cheia
CL_TRONCO = (240, 1690, 700, 1850)      # tronco caído (x0, topo, x1, base): é nele que o Caio senta


def _tronco_caido():
    """o tronco caído da clareira: camada do plano dos bonecos (entra atrás do Caio)"""
    pal = PALETAS["noite"]
    t = Tela(WW, H, (0, 0, 0))
    x0, y0, x1, y1 = CL_TRONCO
    m = P([(x0, y0 + 30), (x0 + 40, y0), (x1 - 30, y0 + 6), (x1, y0 + 40), (x1 + 10, y1 - 30), (x1 - 40, y1), (x0 + 30, y1 - 4), (x0 - 10, y1 - 36)], WW)
    sombra(t, m, 0, 36, 26, 0.5)
    pintar(t, m, (72, 56, 48), cor2=(40, 32, 30), tex="madeira", seed=210, escala=1.7, grad=(1.2, 0.7), lado=-0.6, ao=0.5, contorno=3, var=0.22, gasto=0.5)
    pintar(t, E((x1 - 52, y0 + 6, x1 + 14, y1 - 6), WW), (150, 128, 96), cor2=(110, 92, 70), tex="madeira", seed=211, ao=0.4, contorno=3, var=0.2)   # corte da ponta
    linhas(t, lambda d: [d.ellipse((x1 - 40 + k * 4, y0 + 24 + k * 6, x1 + 2 - k * 4, y1 - 24 - k * 6), outline=(90, 70, 50, 170), width=2) for k in range(5)])
    pintar(t, P([(x0 + 50, y0 + 6), (x0 + 250, y0 + 4), (x0 + 230, y0 + 30), (x0 + 70, y0 + 34)], WW), (60, 96, 58), tex="tecido", seed=212, ao=0.2, contorno=0, var=0.3)  # musgo
    luz(t, 640, y0 - 20, 380, (120, 160, 230), 0.22, ry=60)
    grade(t)
    im = t.rgba()
    mk = Image.fromarray(np.maximum(np.asarray(m), np.asarray(E((x1 - 52, y0 + 6, x1 + 14, y1 - 6), WW))))
    im.putalpha(mk)
    im.save(os.path.join(OUT, "cl25_tronco.png"))
    print("ok cl25_tronco")


def _pegadas_dani():
    """trilha da Dani vindo da entrada da mata (embaixo à esquerda) até onde ela está: dedos virados pra fora (pra trás)"""
    pts = []
    for k, y in enumerate(range(2250, 1825, -85)):
        e = esc(y)
        x = 560 + (2250 - y) * 0.2          # a trilha vem da entrada (embaixo) e chega aos pés dela (plano x ~ 590 = fundo ~ 710)
        pts.append((x + (-36 if k % 2 else 36) * e * 1.4, y, 190 * e, -1 if k % 2 else 1))
    return pts


def clareira():
    _floresta_fundo("clareira", "noite", trilha=False, clareira=True)
    _floresta_sprites("clareira", "noite", clareira=True)
    _tronco_caido()


def clareira_p():
    _floresta_fundo("clareira_p", "noite", trilha=False, clareira=True, pegadas=_pegadas_dani())
    _floresta_sprites("clareira_p", "noite", clareira=True)


# ================================================================== AÇUDE no fim da tarde (cena 1)
AC_AGUA = (1010, 1500)            # linhas da água (da margem de lá até a margem daqui)
AC_TRILHA = (1180, 1760)          # boca da trilha (x, y do pé do tronco com o barbante)


def acude():
    pal = PALETAS["tarde"]
    rng = np.random.default_rng(404)
    t = Tela(W, H, (40, 40, 50))
    _ceu(t, pal)
    luz(t, 380, 1010, 300, (255, 200, 120), 0.85, ry=260)
    luz(t, 380, 1010, 80, (255, 246, 214), 1.0)
    # margem de lá: árvores baixas em 3 camadas + coqueiro
    for k, (b, a) in enumerate(((1020, 150), (1060, 190), (1100, 220))):
        pintar(t, _copas(b, a, 300 + k, raio=(30 + k * 12, 64 + k * 14)), pal["far"][k], cor2=tuple(int(v * 0.8) for v in pal["far"][k]),
               ao=0.0, contorno=0, var=0.08, tex="reboco", escala=0.5, seed=330 + k)
        if k < 2:
            neblina(t, b - 60, b + 60, cor=pal["neb"], k=0.3, seed=340 + k)
    # água: reflexo do céu, caminho do sol, ondas
    y0, y1 = AC_AGUA
    _faixa(t, y0, y1, [(0, (210, 130, 110)), (0.35, (180, 100, 112)), (1.0, (62, 66, 104))])
    n = _ruido(y1 - y0, W, 40, 31)
    t.a[y0:y1] *= (0.9 + 0.2 * n)[..., None]
    luz(t, 380, y0 + 110, 100, (255, 200, 130), 0.7, ry=330)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(300):
        y = rng.uniform(y0 + 6, y1 - 10)
        x = rng.uniform(0, W)
        f = (y - y0) / (y1 - y0)
        L = 20 + 120 * f
        cor = (255, 214, 160, int(120 * (1 - abs(x - 380) / 700))) if abs(x - 380) < 700 else (120, 130, 180, 40)
        d.line((x, y, x + L, y), fill=cor, width=int(1 + 3 * f))
    _comp(t, lay)
    pintar(t, P([(0, y0 - 4), (W, y0 - 4), (W, y0 + 10), (0, y0 + 10)]), (74, 60, 80), ao=0, contorno=0, var=0.1)    # margem de lá (linha escura)
    # margem de cá: barranco de terra e grama
    yb = y1 - 50
    bar = [(0, yb)] + [(x, yb + 22 * math.sin(x / 90) + 12 * math.sin(x / 31)) for x in range(0, W + 40, 40)] + [(W, H), (0, H)]
    pintar(t, P(bar), pal["chao"], cor2=pal["chao2"], tex="reboco", escala=1.3, grad=(0.98, 0.84), ao=0, contorno=0, var=0.24, gasto=0.35, seed=71)
    pintar(t, P([(0, yb - 18), (W, yb - 18), (W, yb + 26), (0, yb + 26)]), (92, 100, 48), cor2=(80, 70, 42), tex="tecido", ao=0, contorno=0, var=0.3, seed=72)  # grama da beirada
    # trilha de terra que sai da beirada e entra na mata (à direita)
    tx, ty = AC_TRILHA
    pintar(t, P([(tx - 220, H), (tx + 260, H), (tx + 120, ty), (tx - 40, ty)]), pal["trilha"], cor2=tuple(int(v * 0.8) for v in pal["trilha"]), tex="reboco",
           escala=0.8, ao=0, contorno=0, var=0.26, gasto=0.4, seed=73)
    # a borda da mata à direita: parede de copas com troncos, a trilha entra por ela
    ramp = (np.clip((np.arange(W) - 980) / 260, 0, 1) * 255).astype(np.uint8)[None, :].repeat(H, 0)
    mf = Image.fromarray((np.asarray(_copas(1730, 760, 505, raio=(46, 100))).astype(np.float32) * ramp / 255).astype(np.uint8))
    pintar(t, mf, pal["far"][2], cor2=tuple(int(v * 0.7) for v in pal["far"][2]), tex="reboco", escala=0.5, ao=0, contorno=0, var=0.12, seed=506)
    for j in range(9):
        x = rng.uniform(1040, W)
        wd = rng.uniform(40, 90)
        _tronco(t, x, 1740, -60, wd, wd * 0.8, tuple(int(v * rng.uniform(0.8, 1.1)) for v in pal["far"][2]), 520 + j, lado=-0.5, rim=None, contorno=0, gasto=0.1)
    mb = Image.fromarray((np.asarray(_copas(1790, 110, 507, raio=(40, 80))).astype(np.float32) * ramp / 255).astype(np.uint8))
    pintar(t, mb, tuple(int(v * 0.75) for v in pal["verde"]), cor2=tuple(int(v * 0.5) for v in pal["verde"]), tex="reboco", escala=0.4, ao=0, contorno=0, var=0.2, seed=508)
    neblina(t, 1620, 1760, cor=pal["neb"], k=0.18, seed=509)
    luz(t, 640, 1750, 420, (255, 170, 90), 0.22, ry=110)
    luz(t, 640, 2150, 520, (255, 160, 90), 0.14, ry=160)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(260):
        y = rng.uniform(1560, H)
        x = rng.uniform(0, W)
        _folhas(d, x, y, 30 * esc(y), pal["folha"], rng, n=4)
    for _ in range(70):
        y = rng.uniform(1540, H - 20)
        x = rng.uniform(0, W)
        if abs(x - (tx + 20)) < 230 and y > ty:
            continue
        _capim(d, x, y, 120 * esc(y) + 16, pal["verde2"], rng, n=7)
    # o balde com os lambaris (à esquerda), o chinelo do Caio (de lado) e a vara de bambu caída
    bx, by = 250, 2040
    d.ellipse((bx - 120, by - 8, bx + 120, by + 40), fill=(20, 14, 12, 120))
    _comp(t, lay)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # vara de bambu caída na grama: segmentos com nós e a linha até a água
    p0, p1 = (330, 2230), (1010, 1930)
    d.line((p0, p1), fill=(24, 18, 12, 255), width=24)
    d.line((p0, p1), fill=(176, 150, 82, 255), width=17)
    d.line((p0[0], p0[1] - 5, p1[0], p1[1] - 5), fill=(222, 200, 128, 255), width=4)
    for k in range(1, 9):
        u = k / 9
        px, py = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
        d.line((px - 3, py - 12, px + 3, py + 12), fill=(96, 78, 40, 255), width=4)
    d.line((p1, (1100, 1870), (1090, 1640), (1010, 1560)), fill=(240, 230, 210, 160), width=2)
    d.ellipse((1002, 1552, 1018, 1568), fill=(230, 60, 50, 255))
    # chinelo de dedo do Caio (azul, tira branca em V), caído de lado
    cx_, cy_ = 600, 2150
    def sola(off, cor):
        pts = []
        for k in range(28):
            a_ = k / 28 * 2 * math.pi
            rx = 86 * (1.0 if math.sin(a_) > 0 else 1.0)
            larg = 36 + 16 * (0.5 + 0.5 * math.cos(a_))                  # mais largo na frente (ponta)
            x_, y_ = math.cos(a_) * rx, math.sin(a_) * larg * 0.62
            pts.append((cx_ + x_ * 0.96 - y_ * 0.25 + off, cy_ + y_ + x_ * 0.18 + off))
        d.polygon(pts, fill=cor)
    sola(6, (14, 10, 10, 255))
    sola(0, (36, 104, 196, 255))
    d.line((cx_ + 58, cy_ + 12, cx_ + 8, cy_ - 22), fill=(245, 245, 240, 255), width=9)
    d.line((cx_ + 58, cy_ + 12, cx_ + 16, cy_ + 26), fill=(245, 245, 240, 255), width=9)
    d.ellipse((cx_ + 52, cy_ + 6, cx_ + 66, cy_ + 20), fill=(245, 245, 240, 255))
    # balde de lata com lambaris
    d.polygon([(bx - 86, by - 150), (bx + 86, by - 150), (bx + 70, by), (bx - 70, by)], fill=(26, 20, 16, 255))
    d.polygon([(bx - 82, by - 146), (bx + 82, by - 146), (bx + 66, by - 4), (bx - 66, by - 4)], fill=(120, 126, 132, 255))
    d.polygon([(bx - 82, by - 146), (bx - 30, by - 146), (bx - 24, by - 4), (bx - 66, by - 4)], fill=(150, 156, 162, 255))
    d.ellipse((bx - 86, by - 166, bx + 86, by - 134), fill=(20, 16, 14, 255))
    d.ellipse((bx - 80, by - 162, bx + 80, by - 138), fill=(40, 60, 70, 255))
    for k in range(4):                                       # lambaris prateados na água do balde
        fx = bx - 48 + k * 30
        d.ellipse((fx - 18, by - 156 + (k % 2) * 6, fx + 18, by - 142 + (k % 2) * 6), fill=(196, 206, 214, 255))
        d.polygon([(fx + 16, by - 149 + (k % 2) * 6), (fx + 30, by - 156 + (k % 2) * 6), (fx + 30, by - 142 + (k % 2) * 6)], fill=(176, 186, 194, 255))
    d.arc((bx - 80, by - 250, bx + 80, by - 70), 200, 340, fill=(24, 20, 16, 255), width=7)
    _comp(t, lay)
    luz(t, 380, 1500, 600, (255, 170, 100), 0.12, ry=120)
    grade(t, sombra=(0.86, 0.9, 1.2), luzes=(1.12, 1.0, 0.86))
    bloom(t, 200, 34, 0.6)
    grao(t, 4, 77)
    t.salvar(os.path.join(OUT, "acude_fundo.png"))
    print("ok acude_fundo")

    # o tronco da boca da trilha com o barbante vermelho + varal de pesca (atrás dos bonecos)
    t = Tela(W, H, (0, 0, 0))
    ms = [_tronco(t, tx + 20, ty + 30, -200, 150, 100, pal["tronco"], 120, lado=0.8, rim=pal["rim"], curva=0.03)]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line((tx - 40, 1450, tx + 90, 1470), fill=(30, 10, 10, 255), width=14)             # barbante vermelho amarrado no tronco (laço e pontas)
    d.line((tx - 40, 1450, tx + 90, 1470), fill=(220, 36, 40, 255), width=9)
    d.line((tx + 90, 1470, tx + 104, 1540), fill=(220, 36, 40, 255), width=7)
    d.line((tx - 40, 1450, tx - 62, 1512), fill=(220, 36, 40, 255), width=7)
    # varal de pesca: dois postes de bambu e a linha com dois peixes e uma rede
    for px in (90, 520):
        d.line((px, 1700, px + 8, 1180), fill=(24, 18, 12, 255), width=20)
        d.line((px, 1700, px + 8, 1180), fill=(168, 140, 78, 255), width=13)
    d.line((98, 1200, 530, 1210), fill=(30, 26, 22, 255), width=4)
    for k, px in enumerate((190, 300, 410)):
        py = 1204 + (k % 2) * 2
        d.line((px, py, px, py + 34), fill=(30, 26, 22, 255), width=3)
        d.ellipse((px - 14, py + 30, px + 14, py + 118), fill=(24, 20, 20, 255))
        d.ellipse((px - 11, py + 33, px + 11, py + 114), fill=(150, 160, 170, 255) if k != 1 else (190, 150, 90, 255))
        d.polygon([(px - 10, py + 108), (px + 10, py + 108), (px, py + 138)], fill=(120, 130, 140, 255))
    _comp(t, lay)
    ma = Image.fromarray(np.maximum(np.asarray(ms[0]), np.asarray(lay.getchannel("A"))))
    t.a *= 0.98
    im = t.rgba()
    im.putalpha(ma)
    _salvar_sprite(im, "acude_meio")
    # primeiro plano: capim alto e folhas desfocados
    t = Tela(W, H, (0, 0, 0))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(70):
        x = rng.choice([rng.uniform(-40, 330), rng.uniform(1220, W + 40)])
        _capim(d, x, H + 20, rng.uniform(260, 560), pal["verde2"], rng, n=4, abre=0.3)
    for cx_ in (-30, 1560):
        _samambaia(d, cx_, H + 40, 560, pal["verde"], rng, folhas=9)
    _comp(t, lay)
    t.a *= 0.6
    luz(t, 90, 2000, 200, (255, 150, 80), 0.1)
    im = t.rgba()
    im.putalpha(lay.getchannel("A"))
    _salvar_sprite(im, "acude_frente", blur=8)


# ------------------------------------------------------------------ cenários 2.5D que o motor usa (o ep.py lê este C25)
# fundo: PNG em bg/; chao: (y do fundo, profundidade); sprites: (nome, d, desfoque com foco no boneco)
CHAO = ((0, 3.0), (1400, 3.0), (1500, 2.45), (1753, 1.5), (2080, 1.0), (2304, 0.85))
C25 = dict(
    mata_tarde=dict(fundo="mata_tarde_fundo", chao=CHAO, sprites=(("mata_tarde_meio", 1.6, 0), ("mata_tarde_frente", 0.62, 0)), desfoque=7),
    mata_lemb=dict(fundo="mata_tarde_fundo", chao=CHAO, sprites=(("mata_tarde_meio", 1.6, 0),), desfoque=7),
    mata_noite=dict(fundo="mata_noite_fundo", chao=CHAO, sprites=(("mata_noite_meio", 1.6, 0), ("mata_noite_frente", 0.62, 0)), desfoque=7),
    acude=dict(fundo="acude_fundo", chao=CHAO, sprites=(("acude_meio", 1.3, 0), ("acude_frente", 0.62, 0)), desfoque=7),
    clareira=dict(fundo="clareira_fundo", chao=CHAO, sprites=(("clareira_meio", 1.6, 0), ("clareira_frente", 0.62, 0)), desfoque=7),
    clareira_p=dict(fundo="clareira_p_fundo", chao=CHAO, sprites=(("clareira_p_meio", 1.6, 0), ("clareira_p_frente", 0.62, 0)), desfoque=7),
)
TODOS = dict(mata_tarde=mata_tarde, mata_noite=mata_noite, acude=acude, clareira=clareira, clareira_p=clareira_p)

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODOS):
        TODOS[n]()
