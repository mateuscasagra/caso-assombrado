# -*- coding: utf-8 -*-
"""IMAGEM do longo "Chupa-Cabra no sítio do meu avô" (1997).

VISUAL = {cena: dict(bg=..., cam25=[(deixa, cx, cy, zoom, avanço), ...], foco=..., actors=[...], fx=..., tensao=...)}
  cena = a mesma chave de falas.FALAS; deixa = 0 | "w:palavra" | "end-0.5"; cx/cy em px do plano dos bonecos (2304x1296)
  actors: bonecos (ACT/dict), camadas (dict(layer=...)) e desenhos (dict(desenho="nome", ...)); d25 = profundidade
          (1.0 = plano dos bonecos; 1.6 = a parede do fundo das salas; 2.0 = a casa/curral lá atrás no terreiro)
  tensao=0..1 a trilha; fx=dict(shake=(deixa, deixa)); red_flash/flash="w:palavra"; beam=[(deixa, fx, fy, raio)] a lanterna
Sem cartão de título: o rótulo do capítulo vem de falas.chapter (sobre a cena). Perigo na tela em 2 s.
REVELAÇÃO (curadoria): do gancho à cena 4 a criatura só aparece como SILHUETA preta com os olhos nítidos; pele cinza e espinhos
na cena 5; as mãos e a boca aberta só na cena 17. Ela está sempre de corpo inteiro na cena (regra 46).
Desenhos novos (d_<nome>) estão registrados em DESENHOS no fim da biblioteca.
"""
import math
import os
from functools import lru_cache

import numpy as np

from motor import *  # noqa: F401,F403  (ACT, cue, ease, Image, ImageDraw, ImageFilter, DESENHOS, CURTO, glow_sprite...)
from motor import _alpha, _fx, _fy

import cenas as C
import criatura as CR
from cast import CAIO, CAIO_ADULTO, FILHO, VO, VO_DIA, VO_PIJAMA

TITULO = dict(linhas=("", "", ""), fundo="quarto_fundo")      # sem cartão de título neste episódio
LINE = (16, 12, 12, 255)
PELE = (88, 96, 84, 255)
PELE_ESC = (46, 52, 46, 255)
UNHA = (14, 10, 12, 255)

LUZ_BG = dict(quarto=((0.92, 0.96, 1.1), (0.62, 0.68, 0.9), -1, (255, 170, 100)),
              terreiro_dia=((1.02, 1.02, 1.04), (0.86, 0.86, 0.9), 1, (225, 232, 255)),
              terreiro_noite=((0.78, 0.86, 1.1), (0.52, 0.6, 0.86), 1, (150, 180, 255)),
              curral_noite=((0.78, 0.86, 1.1), (0.5, 0.58, 0.84), 1, (150, 180, 255)),
              curral_dia=((1.02, 1.02, 1.04), (0.86, 0.86, 0.9), 1, (225, 232, 255)),
              parede_janela=((1.02, 1.02, 1.04), (0.88, 0.88, 0.92), 1, (225, 232, 255)),
              sala_noite=((1.05, 0.96, 0.9), (0.6, 0.64, 0.86), -1, (255, 176, 100)),
              sala_manha=((1.04, 1.02, 0.96), (0.88, 0.88, 0.9), -1, (255, 236, 180)),
              cozinha=((1.08, 0.96, 0.86), (0.66, 0.66, 0.86), 1, (255, 150, 80)),
              quarto_vo=((1.02, 1.02, 1.04), (0.86, 0.86, 0.9), -1, (225, 235, 255)),
              apto=((0.84, 0.9, 1.12), (0.56, 0.62, 0.9), -1, (120, 150, 255)),
              alojamento=((1.0, 0.96, 0.92), (0.6, 0.66, 0.9), -1, (255, 190, 120)))


# ================================================================== biblioteca de desenhos
def _spr(nome):
    key = ("spr_", nome)
    if key not in motor_cache:
        im = Image.open(os.path.join(C.OUT, nome + ".png")).convert("RGBA")
        ox, oy = map(int, open(os.path.join(C.OUT, nome + ".txt")).read().split())
        motor_cache[key] = (im, ox, oy)
    return motor_cache[key]


import motor as _m  # noqa: E402
motor_cache = _m._cache


def _quando(sh, a, t):
    """True se o desenho está 'ligado': de <= t < some"""
    if a.get("de") is not None and t < cue(sh, a["de"]):
        return False
    return not (a.get("some") is not None and t >= cue(sh, a["some"]))


def _tint(im, k, cor=(0, 0, 0)):
    """mistura a cor (escurecer) sem mexer no alfa"""
    arr = np.asarray(im, np.float32).copy()
    arr[..., :3] = arr[..., :3] * (1 - k) + np.array(cor, np.float32) * k
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def _glow(w, x, y, r, cor, k=0.8):
    g = glow_sprite(int(r), cor)
    w.alpha_composite(_alpha(g, k), (int(x - g.width / 2), int(y - g.height / 2)))


# ---------------------------------------------------------------- a criatura
def d_criatura(w, sh, a, t):
    """o Chupa-Cabra de corpo inteiro (criatura.py). pos=(x pés, y pés), H, pose 'agachado'|'em_pe', escuro 0..1 (1 = silhueta preta),
    flip (vira pra direita), pende=True (de cabeça pra baixo, pés no ponto pos), clip=(x0,y0,x1,y1), olhos=False (olhos desenhados à parte),
    espinhos/olhos_acesos = deixas, pula = deixa (cai do alto), alfa"""
    if not _quando(sh, a, t):
        return
    cx, base = a["pos"]
    H = a.get("H", 340)
    pose = a.get("pose", "agachado")
    k_esp = a.get("k_esp", 1.0)
    if a.get("espinhos") is not None:
        k_esp = 0.4 + 0.6 * ease((t - cue(sh, a["espinhos"])) / 0.4)
    k_esp = round(k_esp * 10) / 10
    olho_k = round(a.get("olho_k", 1.0) * 5) / 5
    fase = int(t * (a.get("vel", 5))) % 24
    boca = a.get("boca", 0.35)
    im, ax, ay, (ex, ey) = CR.criatura_img(pose, fase, k_esp, olho_k, boca, H)
    esc = a.get("escuro", 0.0)
    if esc > 0:
        im = _tint(im, esc)
    if a.get("flip"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ax, ex = im.width - ax, im.width - ex
    if a.get("pende"):
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
        ay, ey = im.height - ay, im.height - ey
    dy = 0
    if a.get("pula") is not None:
        dy = -(1 - ease((t - cue(sh, a["pula"])) / 0.35)) * 900
    if a.get("sobe") is not None:
        dy = ease((t - cue(sh, a["sobe"])) / 0.5) * -a.get("sobe_px", 500)
    # "respira": sobe e desce uns pixels
    dy += math.sin(t * 2.2) * 3
    x0, y0 = int(cx - ax), int(base - ay + dy)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    lay.alpha_composite(im, (x0, y0)) if x0 >= 0 and y0 >= 0 else lay.paste(im, (x0, y0))
    if a.get("clip"):
        cl = Image.new("L", w.size, 0)
        ImageDraw.Draw(cl).rectangle(a["clip"], fill=255)
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(cl))))
    if a.get("alfa", 1.0) < 1:
        lay = _alpha(lay, a["alfa"])
    w.alpha_composite(lay)
    if a.get("olhos", True) and olho_k > 0:
        gx, gy = x0 + ex, y0 + ey
        if not a.get("clip") or (a["clip"][0] < gx < a["clip"][2] and a["clip"][1] < gy < a["clip"][3]):
            _glow(w, gx, gy, H * 0.2, (255, 30, 20), 0.35 + 0.6 * olho_k)


def d_olhos(w, sh, a, t):
    """dois olhos vermelhos de fenda, nítidos (pos=(x,y), r); pisca raro. 'sempre' = sem piscar"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    r = a.get("r", 14)
    if not a.get("sempre") and (t % 3.3) > 3.2:
        return
    sep = a.get("sep", r * 2.6)
    for sg in (-1, 1):
        ex = x + sg * sep / 2
        _glow(w, ex, y, r * 4, (255, 30, 20), 0.55)
        d = ImageDraw.Draw(w)
        d.ellipse((ex - r * 1.2, y - r * 0.55, ex + r * 1.2, y + r * 0.55), fill=(255, 70, 50, 255))
        d.ellipse((ex - r * 0.28, y - r * 0.55, ex + r * 0.28, y + r * 0.55), fill=(40, 4, 4, 255))


@lru_cache(maxsize=64)
def _cabeca_frente(boca10, dentes, escuro10):
    """cabeça da criatura de frente (alongada, pele cinza, olhos de fenda, mandíbula com dois dentes de agulha). 520x680"""
    S = 2
    Wd, Ht = 520 * S, 680 * S
    im = Image.new("RGBA", (Wd, Ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = S
    cx = Wd / 2
    boca = boca10 / 10
    # pescoço fino e pelagem
    d.polygon([(cx - 70 * s, 520 * s), (cx + 70 * s, 520 * s), (cx + 120 * s, 680 * s), (cx - 120 * s, 680 * s)], fill=PELE_ESC, outline=LINE)
    # orelhas pontudas
    for sg in (-1, 1):
        d.polygon([(cx + sg * 100 * s, 150 * s), (cx + sg * 215 * s, 20 * s), (cx + sg * 150 * s, 250 * s)], fill=PELE_ESC, outline=LINE)
        d.polygon([(cx + sg * 118 * s, 160 * s), (cx + sg * 192 * s, 56 * s), (cx + sg * 150 * s, 230 * s)], fill=(110, 70, 72, 255))
    # crânio alongado
    d.ellipse((cx - 128 * s, 50 * s, cx + 128 * s, 470 * s), fill=PELE, outline=LINE, width=6 * s)
    d.chord((cx - 120 * s, 250 * s, cx + 120 * s, 470 * s), 0, 180, fill=(70, 78, 66, 255))
    d.ellipse((cx - 70 * s, 90 * s, cx + 20 * s, 190 * s), fill=(110, 120, 104, 255))       # brilho da testa
    # pelagem eriçada no alto da cabeça
    rng = np.random.default_rng(4)
    for k in range(34):
        ang = math.pi * (1.08 + 0.84 * k / 33)
        bx, by = cx + math.cos(ang) * 120 * s, 260 * s + math.sin(ang) * 205 * s
        L = rng.uniform(34, 70) * s
        da = rng.uniform(-0.3, 0.3)
        d.line((bx, by, bx + math.cos(ang + da) * L, by + math.sin(ang + da) * L), fill=(30, 30, 28, 255), width=int(rng.integers(5, 9)) * s)
    # sobrancelha pesada, olhos de fenda
    d.polygon([(cx - 110 * s, 178 * s), (cx, 150 * s), (cx + 110 * s, 178 * s), (cx + 100 * s, 205 * s), (cx, 190 * s), (cx - 100 * s, 205 * s)], fill=PELE_ESC, outline=LINE)
    for sg in (-1, 1):
        ex, ey = cx + sg * 58 * s, 228 * s
        d.polygon([(ex - sg * 42 * s, ey + 8 * s), (ex + sg * 40 * s, ey - 16 * s), (ex + sg * 30 * s, ey + 22 * s), (ex - sg * 20 * s, ey + 30 * s)],
                  fill=(255, 70, 50, 255), outline=LINE)
        d.ellipse((ex - 6 * s, ey - 10 * s, ex + 6 * s, ey + 24 * s), fill=(30, 4, 4, 255))
    # focinho com narinas
    d.polygon([(cx - 36 * s, 290 * s), (cx + 36 * s, 290 * s), (cx + 52 * s, 380 * s), (cx - 52 * s, 380 * s)], fill=(78, 86, 72, 255), outline=LINE)
    for sg in (-1, 1):
        d.ellipse((cx + sg * 22 * s - 9 * s, 330 * s, cx + sg * 22 * s + 9 * s, 350 * s), fill=LINE)
    # boca: fechada (linha) ou aberta (mandíbula desce, dentes pequenos e DOIS dentes de agulha em cima)
    jy = 392 * s
    ab = boca * 110 * s
    d.polygon([(cx - 78 * s, jy - 8 * s), (cx + 78 * s, jy - 8 * s), (cx + 62 * s, jy + 70 * s + ab), (cx, jy + 96 * s + ab), (cx - 62 * s, jy + 70 * s + ab)],
              fill=PELE_ESC, outline=LINE)
    if boca > 0.05:
        d.polygon([(cx - 70 * s, jy), (cx + 70 * s, jy), (cx + 54 * s, jy + 56 * s + ab), (cx - 54 * s, jy + 56 * s + ab)], fill=(96, 12, 20, 255))
        for k in range(7):
            x = cx - 60 * s + k * 20 * s
            d.polygon([(x - 6 * s, jy), (x + 6 * s, jy), (x, jy + 22 * s)], fill=(230, 222, 196, 255))
            d.polygon([(x - 6 * s, jy + 56 * s + ab), (x + 6 * s, jy + 56 * s + ab), (x, jy + 34 * s + ab)], fill=(230, 222, 196, 255))
        if dentes:
            for sg in (-1, 1):                          # os dois dentes de agulha, bem mais compridos e finos
                x = cx + sg * 34 * s
                d.polygon([(x - 5 * s, jy), (x + 5 * s, jy), (x, jy + (70 + 80 * boca) * s)], fill=(250, 246, 226, 255), outline=LINE)
                d.line((x, jy + 4 * s, x, jy + (60 + 70 * boca) * s), fill=(255, 255, 255, 255), width=2 * s)
    else:
        d.line((cx - 78 * s, jy + 2 * s, cx + 78 * s, jy + 2 * s), fill=LINE, width=7 * s)
        d.arc((cx - 80 * s, jy - 30 * s, cx + 80 * s, jy + 30 * s), 10, 170, fill=LINE, width=5 * s)
    im = im.resize((Wd // S, Ht // S), Image.LANCZOS)
    if escuro10:
        im = _tint(im, escuro10 / 10)
    return im


def d_cabeca(w, sh, a, t):
    """cabeça da criatura de frente. pos=(x,y) do centro do rosto, s (escala), boca 0..1 (ou deixa abre=...), dentes, escuro, gira=graus (cabeça
    invertida = 180), desce=(deixa, px) a cabeça desce devagar, olhos_k"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    s = a.get("s", 1.0)
    boca = a.get("boca", 0.0)
    if a.get("abre") is not None:
        boca = ease((t - cue(sh, a["abre"])) / 0.9) * a.get("boca_max", 0.85)
    im = _cabeca_frente(int(round(boca * 10)), bool(a.get("dentes")), int(round(a.get("escuro", 0) * 10)))
    if a.get("gira"):
        im = im.rotate(a["gira"], expand=True, resample=Image.BICUBIC)
    if s != 1.0:
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    dy = 0
    if a.get("desce") is not None:
        dy = ease((t - cue(sh, a["desce"][0])) / 2.5) * a["desce"][1]
    dy += math.sin(t * 1.6) * 3
    w.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2 + dy)))
    ey = y - im.height / 2 + dy + (228 if not a.get("gira") else im.height - 228) * s
    for sg in (-1, 1):
        _glow(w, x + sg * 58 * s, ey, 46 * s, (255, 30, 20), 0.5 if not a.get("fraco") else 0.3)


def d_maos(w, sh, a, t):
    """as duas mãos compridas, de dedo fino demais e unha preta, agarrando a borda de cima (y) do encosto: pos=(x centro, y da borda),
    sep = distância entre as mãos"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    s = a.get("s", 1.0)
    sep = a.get("sep", 300)
    k = ease((t - cue(sh, a["de"])) / 0.6) if a.get("de") is not None else 1.0
    d = ImageDraw.Draw(w)
    for sg in (-1, 1):
        hx = x + sg * sep / 2
        # dorso da mão em cima da borda e dedos longos curvando pra baixo, na frente do encosto
        d.ellipse((hx - 46 * s, y - 40 * s, hx + 46 * s, y + 18 * s), fill=PELE, outline=LINE, width=4)
        for j in range(4):
            fx = hx + (j - 1.5) * 24 * s
            L = (150 + 20 * (j % 2)) * s * (0.4 + 0.6 * k)
            pts = [(fx, y), (fx + sg * 4 * s, y + L * 0.4), (fx + sg * 14 * s, y + L * 0.75), (fx + sg * 8 * s, y + L)]
            d.line(pts, fill=LINE, width=int(17 * s), joint="curve")
            d.line(pts, fill=PELE, width=int(11 * s), joint="curve")
            for q in (0.4, 0.75):
                px, py = pts[1 if q == 0.4 else 2]
                d.ellipse((px - 7 * s, py - 7 * s, px + 7 * s, py + 7 * s), fill=PELE_ESC)
            d.polygon([(pts[3][0] - 6 * s, pts[3][1] - 8 * s), (pts[3][0] + 6 * s, pts[3][1] - 8 * s), (pts[3][0] + 2 * s, pts[3][1] + 24 * s * k)], fill=UNHA)


def d_pe3(w, sh, a, t):
    """pé cinza de três dedos com unha preta (pos = calcanhar, s, ang). 'desce'=(deixa0, deixa1, px): desce pra baixo"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    s = a.get("s", 1.0)
    dy = 0
    if a.get("desce"):
        t0, t1 = cue(sh, a["desce"][0]), cue(sh, a["desce"][1])
        dy = ease((t - t0) / max(t1 - t0, 0.1)) * a["desce"][2] - a["desce"][2]
        if t >= cue(sh, a.get("sobe", 1e9)) if isinstance(a.get("sobe", 1e9), str) else False:
            dy = -a["desce"][2]
    d = ImageDraw.Draw(w)
    y += dy
    d.polygon([(x - 26 * s, y - 220 * s), (x + 26 * s, y - 220 * s), (x + 20 * s, y), (x - 20 * s, y)], fill=PELE, outline=LINE)      # canela fina
    d.ellipse((x - 30 * s, y - 20 * s, x + 30 * s, y + 24 * s), fill=PELE, outline=LINE, width=4)
    for j, ang in enumerate((-0.5, 0.0, 0.5)):
        tx, ty = x + math.sin(ang) * 120 * s, y + 14 * s + math.cos(ang) * 70 * s
        d.line((x, y + 6 * s, tx, ty), fill=LINE, width=int(26 * s))
        d.line((x, y + 6 * s, tx, ty), fill=PELE, width=int(18 * s))
        d.polygon([(tx - 7 * s, ty - 4 * s), (tx + 7 * s, ty - 4 * s), (tx + math.sin(ang) * 22 * s, ty + 24 * s)], fill=UNHA)


def d_pegada(w, sh, a, t):
    """pegada de três dedos no chão de terra (pos, s, fresca=True: brilha de úmida). 'ang' gira"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    s = a.get("s", 1.0)
    im = Image.new("RGBA", (260, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = 130, 190
    for sg, (ox, oy, ang) in enumerate(((-52, -20, -0.35), (0, -50, 0.0), (52, -20, 0.35))):
        tx, ty = cx + ox + math.sin(ang) * 80, cy + oy - math.cos(ang) * 90
        d.line((cx + ox * 0.4, cy + 10, tx, ty), fill=(40, 28, 24, 235), width=34)
        d.ellipse((tx - 14, ty - 18, tx + 14, ty + 6), fill=(30, 20, 18, 255))
        d.polygon([(tx - 5, ty - 12), (tx + 5, ty - 12), (tx, ty - 42)], fill=(20, 14, 14, 255))
    d.ellipse((cx - 44, cy - 18, cx + 44, cy + 46), fill=(40, 28, 24, 235))
    if a.get("fresca"):
        d.arc((cx - 40, cy - 14, cx + 40, cy + 42), 200, 320, fill=(200, 220, 255, 190), width=5)
        d.ellipse((cx - 6, cy - 8, cx + 6, cy + 2), fill=(220, 230, 255, 170))
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    if a.get("ang"):
        im = im.rotate(a["ang"], expand=True, resample=Image.BICUBIC)
    sc = s * (1 - 0.0)
    im = im.resize((int(im.width * sc), int(im.height * sc * a.get("achata", 0.55))), Image.LANCZOS)
    w.alpha_composite(im, (int(x - im.width / 2), int(y - im.height * 0.6)))


def d_trilha(w, sh, a, t):
    """rastro de pegadas de três dedos indo de pos0 até pos1 e, do lado, dois sulcos paralelos de calcanhar arrastado (sulcos=True)"""
    if not _quando(sh, a, t):
        return
    (x0, y0), (x1, y1) = a["pos0"], a["pos1"]
    n = a.get("n", 7)
    d = ImageDraw.Draw(w)
    if a.get("sulcos"):
        for off in (-18, 18):
            pts = [(x0 + (x1 - x0) * u / 12, y0 + off + (y1 - y0) * u / 12 + math.sin(u) * 4) for u in range(13)]
            d.line(pts, fill=(60, 44, 36, 230), width=12, joint="curve")
            d.line([(px, py - 4) for px, py in pts], fill=(180, 140, 110, 150), width=3, joint="curve")
    for k in range(n):
        u = k / max(n - 1, 1)
        px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - (45 if a.get("sulcos") else 0) + (14 if k % 2 else -14)
        d_pegada(w, sh, dict(pos=(px, py), s=a.get("s", 0.8) * (1 - 0.3 * u), ang=-90 * (1 if x1 > x0 else -1)), t)


def d_baba(w, sh, a, t):
    """gota de baba quente que pinga (de uma deixa), cai e escorre: pos=(x, y de onde cai), cai=px"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    u = (t - cue(sh, a["de"])) / 0.5 if a.get("de") is not None else 0
    q = min(max(u, 0), 1)
    yy = y + q * a.get("cai", 120) ** 1.0 * q
    d = ImageDraw.Draw(w)
    if u < 1:
        d.ellipse((x - 8, yy - 14, x + 8, yy + 10), fill=(226, 236, 226, 220), outline=(120, 140, 130, 255))
    else:
        yy = y + a.get("cai", 120)
        d.ellipse((x - 14, yy - 3, x + 14, yy + 6), fill=(226, 236, 226, 170))
        d.line((x, yy + 4, x + 2, yy + 4 + min(60, (u - 1) * 40)), fill=(226, 236, 226, 130), width=5)


# ---------------------------------------------------------------- vidro embaçado, riscos, trinco
@lru_cache(maxsize=4)
def _embacado(wd, hh, seed):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (wd, hh), (206, 220, 232, 96))
    d = ImageDraw.Draw(im)
    for _ in range(90):
        x, y = rng.uniform(0, wd), rng.uniform(0, hh)
        r = rng.uniform(10, 60)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(226, 236, 244, int(rng.uniform(18, 60))))
    for _ in range(26):                               # gotas escorrendo
        x, y = rng.uniform(0, wd), rng.uniform(0, hh * 0.7)
        d.line((x, y, x + rng.uniform(-3, 3), y + rng.uniform(30, 120)), fill=(240, 246, 250, 90), width=3)
    return im.filter(ImageFilter.GaussianBlur(2))


def d_vidro(w, sh, a, t):
    """vidro embaçado da janela (box = caixa do vidro), por cima de quem está lá fora; as divisórias de madeira; riscos=[deixa...] cada uma
    abre três riscos de cima pra baixo no embaçado (o luar passa por eles); testa=deixa (marca oval de uma testa, escorrendo);
    trinco=(t0,t1) gira o trinco aos trancos; luz_longe=(t0,t1) o facho do Vô balançando ao longe"""
    x0, y0, x1, y1 = a["box"]
    wd, hh = x1 - x0, y1 - y0
    fog = _embacado(wd, hh, a.get("seed", 3)).copy()
    d = ImageDraw.Draw(fog)
    if a.get("luz_longe"):
        l0, l1 = cue(sh, a["luz_longe"][0]), cue(sh, a["luz_longe"][1])
        if l0 <= t < l1:
            lx, ly = wd * 0.7 + math.sin(t * 3.1) * 34, hh * 0.82 + math.sin(t * 4.3) * 12
            g = glow_sprite(60, (255, 220, 150))
            fog.alpha_composite(_alpha(g, 0.9), (int(lx - g.width / 2), int(ly - g.height / 2)))
    cut = Image.new("L", fog.size, 0)
    dc = ImageDraw.Draw(cut)
    luzr = Image.new("RGBA", fog.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(luzr)
    for ri, rc in enumerate(a.get("riscos", [])):
        u = (t - cue(sh, rc)) / 0.35
        if u <= 0:
            continue
        u = min(u, 1.0)
        for j in range(3):
            xr = wd * (0.36 + 0.1 * j) + ri * 6
            pts = [(xr + k * 2, hh * (0.12 + 0.58 * u * k / 8)) for k in range(9)]
            pts = [(px + math.sin(k * 1.3 + j) * 3, py) for k, (px, py) in enumerate(pts)]
            dc.line(pts, fill=255, width=11)
            dl.line(pts, fill=(170, 200, 255, 170), width=4)
    if a.get("testa") is not None and t >= cue(sh, a["testa"]):
        u = ease((t - cue(sh, a["testa"])) / 0.8)
        cx, cy = wd * 0.5, hh * 0.55
        dc.ellipse((cx - 70, cy - 85, cx + 70, cy + 85), fill=int(255 * u))
        dc.ellipse((cx - 50, cy - 62, cx + 50, cy + 62), fill=int(120 * u))
        dc.line((cx - 20, cy + 80, cx - 18, cy + 80 + 80 * u), fill=int(255 * u), width=8)
        dc.line((cx + 30, cy + 80, cx + 28, cy + 80 + 120 * u), fill=int(255 * u), width=6)
    al = np.asarray(fog.getchannel("A"), np.float32) * (1 - np.asarray(cut, np.float32) / 255)
    fog.putalpha(Image.fromarray(al.astype(np.uint8)))
    fog.alpha_composite(luzr)
    w.alpha_composite(fog, (x0, y0))
    d = ImageDraw.Draw(w)
    madeira = (126, 92, 62, 255)
    d.rectangle(((x0 + x1) / 2 - 10, y0, (x0 + x1) / 2 + 10, y1), fill=madeira, outline=LINE)
    d.rectangle((x0, (y0 + y1) / 2 - 8, x1, (y0 + y1) / 2 + 8), fill=madeira, outline=LINE)
    if a.get("trinco"):
        t0, t1 = cue(sh, a["trinco"][0]), cue(sh, a["trinco"][1])
        ang = 0
        if t >= t0:
            u = min((t - t0) / max(t1 - t0, 0.1), 1.0)
            ang = int(u * 6) / 6 * 90 + (math.sin(t * 40) * 4 if u < 1 else 0)
        tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
        tl = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        dd = ImageDraw.Draw(tl)
        dd.rounded_rectangle((60, 52, 112, 68), 6, fill=(60, 58, 60, 255), outline=LINE, width=3)
        dd.ellipse((48, 48, 72, 72), fill=(90, 88, 90, 255), outline=LINE, width=3)
        tl = tl.rotate(-ang, center=(60, 60), resample=Image.BICUBIC)
        w.alpha_composite(tl, (int(tx - 60), int(ty - 60)))


def d_lamp(w, sh, a, t):
    """cone de luz (lanterna/lampião) a partir de pos para a direita/esquerda: pos=(x,y), dir=±1, alcance, aberto"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    L, ab = a.get("alcance", 700), a.get("aberto", 120)
    dr = a.get("dir", 1)
    k = a.get("k", 0.35) * (0.92 + 0.08 * math.sin(t * 9))
    lay = Image.new("RGBA", (int(L) + 40, int(ab * 2) + 40), (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon([(0, ab + 20), (L, 20), (L, 2 * ab + 20)], fill=a.get("cor", (255, 236, 180)) + (int(255 * k),))
    lay = lay.filter(ImageFilter.GaussianBlur(14))
    if dr < 0:
        lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
        w.alpha_composite(lay, (int(x - L - 40), int(y - ab - 20)))
    else:
        w.alpha_composite(lay, (int(x), int(y - ab - 20)))


# ---------------------------------------------------------------- portas, relógio, fogão
def d_porta(w, sh, a, t):
    """peça de porta (sprite de cenas.py: 'sala_porta' | 'cozinha_porta' | 'sala_porta_fundo') que treme com as pancadas.
    treme=[(t0,t1)...] intervalos de tranco, forca; marcas=deixa (riscos de unha com lascas), fresta=deixa (a luz do luar entra por riscos),
    abre=(t0,t1) a folha gira devagar e abre (sala_porta_fundo), some_folha=deixa (a folha não é desenhada: a porta já abriu)"""
    if a.get("some_folha") is not None and t >= cue(sh, a["some_folha"]):
        return
    im, ox, oy = _spr(a["sprite"])
    dx = dy = 0
    for t0, t1 in a.get("treme", []):
        t0, t1 = cue(sh, t0), cue(sh, t1)
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0)
            dx += math.sin(t * 61) * 7 * (1 - u * 0.5) * a.get("forca", 1.0)
            dy += math.sin(t * 43) * 4 * a.get("forca", 1.0)
    im = im.copy()
    if a.get("marcas") is not None and t >= cue(sh, a["marcas"]):
        n = min(9, int((t - cue(sh, a["marcas"])) * 4) + 3)
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(5)
        for _ in range(n):
            mx, my = rng.uniform(30, im.width - 90), rng.uniform(40, im.height - 260)
            L, ang = rng.uniform(120, 240), rng.uniform(1.25, 1.5)
            for j in range(3):
                o = j * 18
                d.line((mx + o, my, mx + o + math.cos(ang) * L * 0.2, my + math.sin(ang) * L), fill=(214, 176, 126, 255), width=6)
                d.line((mx + o + 4, my + 2, mx + o + 4 + math.cos(ang) * L * 0.2, my + 2 + math.sin(ang) * L), fill=(30, 18, 14, 255), width=3)
    if a.get("abre"):
        t0, t1 = cue(sh, a["abre"][0]), cue(sh, a["abre"][1])
        u = ease((t - t0) / max(t1 - t0, 0.1))
        if u > 0:
            nw = max(8, int(im.width * (1 - 0.75 * u)))
            im = im.resize((nw, im.height), Image.BILINEAR)
            # a abertura deixa passar o luar azul do quarto
            hole = Image.new("RGBA", (im.width, im.height), (0, 0, 0, 0))
            _ = hole
            vao = Image.new("RGBA", (_spr(a["sprite"])[0].width, im.height), (26, 36, 90, int(255 * u)))
            w.alpha_composite(vao, (ox, oy))
            _glow(w, ox + vao.width / 2, oy + im.height * 0.5, 160, (110, 140, 255), 0.5 * u)
    if a.get("fresta") is not None and t >= cue(sh, a["fresta"]):
        k = min(1.0, (t - cue(sh, a["fresta"])) / 1.2)
        d = ImageDraw.Draw(w)
        for j in range(3):
            xx = ox + im.width * (0.35 + 0.12 * j)
            d.line((xx + dx, oy + 90, xx + 6 + dx, oy + 90 + (im.height - 220) * k), fill=(170, 200, 255, 255), width=5)
    w.alpha_composite(im, (int(ox + dx), int(oy + dy)))
    if a.get("poeira") is not None and t >= cue(sh, a["poeira"]):
        d = ImageDraw.Draw(w)
        rng = np.random.default_rng(int(t * 6))
        for _ in range(16):
            px, py = rng.integers(ox - 10, ox + im.width + 10), oy - 10 + rng.integers(0, 340)
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(226, 206, 176, 150))


def d_pendulo(w, sh, a, t):
    """pêndulo do relógio de parede (na janelinha da caixa de cenas.SL_RELOGIO); treme=[(t0,t1)] com as pancadas"""
    x0, y0, x1, y1 = C.SL_RELOGIO
    cx = (x0 + x1) / 2
    ang = math.sin(t * 3.2) * 0.35
    dx = 0
    for t0, t1 in a.get("treme", []):
        if cue(sh, t0) <= t < cue(sh, t1):
            dx = math.sin(t * 55) * 3
    d = ImageDraw.Draw(w)
    py0, L = y0 + 126, 98
    px, py = cx + math.sin(ang) * L + dx, py0 + math.cos(ang) * L
    d.line((cx, py0, px, py), fill=(190, 160, 90, 255), width=4)
    d.ellipse((px - 15, py - 15, px + 15, py + 15), fill=(214, 176, 90, 255), outline=LINE, width=3)


def d_fogao(w, sh, a, t):
    """a boca do fogão a lenha (cenas.CZ_BOCA): brasa pulsando; cinza=(deixa) cai da boca; pe=(deixa, deixa_sai) o pé de três dedos desce pela chaminé;
    fogo=(deixa, deixa_fim) labareda enche a cozinha de luz laranja"""
    bx0, by0, bx1, by1 = C.CZ_BOCA
    cx = (bx0 + bx1) / 2
    p = 0.7 + 0.3 * math.sin(t * 5.3) * math.sin(t * 2.1 + 1)
    pe_on = False
    if a.get("pe"):
        pe_on = cue(sh, a["pe"][0]) <= t < cue(sh, a["pe"][1])
    if a.get("pe") and pe_on:
        u = ease((t - cue(sh, a["pe"][0])) / 2.2)
        d_pe3(w, sh, dict(pos=(cx, by0 - 220 + 330 * u), s=0.8), t)
    d = ImageDraw.Draw(w)
    fogo = a.get("fogo") and cue(sh, a["fogo"][0]) <= t < cue(sh, a["fogo"][1])
    if fogo:
        u = (t - cue(sh, a["fogo"][0]))
        k = min(1.0, u / 0.25)
        for j in range(9):
            fx = bx0 + 20 + j * (bx1 - bx0 - 40) / 8
            hgt = (150 + 90 * math.sin(t * 17 + j * 2.1)) * k + 40
            d.polygon([(fx - 24, by1 - 6), (fx + 24, by1 - 6), (fx + 8, by1 - hgt * 0.6), (fx, by1 - hgt)], fill=(255, 150 + (j % 3) * 30, 40, 235))
        _glow(w, cx, by0 + 40, 520, (255, 140, 50), 0.7 * k)
        _glow(w, cx, by0 - 200, 260, (255, 190, 90), 0.6 * k)
    else:
        _glow(w, cx, by1 - 40, 130 * p, (255, 110, 40), 0.55 * p)
        d.ellipse((bx0 + 24, by1 - 40, bx1 - 24, by1 - 6), fill=(255, int(100 + 50 * p), 40, 255))
        for j in range(6):
            d.ellipse((bx0 + 36 + j * 26, by1 - 30 + (j % 2) * 6, bx0 + 56 + j * 26, by1 - 12), fill=(255, 190, 70, int(180 * p)))
    if a.get("cinza") is not None and t >= cue(sh, a["cinza"]) and (not a.get("fim_cinza") or t < cue(sh, a["fim_cinza"])):
        rng = np.random.default_rng(int(t * 20))
        u = t - cue(sh, a["cinza"])
        for j in range(26):
            px = cx + rng.normal(0, 40)
            py = by1 + ((u * 120 + j * 9) % 220) - 20
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(170, 170, 170, 210))
        d.ellipse((cx - 70, by1 + 150, cx + 70, by1 + 175), fill=(150, 150, 150, 130))


# ---------------------------------------------------------------- bichos
def d_galinha(w, sh, a, t):
    """galinha caída de lado no terreiro: branca, crista vermelha, olho em X, perninhas pra cima, penas soltas (pos, s)"""
    cx, cy = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.ellipse((cx - 130 * s, cy + 36 * s, cx + 140 * s, cy + 74 * s), fill=(0, 0, 0, 80))
    for dx, dy in ((-200, 52), (180, 34), (-110, 80), (220, 76)):
        d.ellipse((cx + (dx - 18) * s, cy + (dy - 7) * s, cx + (dx + 18) * s, cy + (dy + 7) * s), fill=(236, 232, 224, 255), outline=LINE, width=2)
    for dx in (-30, 30):
        d.line((cx + dx * s, cy - 36 * s, cx + (dx + 14) * s, cy - 110 * s), fill=(230, 150, 50, 255), width=int(8 * s))
        d.line((cx + (dx + 14) * s, cy - 110 * s, cx + (dx + 32) * s, cy - 124 * s), fill=(230, 150, 50, 255), width=int(6 * s))
        d.line((cx + (dx + 14) * s, cy - 110 * s, cx + (dx - 4) * s, cy - 126 * s), fill=(230, 150, 50, 255), width=int(6 * s))
    d.ellipse((cx - 120 * s, cy - 64 * s, cx + 100 * s, cy + 56 * s), fill=(240, 236, 228, 255), outline=LINE, width=5)
    d.polygon([(cx - 110 * s, cy - 18 * s), (cx - 176 * s, cy - 54 * s), (cx - 168 * s, cy + 8 * s)], fill=(226, 222, 214, 255), outline=LINE)
    d.ellipse((cx + 66 * s, cy - 36 * s, cx + 158 * s, cy + 46 * s), fill=(240, 236, 228, 255), outline=LINE, width=4)
    d.polygon([(cx + 92 * s, cy - 34 * s), (cx + 104 * s, cy - 66 * s), (cx + 118 * s, cy - 40 * s), (cx + 132 * s, cy - 68 * s), (cx + 142 * s, cy - 32 * s)],
              fill=(214, 40, 40, 255), outline=LINE)
    d.polygon([(cx + 154 * s, cy - 6 * s), (cx + 190 * s, cy + 4 * s), (cx + 154 * s, cy + 14 * s)], fill=(240, 170, 40, 255), outline=LINE)
    d.line((cx + 104 * s, cy - 8 * s, cx + 122 * s, cy + 10 * s), fill=LINE, width=5)
    d.line((cx + 122 * s, cy - 8 * s, cx + 104 * s, cy + 10 * s), fill=LINE, width=5)
    if a.get("furinhos"):
        for dx, dy in ((0, 0), (22, 8)):
            d.ellipse((cx + (86 + dx) * s - 6, cy + (34 + dy) * s - 6, cx + (86 + dx) * s + 6, cy + (34 + dy) * s + 6), fill=(40, 10, 12, 255))


def d_cabra(w, sh, a, t):
    """cabra caída de lado, com os dois furinhos no pescoço (pos, s)"""
    cx, cy = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.ellipse((cx - 190 * s, cy + 46 * s, cx + 220 * s, cy + 96 * s), fill=(0, 0, 0, 90))
    for dx in (-110, -60, 60, 110):
        d.line((cx + dx * s, cy + 30 * s, cx + (dx + 40) * s, cy + 104 * s), fill=LINE, width=int(16 * s))
        d.line((cx + dx * s, cy + 30 * s, cx + (dx + 40) * s, cy + 104 * s), fill=(206, 202, 192, 255), width=int(9 * s))
    d.ellipse((cx - 180 * s, cy - 76 * s, cx + 150 * s, cy + 68 * s), fill=(214, 210, 200, 255), outline=LINE, width=6)
    for k in range(4):
        d.arc((cx - 140 * s + k * 60 * s, cy - 46 * s, cx - 80 * s + k * 60 * s, cy + 10 * s), 200, 340, fill=(180, 176, 166, 255), width=4)
    d.polygon([(cx + 110 * s, cy - 50 * s), (cx + 196 * s, cy - 66 * s), (cx + 206 * s, cy + 10 * s), (cx + 120 * s, cy + 28 * s)], fill=(214, 210, 200, 255), outline=LINE)
    d.ellipse((cx + 166 * s, cy - 104 * s, cx + 290 * s, cy), fill=(220, 216, 206, 255), outline=LINE, width=5)
    d.polygon([(cx + 196 * s, cy - 96 * s), (cx + 158 * s, cy - 160 * s), (cx + 218 * s, cy - 104 * s)], fill=(150, 130, 100, 255), outline=LINE)
    d.polygon([(cx + 236 * s, cy - 100 * s), (cx + 224 * s, cy - 168 * s), (cx + 258 * s, cy - 100 * s)], fill=(150, 130, 100, 255), outline=LINE)
    d.arc((cx + 228 * s, cy - 70 * s, cx + 256 * s, cy - 50 * s), 0, 180, fill=LINE, width=4)
    if a.get("furinhos", True):
        for dx, dy in ((0, 0), (32, 10)):
            x_, y_ = cx + (146 + dx) * s, cy + (-24 + dy) * s
            d.ellipse((x_ - 8, y_ - 8, x_ + 8, y_ + 8), fill=(40, 10, 12, 255))
            d.ellipse((x_ - 13, y_ - 13, x_ + 13, y_ + 13), outline=(150, 40, 40, 200), width=3)


def _cachorro(d, x, base, s, cor, mancha, estado, t, seed):
    tr = math.sin(t * 40 + seed) * 3 if estado == "cala" else 0
    x += tr
    late = estado == "late" and (int(t * 5 + seed) % 2 == 0)
    d.ellipse((x - 90 * s, base - 14 * s, x + 90 * s, base + 14 * s), fill=(0, 0, 0, 90))
    d.ellipse((x - 70 * s, base - 150 * s, x + 70 * s, base), fill=cor, outline=LINE, width=5)
    if mancha:
        d.ellipse((x - 20 * s, base - 120 * s, x + 55 * s, base - 50 * s), fill=mancha)
    d.line((x + 60 * s, base - 20 * s, x + 120 * s, base - 70 * s), fill=LINE, width=int(16 * s))
    d.line((x + 60 * s, base - 20 * s, x + 120 * s, base - 70 * s), fill=cor, width=int(9 * s))
    for dx in (-30, 30):
        d.rectangle((x + dx * s - 12 * s, base - 70 * s, x + dx * s + 12 * s, base), fill=cor, outline=LINE, width=3)
    dk = tuple(int(v * 0.75) for v in cor[:3]) + (255,)
    if estado == "late":
        hx, hy = x - 30 * s, base - 200 * s
        d.ellipse((hx - 62 * s, hy - 62 * s, hx + 62 * s, hy + 62 * s), fill=cor, outline=LINE, width=5)
        d.ellipse((hx - 120 * s, hy - 18 * s, hx - 40 * s, hy + (34 if late else 22) * s), fill=cor, outline=LINE, width=4)
        d.ellipse((hx - 128 * s, hy - 16 * s, hx - 106 * s, hy + 4 * s), fill=LINE)
        if late:
            d.chord((hx - 116 * s, hy + 4 * s, hx - 50 * s, hy + 40 * s), 0, 180, fill=(120, 20, 30, 255), outline=LINE, width=3)
        d.ellipse((hx - 30 * s, hy - 26 * s, hx - 12 * s, hy - 8 * s), fill=LINE)
        d.polygon([(hx + 10 * s, hy - 50 * s), (hx + 50 * s, hy - 20 * s), (hx + 20 * s, hy + 30 * s)], fill=dk, outline=LINE)
    else:                                                     # calado: cabeça baixa, olhos arregalados pro alto, tremendo
        hx, hy = x - 10 * s, base - 200 * s
        d.ellipse((hx - 62 * s, hy - 62 * s, hx + 62 * s, hy + 62 * s), fill=cor, outline=LINE, width=5)
        d.ellipse((hx - 50 * s, hy - 100 * s, hx + 10 * s, hy - 40 * s), fill=cor, outline=LINE, width=4)
        d.ellipse((hx - 40 * s, hy - 108 * s, hx - 14 * s, hy - 86 * s), fill=LINE)
        d.ellipse((hx - 6 * s, hy - 30 * s, hx + 18 * s, hy - 6 * s), fill=(255, 255, 255, 255), outline=LINE, width=3)
        d.ellipse((hx - 2 * s, hy - 32 * s, hx + 10 * s, hy - 20 * s), fill=LINE)
        d.polygon([(hx + 30 * s, hy - 40 * s), (hx + 60 * s, hy + 10 * s), (hx + 26 * s, hy + 40 * s)], fill=dk, outline=LINE)


def d_cachorros(w, sh, a, t):
    """três vira-latas amarrados no mourão: latem até a deixa 'calam' e depois ficam quietos e tremendo (pos=(x,base), s)"""
    d = ImageDraw.Draw(w)
    estado = "cala" if (a.get("calam") is not None and t >= cue(sh, a["calam"])) else "late"
    x, base = a["pos"]
    s = a.get("s", 1.0)
    _cachorro(d, x, base, s, (196, 136, 70, 255), None, estado, t, 0)
    _cachorro(d, x + 190 * s, base + 14 * s, s * 0.92, (40, 36, 36, 255), (226, 222, 214, 255), estado, t + 0.13, 2)
    _cachorro(d, x + 380 * s, base + 4 * s, s * 0.85, (150, 120, 96, 255), (236, 230, 220, 255), estado, t + 0.31, 4)


def d_cana(w, sh, a, t):
    """o canavial do cenário (layer cana_dia | cana_noite), ondulando; vira = (deixa) a região em volta de x_c se mexe CONTRA o vento"""
    key = ("cana_", a["layer"])
    if key not in motor_cache:
        motor_cache[key] = Image.open(os.path.join(C.OUT, a["layer"] + ".png")).convert("RGBA")
    im = motor_cache[key]
    arr = np.asarray(im)
    hh, ww = arr.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    alto = np.clip((1180 - yy) / 520, 0, 1) ** 1.3
    vento = np.sin(t * 1.3 + xx * 0.004) * 9 + np.sin(t * 2.7 + xx * 0.012) * 4
    dx = vento * alto
    if a.get("contra") is not None and t >= cue(sh, a["contra"]):
        xc = a.get("xc", 1950)
        foco = np.exp(-((xx - xc) / 120) ** 2)
        dx = dx * (1 - foco) + (-vento * 3.2 - 14 * np.sin(t * 6)) * alto * foco
    sx = np.clip(xx - dx, 0, ww - 1).astype(np.int32)
    out = arr[np.arange(hh)[:, None], sx]
    w.alpha_composite(Image.fromarray(out, "RGBA"))


# ---------------------------------------------------------------- cama, lençol, celular, objetos
def d_cama(w, sh, a, t):
    """cama de ferro (cabeceira à esquerda, perto da janela) com colchão e travesseiro; vem ANTES do boneco deitado"""
    x0, y0, x1, y1 = C.QU_CAMA
    d = ImageDraw.Draw(w)
    d.ellipse((x0 - 40, y1 - 14, x1 + 80, y1 + 40), fill=(0, 0, 0, 80))
    ferro = (46, 42, 44, 255)
    d.rectangle((x0 - 30, y0 - 190, x0 - 4, y1), fill=ferro, outline=LINE)
    for k in range(6):
        d.line((x0 - 17, y0 - 190 + k * 44, x0 - 17, y0 - 150 + k * 44), fill=(80, 76, 78, 255), width=3)
    d.rectangle((x0 - 30, y0 - 190, x0 + 20, y0 - 170), fill=ferro, outline=LINE)
    d.rectangle((x0 - 30, y0 - 60, x0 - 4, y1 + 10), fill=ferro, outline=LINE)
    d.rounded_rectangle((x0, y0, x1, y0 + 80), 16, fill=(196, 186, 160, 255), outline=LINE, width=4)             # colchão
    d.rectangle((x0, y0 + 60, x1, y1), fill=(70, 62, 60, 255), outline=LINE)                                      # estrado
    d.rectangle((x1 - 10, y0 - 40, x1 + 14, y1 + 10), fill=ferro, outline=LINE)
    d.rounded_rectangle((x0 + 14, y0 - 56, x0 + 220, y0 + 20), 28, fill=(222, 214, 200, 255), outline=LINE, width=4)    # travesseiro


def d_lencol(w, sh, a, t):
    """lençol de chita (flores) até o queixo por cima do boneco deitado. puxa=deixa: a mão do Caio puxa o lençol (sobe 30 px)"""
    x0, y0, x1, y1 = C.QU_CAMA
    up = 0
    if a.get("puxa") is not None:
        up = ease((t - cue(sh, a["puxa"])) / 0.5) * (1 - ease((t - cue(sh, a["puxa"]) - 0.9) / 0.5)) * 36
    topx = x0 + a.get("ini", 300)
    key = ("lencol", x1 - topx)
    if key not in motor_cache:
        lw_, lh = x1 - topx + 40, 230
        im = Image.new("RGBA", (lw_, lh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 20, lw_ - 20, lh - 20), 40, fill=(176, 84, 92, 255), outline=LINE, width=4)
        rng = np.random.default_rng(9)
        for _ in range(110):
            x, y = rng.uniform(20, lw_ - 40), rng.uniform(30, lh - 36)
            c = [(236, 214, 150), (226, 150, 120), (120, 150, 110)][int(rng.integers(0, 3))]
            for ang in range(5):
                px, py = x + math.cos(ang * 1.26) * 7, y + math.sin(ang * 1.26) * 7
                d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=c + (255,))
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(120, 60, 50, 255))
        for k in range(5):                                    # dobras
            d.arc((20 + k * lw_ // 5, 30, 90 + k * lw_ // 5, lh - 30), 80, 280, fill=(120, 54, 64, 180), width=5)
        motor_cache[key] = im
    im = motor_cache[key]
    w.alpha_composite(im, (int(topx - 30), int(y0 - 150 - up)))
    if a.get("puxa") is not None:
        u = t - cue(sh, a["puxa"])
        if 0 <= u < 1.6:
            d = ImageDraw.Draw(w)
            hx, hy = topx + 30, y0 - 120 - up
            d.ellipse((hx - 30, hy - 22, hx + 30, hy + 22), fill=(214, 168, 132, 255), outline=LINE, width=4)
            for j in range(4):
                d.ellipse((hx - 34 + j * 14, hy - 40, hx - 20 + j * 14, hy - 14), fill=(214, 168, 132, 255), outline=LINE, width=3)


def d_celular(w, sh, a, t):
    """celular vibrando em close (pos, s): tela com 'FILHO' e '03:00'"""
    x, y = a["pos"]
    s = a.get("s", 1.0)
    dx = math.sin(t * 70) * 5 * (1 if int(t * 3) % 2 == 0 else 0.3)
    d = ImageDraw.Draw(w)
    pw, ph = 230 * s, 430 * s
    x0, y0 = x - pw / 2 + dx, y - ph / 2
    d.rounded_rectangle((x0 - 8, y0 - 8, x0 + pw + 8, y0 + ph + 8), 30, fill=(10, 10, 14, 255), outline=(90, 90, 100, 255), width=4)
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), 24, fill=(18, 30, 48, 255))
    _glow(w, x0 + pw / 2, y0 + ph / 2, 330 * s, (90, 150, 255), 0.45)
    d.ellipse((x0 + pw / 2 - 50 * s, y0 + 70 * s, x0 + pw / 2 + 50 * s, y0 + 170 * s), fill=(50, 104, 186, 255))
    d.ellipse((x0 + pw / 2 - 18 * s, y0 + 90 * s, x0 + pw / 2 + 18 * s, y0 + 126 * s), fill=(214, 168, 132, 255))
    d.text((x0 + pw / 2, y0 + 220 * s), "FILHO", font=font("ExtraBold", int(38 * s)), fill=(255, 255, 255, 255), anchor="mm")
    d.text((x0 + pw / 2, y0 + 270 * s), "03:00", font=font("Bold", int(30 * s)), fill=(180, 210, 255, 255), anchor="mm")
    d.ellipse((x0 + pw / 2 - 90 * s, y0 + ph - 90 * s, x0 + pw / 2 - 40 * s, y0 + ph - 40 * s), fill=(220, 50, 50, 255))
    d.ellipse((x0 + pw / 2 + 40 * s, y0 + ph - 90 * s, x0 + pw / 2 + 90 * s, y0 + ph - 40 * s), fill=(60, 200, 90, 255))


def d_terra(w, sh, a, t):
    """terra amassada no formato de um corpo enrolado, com os sulcos dos espinhos (pos, s) — embaixo da janela do quarto do meio"""
    x, y = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.ellipse((x - 210 * s, y - 58 * s, x + 210 * s, y + 58 * s), fill=(86, 62, 48, 255))
    d.ellipse((x - 190 * s, y - 44 * s, x + 190 * s, y + 46 * s), fill=(64, 46, 38, 255))
    d.arc((x - 160 * s, y - 36 * s, x + 90 * s, y + 38 * s), 160, 340, fill=(120, 90, 70, 255), width=int(10 * s))     # o corpo enrolado
    for k in range(9):                                                                                               # sulcos dos espinhos
        xx = x - 150 * s + k * 34 * s
        d.line((xx, y - 40 * s, xx + 10 * s, y - 6 * s), fill=(30, 20, 18, 255), width=int(5 * s))
    for k in range(3):                                                                                               # pegada de 3 dedos na borda
        d.ellipse((x + (150 + k * 20) * s, y + 20 * s, x + (162 + k * 20) * s, y + 44 * s), fill=(30, 20, 18, 255))


def d_riscos_madeira(w, sh, a, t):
    """os três riscos fundos na moldura da janela (por fora), com lascas e tufos de pelo cinza presos (cenas.PJ_JAN)"""
    x0, y0, x1, y1 = C.PJ_JAN
    d = ImageDraw.Draw(w)
    k = ease((t - cue(sh, a["de"])) / 0.5) if a.get("de") is not None else 1.0
    mx = x0 - 40
    for j in range(3):
        xr = mx + 4 + j * 11
        d.line((xr, y0 + 60, xr + 2, y0 + 60 + 300 * k), fill=(24, 14, 10, 255), width=7)
        d.line((xr + 3, y0 + 62, xr + 5, y0 + 62 + 296 * k), fill=(214, 176, 126, 255), width=2)
    rng = np.random.default_rng(3)
    for _ in range(7):
        lx, ly = mx + rng.uniform(-14, 44), y0 + 70 + rng.uniform(0, 280) * k
        d.polygon([(lx, ly), (lx + rng.uniform(10, 24), ly - 4), (lx + rng.uniform(4, 14), ly + rng.uniform(8, 18))], fill=(200, 160, 110, 255))
    for ty in (y0 + 150, y0 + 250, y0 + 330):
        if ty - y0 < 60 + 300 * k:
            for j in range(9):
                d.line((mx + 14, ty, mx + 14 + rng.uniform(-18, 18), ty + rng.uniform(10, 30)), fill=(150, 154, 156, 255), width=3)


def d_chapeu(w, sh, a, t):
    """chapéu de palha virado no chão (pos, s)"""
    x, y = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.ellipse((x - 120 * s, y - 28 * s, x + 120 * s, y + 28 * s), fill=(0, 0, 0, 70))
    d.ellipse((x - 110 * s, y - 40 * s, x + 110 * s, y + 20 * s), fill=(214, 182, 104, 255), outline=LINE, width=4)
    d.ellipse((x - 62 * s, y - 28 * s, x + 62 * s, y + 8 * s), fill=(150, 112, 60, 255), outline=LINE, width=3)
    d.ellipse((x - 54 * s, y - 24 * s, x + 54 * s, y + 4 * s), fill=(120, 84, 44, 255))


def d_espingarda_chao(w, sh, a, t):
    """espingarda caída no chão de terra (pos = coronha, s)"""
    x, y = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.line((x, y, x + 300 * s, y - 20 * s), fill=LINE, width=int(18 * s))
    d.line((x + 90 * s, y - 6 * s, x + 300 * s, y - 20 * s), fill=(60, 60, 66, 255), width=int(10 * s))
    d.line((x, y, x + 100 * s, y - 6 * s), fill=(120, 78, 44, 255), width=int(14 * s))
    d.polygon([(x - 50 * s, y - 22 * s), (x + 10 * s, y - 14 * s), (x + 10 * s, y + 14 * s), (x - 46 * s, y + 24 * s)], fill=(120, 78, 44, 255), outline=LINE)
    d.line((x + 240 * s, y - 16 * s, x + 296 * s, y - 20 * s), fill=(150, 150, 160, 255), width=3)


def d_parafuso(w, sh, a, t):
    """parafuso da dobradiça que voa e quica no assoalho (pos = onde cai, de = deixa)"""
    x, y = a["pos"]
    u = t - cue(sh, a["de"])
    if u < 0:
        return
    if u < 0.5:
        px, py = x - 200 * (1 - u / 0.5), y - 500 * (1 - u / 0.5) ** 2 + 0 * u
    else:
        v = (u - 0.5)
        px, py = x + v * 80, y - abs(math.sin(v * 9)) * 90 * math.exp(-v * 2.5)
    d = ImageDraw.Draw(w)
    d.ellipse((px - 16, y + 6, px + 16, y + 16), fill=(0, 0, 0, 80))
    d.rectangle((px - 4, py - 14, px + 4, py + 12), fill=(170, 170, 178, 255), outline=LINE)
    d.ellipse((px - 12, py - 20, px + 12, py - 8), fill=(190, 190, 198, 255), outline=LINE, width=2)


def d_cadeira(w, sh, a, t):
    """cadeira de madeira (pos = chão sob o assento, s): o Caio adulto sobe nela pra alcançar o guarda-roupa"""
    x, y = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.ellipse((x - 130 * s, y - 12, x + 130 * s, y + 18), fill=(0, 0, 0, 90))
    for dx in (-100, 100):
        d.rectangle((x + dx * s - 10 * s, y - 170 * s, x + dx * s + 10 * s, y), fill=(98, 70, 48, 255), outline=LINE)
    d.rectangle((x - 120 * s, y - 190 * s, x + 120 * s, y - 160 * s), fill=(126, 90, 60, 255), outline=LINE, width=3)
    d.rectangle((x - 118 * s, y - 360 * s, x - 98 * s, y - 190 * s), fill=(98, 70, 48, 255), outline=LINE)
    d.rectangle((x - 118 * s, y - 360 * s, x + 118 * s, y - 330 * s), fill=(110, 80, 54, 255), outline=LINE, width=3)


def d_pano(w, sh, a, t):
    """o pano que embrulhava a espingarda, caindo no chão (de = deixa)"""
    x, y = a["pos"]
    u = (t - cue(sh, a["de"]))
    if u < 0:
        return
    q = min(u / 0.8, 1.0)
    yy = y - (1 - q * q) * 420
    d = ImageDraw.Draw(w)
    d.polygon([(x - 90, yy), (x + 70, yy - 14), (x + 120, yy + 34), (x - 20, yy + 56), (x - 110, yy + 30)], fill=(150, 142, 126, 255), outline=LINE)
    d.line((x - 60, yy + 10, x + 60, yy + 24), fill=(110, 100, 88, 255), width=3)


def d_clarao(w, sh, a, t):
    """clarão do tiro/luar: flash branco no quadro (flash= no visual cobre); aqui só a luz dourada da manhã entrando pela porta (raios + poeira)"""
    x0, y0, x1, y1 = a["box"]
    d = ImageDraw.Draw(w)
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for j in range(5):
        ox = (j - 2) * 70
        ld.polygon([(x0 + 40 + j * 60, y0), (x0 + 100 + j * 60, y0), (x1 + ox + 120, y1), (x1 + ox - 120, y1)], fill=(255, 226, 150, 44))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
    rng = np.random.default_rng(1)
    for k in range(60):
        px = x0 + ((k * 97 + t * 14 * (1 + k % 3)) % (x1 - x0 + 200))
        py = y0 + ((k * 53 + t * 9 * (1 + k % 2)) % (y1 - y0))
        d.ellipse((px - 2.5, py - 2.5, px + 2.5, py + 2.5), fill=(255, 240, 210, 150))


def d_cicatrizes(w, sh, a, t):
    """a gola da camisa aberta e as duas cicatrizes redondas, brancas, enrugadas, no pescoço do Vô (pos = pescoço, s)"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.polygon([(x - 60 * s, y - 30 * s), (x + 60 * s, y - 30 * s), (x + 30 * s, y + 80 * s), (x - 30 * s, y + 80 * s)], fill=(226, 172, 138, 255), outline=LINE)
    d.polygon([(x - 60 * s, y - 30 * s), (x - 90 * s, y + 20 * s), (x - 40 * s, y + 60 * s)], fill=(150, 52, 44, 255), outline=LINE)
    d.polygon([(x + 60 * s, y - 30 * s), (x + 90 * s, y + 20 * s), (x + 40 * s, y + 60 * s)], fill=(150, 52, 44, 255), outline=LINE)
    for dx, dy in ((-16, 0), (22, 8)):
        cx, cy = x + dx * s, y + dy * s
        d.ellipse((cx - 14 * s, cy - 14 * s, cx + 14 * s, cy + 14 * s), fill=(244, 232, 226, 255), outline=(150, 100, 90, 255), width=2)
        d.ellipse((cx - 6 * s, cy - 6 * s, cx + 6 * s, cy + 6 * s), fill=(120, 60, 60, 255))
        for k in range(6):
            ang = k * 1.05
            d.line((cx + math.cos(ang) * 8 * s, cy + math.sin(ang) * 8 * s, cx + math.cos(ang) * 17 * s, cy + math.sin(ang) * 17 * s), fill=(190, 150, 140, 255), width=2)


def d_embaco_vidro_chao(w, sh, a, t):
    """(reserva) nada"""
    return


DESENHOS.update(criatura=d_criatura, olhos=d_olhos, cabeca=d_cabeca, maos=d_maos, pe3=d_pe3, pegada=d_pegada, trilha=d_trilha, baba=d_baba,
                vidro=d_vidro, lamp=d_lamp, porta=d_porta, pendulo=d_pendulo, fogao=d_fogao, galinha=d_galinha, cabra=d_cabra,
                cachorros=d_cachorros, cana=d_cana, cama=d_cama, lencol=d_lencol, celular=d_celular, terra=d_terra,
                riscos_madeira=d_riscos_madeira, chapeu=d_chapeu, espingarda_chao=d_espingarda_chao, parafuso=d_parafuso, cadeira=d_cadeira,
                pano=d_pano, clarao=d_clarao, cicatrizes=d_cicatrizes)
