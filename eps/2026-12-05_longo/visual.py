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
from cast import CAIO, CAIO_ADULTO, CAIO_CHAPEU, FILHO, VO, VO_DIA, VO_PIJAMA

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
    if a.get("anda"):                                   # anda=(deixa0, deixa1, (x1, y1), H1): vem andando
        t0_, t1_ = cue(sh, a["anda"][0]), cue(sh, a["anda"][1])
        u_ = ease((t - t0_) / max(t1_ - t0_, 0.1))
        cx, base = cx + (a["anda"][2][0] - cx) * u_, base + (a["anda"][2][1] - base) * u_
        H = int((H + (a["anda"][3] - H) * u_) / 20) * 20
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
    if a.get("corpo", True):
        lay.paste(im, (x0, y0))
    if a.get("clip"):
        cl = Image.new("L", w.size, 0)
        ImageDraw.Draw(cl).rectangle(a["clip"], fill=255)
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(cl))))
    if a.get("alfa", 1.0) < 1:
        lay = _alpha(lay, a["alfa"])
    w.alpha_composite(lay)
    if a.get("olhos", True) and olho_k > 0 and (a.get("flip") is None or True):
        gx, gy = x0 + ex, y0 + ey
        if not a.get("clip") or (a["clip"][0] < gx < a["clip"][2] and a["clip"][1] < gy < a["clip"][3]):
            _glow(w, gx, gy, H * 0.2, (255, 30, 20), 0.35 + 0.6 * olho_k)
            if a.get("olho2"):                          # o segundo olho (vulto de frente): dois pontinhos
                _glow(w, gx + (a["olho2"] if not a.get("flip") else -a["olho2"]) * H, gy - 0.02 * H, H * 0.14, (255, 30, 20), 0.35 + 0.6 * olho_k)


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
    if a.get("vai") is not None:                      # vai=(deixa, dx, dy): a cabeça se inclina pra um lado, descendo
        u = ease((t - cue(sh, a["vai"][0])) / 2.5)
        x, dy = x + a["vai"][1] * u, dy + (a["vai"][2] if len(a["vai"]) > 2 else 0) * u
        if a["vai"][1]:
            im = im.rotate(-14 * u * (1 if a["vai"][1] > 0 else -1), expand=True, resample=Image.BICUBIC)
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
        d.polygon([(hx - 36 * s, y - 10 * s), (hx + 36 * s, y - 10 * s), (hx + 32 * s, y + 10 * s), (hx - 32 * s, y + 10 * s)], fill=PELE, outline=LINE)       # dorso baixo
        for j in range(4):
            fx = hx + (j - 1.5) * 25 * s
            L = (200 + 25 * (j % 2)) * s * (0.4 + 0.6 * k)
            pts = [(fx, y + 6 * s), (fx + sg * 3 * s, y + L * 0.4), (fx + sg * 10 * s, y + L * 0.75), (fx + sg * 5 * s, y + L)]
            d.line(pts, fill=LINE, width=int(12 * s), joint="curve")
            d.line(pts, fill=PELE, width=int(7 * s), joint="curve")
            for q in (1, 2):
                px, py = pts[q]
                d.ellipse((px - 5 * s, py - 5 * s, px + 5 * s, py + 5 * s), fill=PELE_ESC)
            d.polygon([(pts[3][0] - 5 * s, pts[3][1] - 6 * s), (pts[3][0] + 5 * s, pts[3][1] - 6 * s), (pts[3][0] + 1 * s, pts[3][1] + 26 * s * k)], fill=UNHA)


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
        dl.ellipse((cx - 74, cy - 90, cx + 74, cy + 90), outline=(236, 244, 255, int(210 * u)), width=7)       # borda de condensação
        dl.arc((cx - 60, cy - 76, cx + 60, cy + 76), 200, 320, fill=(120, 140, 190, int(170 * u)), width=5)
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
        if len(a["abre"]) > 2:
            u -= ease((t - cue(sh, a["abre"][2])) / max(cue(sh, a["abre"][3]) - cue(sh, a["abre"][2]), 0.1))
        if u > 0:
            nw = max(8, int(im.width * (1 - 0.75 * u)))
            im = im.resize((nw, im.height), Image.BILINEAR)
            # a abertura deixa passar o luar azul do quarto
            hole = Image.new("RGBA", (im.width, im.height), (0, 0, 0, 0))
            _ = hole
            vao = Image.new("RGBA", (_spr(a["sprite"])[0].width, im.height), a.get("vao", (26, 36, 90)) + (int(255 * u),))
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
    if not _quando(sh, a, t):
        return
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
    if not _quando(sh, a, t):
        return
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
    if not _quando(sh, a, t):
        return
    """lençol de chita (flores) até o queixo por cima do boneco deitado. puxa=deixa: a mão do Caio puxa o lençol (sobe 30 px)"""
    x0, y0, x1, y1 = a.get("cama", C.QU_CAMA)
    up = 0
    if a.get("puxa") is not None:
        up = ease((t - cue(sh, a["puxa"])) / 0.5) * (1 - ease((t - cue(sh, a["puxa"]) - 0.9) / 0.5)) * 36
    topx = x0 + a.get("ini", 300)
    key = ("lencol", x1 - topx, a.get("cor", 0))
    if key not in motor_cache:
        lw_, lh = x1 - topx + 40, 230
        im = Image.new("RGBA", (lw_, lh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 20, lw_ - 20, lh - 20), 40, fill=((176, 84, 92, 255) if not a.get("cor") else (70, 80, 120, 255)), outline=LINE, width=4)
        rng = np.random.default_rng(9)
        for _ in range(0 if a.get("cor") else 110):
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
    k = 1.9
    d.ellipse((px - 16 * k, y + 6, px + 16 * k, y + 16 * k * 0.6), fill=(0, 0, 0, 80))
    d.rectangle((px - 4 * k, py - 14 * k, px + 4 * k, py + 12 * k), fill=(170, 170, 178, 255), outline=LINE)
    d.ellipse((px - 12 * k, py - 20 * k, px + 12 * k, py - 8 * k), fill=(190, 190, 198, 255), outline=LINE, width=2)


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


def d_rotulo(w, sh, a, t):
    """etiqueta amarela apontando um ponto do cenário (pos), entre 'de' e 'some': 'ALTURA DA CAMA'"""
    if not _quando(sh, a, t):
        return
    k = ease((t - cue(sh, a["de"])) / 0.25) if a.get("de") is not None else 1.0
    x, y = a["pos"]
    d = ImageDraw.Draw(w)
    d.line((x, y, x, y - 90 * k), fill=(255, 204, 32, 255), width=5)
    d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 204, 32, 255))
    tx = font("ExtraBold", 52)
    wd = d.textlength(a["txt"], font=tx)
    d.rounded_rectangle((x - wd / 2 - 18, y - 90 * k - 78, x + wd / 2 + 18, y - 90 * k - 6), 14, fill=(10, 8, 8, 215), outline=(255, 204, 32, 255), width=3)
    d.text((x, y - 90 * k - 42), a["txt"], font=tx, fill=(255, 204, 32, 255), anchor="mm")


DESENHOS["rotulo"] = d_rotulo


def d_cicatrizes(w, sh, a, t):
    """a gola da camisa aberta e as duas cicatrizes redondas, brancas, enrugadas, no pescoço do Vô (pos = pescoço, s)"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    s = a.get("s", 1.0)
    d = ImageDraw.Draw(w)
    d.polygon([(x - 46 * s, y - 20 * s), (x + 46 * s, y - 20 * s), (x + 16 * s, y + 70 * s), (x - 16 * s, y + 70 * s)], fill=(226, 172, 138, 255), outline=LINE)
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


# ---------------------------------------------------------------- troca de cenário dentro da cena, sacudidas, escuro
def d_cenario(w, sh, a, t):
    """troca o cenário DENTRO da cena (o motor só tem um 'bg' por cena): cola por cima o PNG de outro cenário (bg/<nome>.png, o mesmo
    alinhamento do plano dos bonecos) entre 'de' e 'some'. Fica no d25=1.0, antes dos bonecos. Mantenha cx entre 1152/z e 2304-1152/z."""
    if not _quando(sh, a, t):
        return
    key = ("cen_", a["nome"])
    if key not in motor_cache:
        motor_cache[key] = Image.open(os.path.join(C.OUT, a["nome"] + ".png")).convert("RGBA").crop((0, 0, C.WW, C.H))
    im = motor_cache[key]
    k = 1.0
    if a.get("de") is not None:
        k = ease((t - cue(sh, a["de"])) / 0.12)                # corte quase seco
    w.alpha_composite(_alpha(im, k) if k < 1 else im)


def d_camada(w, sh, a, t):
    """camada do plano (layer) com sacudida: sacode=(deixa) ela afunda e range (balança uns px)"""
    key = ("lay_", a["layer"])
    if key not in motor_cache:
        motor_cache[key] = Image.open(os.path.join(C.OUT, a["layer"] + ".png")).convert("RGBA")
    im = motor_cache[key]
    dy = dx = 0
    if a.get("sacode") is not None and t >= cue(sh, a["sacode"]):
        u = t - cue(sh, a["sacode"])
        dy = math.sin(u * 7) * 9 * math.exp(-u * 0.6) + 8 * ease(u / 0.6)
        dx = math.sin(u * 11) * 3
    w.alpha_composite(im, (int(dx), int(dy))) if dx >= 0 and dy >= 0 else w.paste(im, (int(dx), int(dy)), im)


def d_penumbra(w, sh, a, t):
    """escuro da casa sem lampião, só o luar (cobre o plano inteiro). forca 0..255; buracos=[(x,y,r)] manchas de luar"""
    if not _quando(sh, a, t):
        return
    key = ("pen_", a.get("forca", 150), tuple(map(tuple, a.get("buracos", []))))
    if key not in motor_cache:
        arr = np.zeros((C.H, C.WW, 4), np.float32)
        arr[..., 0], arr[..., 1], arr[..., 2] = 4, 6, 20
        arr[..., 3] = a.get("forca", 150)
        yy, xx = np.mgrid[0:C.H, 0:C.WW].astype(np.float32)
        for bx, by, br in a.get("buracos", []):
            arr[..., 3] *= 1 - 0.6 * np.exp(-(((xx - bx) / br) ** 2 + ((yy - by) / (br * 1.4)) ** 2))
        motor_cache[key] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    k = 1.0
    if a.get("de") is not None:
        k = ease((t - cue(sh, a["de"])) / a.get("fade", 0.6))
    w.alpha_composite(_alpha(motor_cache[key], k) if k < 1 else motor_cache[key])


def d_preto(w, sh, a, t):
    """quadro preto total a partir de 'de' (corte seco: o tiro)"""
    if t >= cue(sh, a["de"]):
        w.alpha_composite(Image.new("RGBA", w.size, (0, 0, 0, 255)))


def d_faiscas(w, sh, a, t):
    """faíscas saindo da chaminé (pos), subindo e apagando (de..some)"""
    if not _quando(sh, a, t):
        return
    x, y = a["pos"]
    d = ImageDraw.Draw(w)
    rng = np.random.default_rng(3)
    for k in range(34):
        ph = (t * (0.9 + 0.5 * rng.random()) + rng.random()) % 1.0
        px = x + rng.normal(0, 26) + math.sin(t * 3 + k) * 22 * ph
        py = y - ph * rng.uniform(180, 420)
        r = 3 + 3 * (1 - ph)
        d.ellipse((px - r, py - r, px + r, py + r), fill=(255, int(150 + 90 * (1 - ph)), 60, int(255 * (1 - ph))))
    _glow(w, x, y, 120, (255, 140, 50), 0.6)


def d_janela_aberta(w, sh, a, t):
    """janela do quarto dos fundos escancarada (cenas.QU_JAN): o vão azul de luar, a cortina voando, o trinco torto"""
    x0, y0, x1, y1 = C.QU_JAN
    d = ImageDraw.Draw(w)
    d.rectangle((x0, y0, x1, y1), fill=(16, 22, 58, 255))
    _glow(w, (x0 + x1) / 2, (y0 + y1) / 2, 340, (110, 140, 255), 0.5)
    for lado in (-1, 1):
        xb = x0 - 30 if lado < 0 else x1 + 30
        sw = math.sin(t * 2.3 + lado) * 40 + 60
        d.polygon([(xb, y0 - 40), (xb - lado * (150 - sw), y0 - 40), (xb - lado * (70 + sw * 1.4), y1 + 50 + math.sin(t * 3 + lado) * 18), (xb + lado * 6, y1 + 30)],
                  fill=(176, 100, 88, 255), outline=LINE)
    d.line((x0 + 20, y0 + 10, x0 + 70, y1 - 20), fill=(126, 92, 62, 255), width=14)        # a folha torta
    d.rectangle((x1 - 80, (y0 + y1) / 2 - 8, x1 - 20, (y0 + y1) / 2 + 22), fill=(70, 66, 66, 255), outline=LINE)


def d_pes(w, sh, a, t):
    """os pés de três dedos passando perto da câmera (por baixo do sofá), de x0 a x1 entre duas deixas (y, s)"""
    t0, t1 = cue(sh, a["de"]), cue(sh, a["ate"])
    if not (t0 <= t < t1):
        return
    u = (t - t0) / (t1 - t0)
    x = a["x0"] + (a["x1"] - a["x0"]) * u
    ph = math.sin(u * 14)
    for dx, lift in ((0, max(0, ph) * 24), (150, max(0, -ph) * 24)):
        d_pe3(w, sh, dict(pos=(x + dx, a["y"] - lift), s=a.get("s", 1.0)), t)


def d_porta_abre(w, sh, a, t):
    """a porta do quarto (cenas, parede x 1440-1700) aberta: o vão escuro e a luz da lanterna do Vô derramando no assoalho"""
    if not _quando(sh, a, t):
        return
    k = ease((t - cue(sh, a["de"])) / 0.25) if a.get("de") is not None else 1.0
    d = ImageDraw.Draw(w)
    d.rectangle((1440, 262, 1700, 900), fill=(18, 14, 14, int(255 * k)), outline=LINE)
    d.polygon([(1440, 262), (1370, 280), (1370, 900), (1440, 900)], fill=(84, 58, 40, int(255 * k)), outline=LINE)      # a folha aberta
    lay = Image.new("RGBA", w.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon([(1500, 900), (1700, 900), (1850, 1296), (1250, 1296)], fill=(255, 226, 150, int(70 * k)))
    w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(16)))


DESENHOS.update(porta_abre=d_porta_abre)
DESENHOS.update(cenario=d_cenario, camada=d_camada, penumbra=d_penumbra, preto=d_preto, faiscas=d_faiscas, janela_aberta=d_janela_aberta, pes=d_pes)


# ================================================================== o roteiro, cena a cena
CH = C.CHAO
CAIO_H, VO_H, AD_H = 520, 640, 640
QJ = C.QU_JAN


def A(spec, x, keys, h=VO_H, y=CH, **kw):
    """ator com os pés em (x, y) px do plano dos bonecos"""
    return ACT(spec, _fx(x), _fy(y), h, keys, **kw)


def COVER(nome, de, **kw):
    """troca o cenário (cola o PNG) na deixa"""
    return dict(desenho="cenario", nome=nome, de=de, **kw)


def CRIA(pos, H=300, **kw):
    return dict(desenho="criatura", pos=pos, H=H, **kw)


def CAIO_DEITADO(**kw):
    base = dict(x=_fx(1500), y=_fy(722), h=CAIO_H, keys=[(0, "stand")], deitada=90, mood="terrified", spec=CAIO, noblink=True)
    base.update(kw)
    return base


def QUARTO_BASE(lencol_ini=340, lencol_puxa=None, **kw):
    """a cama de ferro, o Caio deitado e o lençol de chita por cima (do fundo pra frente)"""
    return [dict(desenho="cama"), CAIO_DEITADO(**kw), dict(desenho="lencol", ini=lencol_ini, puxa=lencol_puxa)]


def SILHUETA_JANELA(de=None, some=None, H=235, pos=(770, 696), riscos=(), **kw):
    """silhueta preta de corpo inteiro agachada no parapeito, ATRÁS do vidro embaçado; só os olhos ficam nítidos (por cima do vidro)"""
    base = dict(pos=pos, H=H, flip=True, escuro=1.0, clip=QJ, d25=1.6, olho2=0.09)
    if de is not None:
        base["de"] = de
    if some is not None:
        base["some"] = some
    corpo = CRIA(**{**base, "olhos": False})
    olhos = CRIA(**{**base, "corpo": False})
    return corpo, olhos


VISUAL = {}

# ------------------------------------------------------------------ GANCHO (0-7 s): silhueta no vidro, os três riscos
c1, o1 = SILHUETA_JANELA()
VISUAL[0] = dict(
    bg="quarto", tensao=0.5, clock_card=0.2, clock_text="1997", clock_s=0.42, clock_x=0.12, clock_y=272,
    cam25=[(0, 1300, 620, 1.12, 0.0), ("end", 1120, 560, 1.5, 0.1)], foco=0,
    actors=[c1, dict(desenho="vidro", box=QJ, riscos=["w:arranhou"], d25=1.6), o1] + QUARTO_BASE(look=-0.8))

# ------------------------------------------------------------------ CENA 1: quarto dos fundos, primeira noite
a1, ao1 = SILHUETA_JANELA(some="w:galinhas")
b1, bo1 = SILHUETA_JANELA(de="w:voltou", some="w:entrou", H=275, pos=(790, 698))
LANT = dict(desenho="lamp", pos=(1640, 800), dir=-1, alcance=760, aberto=130, k=0.32)
VISUAL[1] = dict(
    bg="quarto", tensao=0.6,
    cam25=[(0, 1150, 640, 1.15, 0.0), ("w:puxei-0.01", 1150, 640, 1.15, 0.0), ("w:puxei", 1380, 800, 2.0, 0.1),
           ("w:pontinhos-0.01", 1380, 800, 2.0, 0.1), ("w:pontinhos", 860, 470, 2.3, 0.1), ("w:cama-0.01", 860, 470, 2.3, 0.1),
           ("w:cama", 1200, 660, 1.3, 0.0), ("w:galinhas-0.01", 1200, 660, 1.3, 0.0), ("w:galinhas", 1650, 700, 1.4, 0.1),
           ("w:fica-0.01", 1650, 700, 1.4, 0.1), ("w:fica", 1700, 780, 1.9, 0.12), ("w:pegou-0.01", 1700, 780, 1.9, 0.12),
           ("w:pegou", 1560, 700, 1.4, 0.08), ("w:sozinho-0.01", 1560, 700, 1.4, 0.08), ("w:sozinho", 1250, 650, 1.25, 0.0),
           ("w:voltou-0.01", 1250, 650, 1.25, 0.0), ("w:voltou", 880, 500, 1.9, 0.12), ("w:comigo-0.01", 880, 500, 1.9, 0.12),
           ("w:comigo", 1340, 720, 2.2, 0.1), ("w:trinco-0.01", 1340, 720, 2.2, 0.1), ("w:trinco", 850, 470, 2.6, 0.12),
           ("w:gritei-0.01", 850, 470, 2.6, 0.12), ("w:gritei", 1340, 720, 2.0, 0.1), ("w:entrou-0.01", 1340, 720, 2.0, 0.1),
           ("w:entrou", 1500, 680, 1.25, 0.0), ("w:vazio-0.01", 1500, 680, 1.25, 0.0), ("w:vazio", 870, 480, 2.1, 0.12),
           ("w:marca", 870, 500, 2.3, 0.15), ("end", 870, 500, 2.6, 0.2)],
    foco=0, fx=dict(shake=("w:trinco", "w:gritei")),
    actors=[a1, dict(desenho="vidro", box=QJ, riscos=["w:arranhão", "w:voltou", "w:forte"], trinco=("w:trinco", "w:gritei"), testa="w:marca",
                     luz_longe=("w:sozinho", "w:comigo"), d25=1.6), ao1, b1, bo1,
            # a porta do quarto (parede, d=1.6) abre e o facho da lanterna do Vô entra
            dict(desenho="porta_abre", de="w:porta", some="w:pegou", d25=1.6),
            dict(desenho="porta_abre", de="w:entrou", d25=1.6)] + QUARTO_BASE(
                look=-0.8, moods=[("w:gritei", "scared"), ("w:entrou", "terrified")], lencol_puxa="w:puxei") + [
            dict(desenho="lamp", pos=(1640, 800), dir=-1, alcance=760, aberto=130, k=0.32, de="w:avô", some="w:pegou"),
            dict(desenho="lamp", pos=(1640, 800), dir=-1, alcance=760, aberto=130, k=0.32, de="w:entrou"),
            A(VO_PIJAMA, 1720, [(0, "point_l")], h=VO_H, y=1210, flip=True, prop="lanterna", de="w:avô", some="w:pegou", look=-0.5, mood="worried",
              talk_voice="V"),
            A(VO_PIJAMA, 1720, [(0, "point_r")], h=VO_H, y=1210, prop="espingarda", de="w:pegou", some="w:correu",
              mov=[("w:pegou", _fx(1720), _fy(1210), VO_H), ("w:correu", _fx(1580), _fy(1000), 440)],
              passos=("w:pegou+0.6", "w:correu")),
            A(VO_PIJAMA, 1720, [(0, "point_l")], h=VO_H, y=1210, flip=True, prop="lanterna", de="w:entrou", look=-0.5, mood="scared")])


def GALINHAS(n=9):
    pts = [(620, 1130), (830, 1195), (960, 1085), (1170, 1215), (1330, 1115), (1500, 1190), (720, 1040), (1250, 1030), (1010, 1010)][:n]
    return [dict(desenho="galinha", pos=p, s=0.34 + 0.4 * (p[1] - 950) / 300, furinhos=True) for p in pts]


CANA_D = dict(desenho="cana", layer="cana_dia")
CANA_N = dict(desenho="cana", layer="cana_noite")

# ------------------------------------------------------------------ CENA 2: terreiro de manhã, nove galinhas, a cana que se mexe
VISUAL[2] = dict(
    bg="terreiro_dia", tensao=0.55, foco=[(0, 0.0), ("w:enxada", 0.6)],
    cam25=[(0, 1100, 700, 1.0, 0.0), ("w:furinhos-0.01", 1100, 700, 1.05, 0.0), ("w:furinhos", 1000, 1000, 2.6, 0.1),
           ("w:foi-0.01", 1000, 1000, 2.6, 0.1), ("w:foi", 1150, 800, 1.35, 0.05), ("w:enxada", 1350, 820, 1.3, 0.05),
           ("w:fui", 1700, 960, 1.45, 0.08), ("w:abaixei", 1950, 860, 1.7, 0.12), ("w:respiração", 1990, 860, 2.0, 0.15),
           ("w:cana", 2000, 860, 2.1, 0.18), ("w:sai-0.01", 2000, 860, 2.1, 0.18), ("w:sai", 1250, 800, 1.2, 0.04), ("end", 1250, 800, 1.3, 0.06)],
    fx=dict(shake=("w:agora-0.2", "w:agora+0.5")),
    actors=[CANA_D] + GALINHAS() + [
        dict(desenho="criatura", de="w:mexeu", pos=(2140, 1170), H=330, escuro=1.0, alfa=0.28, olhos=False),
        A(VO_DIA, 1000, [(0, "agacha")], h=VO_H, y=1215, flip=False, mood="worried", look=0.3, talk_voice="V", eyes_slow=True),
        A(CAIO, 1290, [(0, "stand"), ("w:abaixei", "agacha")], h=CAIO_H, y=1195, talk_voice="C", look=-0.3, vivo=True,
          walk=("w:fui", "w:encostada", _fx(1290), _fx(1980)))])


def d_armario(w, sh, a, t):
    """o guarda-roupa do Vô (cenas.QV_ARMARIO) com a porta da esquerda abrindo: a porta range e gira, dentro as camisas penduradas"""
    x0, y0, x1, y1 = C.QV_ARMARIO
    u = ease((t - cue(sh, a["de"])) / 0.9) if a.get("de") is not None else 1.0
    if u <= 0:
        return
    d = ImageDraw.Draw(w)
    mx = (x0 + x1) // 2
    d.rectangle((x0 + 22, y0 + 26, mx - 6, y1 - 60), fill=(22, 14, 12, 255))
    for k in range(5):
        d.polygon([(x0 + 40 + k * 22, y0 + 60), (x0 + 60 + k * 22, y0 + 60), (x0 + 66 + k * 22, y0 + 400), (x0 + 36 + k * 22, y0 + 400)],
                  fill=((150, 52, 44, 255), (70, 90, 120, 255), (200, 190, 160, 255))[k % 3], outline=LINE)
    wdt = (mx - x0 - 28) * (1 - 0.8 * u)
    d.polygon([(x0 + 22, y0 + 26), (x0 + 22 - wdt * 0.5, y0 + 10), (x0 + 22 - wdt * 0.5, y1 - 50), (x0 + 22, y1 - 60)], fill=(66, 44, 32, 255), outline=LINE)
    d.line((x0 + 22 - wdt * 0.5 + 6, 600, x0 + 22 - wdt * 0.5 + 6, 660), fill=(190, 170, 110, 255), width=6)


DESENHOS.update(armario=d_armario)

# ------------------------------------------------------------------ CENA 3: a janela por fora, "hoje você dorme no quarto do meio"
VISUAL[3] = dict(
    bg="terreiro_dia", tensao=0.6, foco=0,
    cam25=[(0, 1160, 760, 1.0, 0.0), ("w:depois-0.01", 1250, 800, 1.25, 0.05), ("w:depois", 1250, 760, 1.2, 0.0), ("w:riscos-0.01", 1250, 760, 1.2, 0.0),
           ("w:riscos", 1000, 520, 1.7, 0.1), ("w:altura", 1000, 540, 1.8, 0.1), ("w:hoje-0.01", 1000, 540, 1.8, 0.1), ("w:hoje", 1300, 880, 1.8, 0.1),
           ("w:noite-0.01", 1300, 880, 1.8, 0.1), ("w:noite", 1450, 760, 1.6, 0.0), ("end", 1580, 740, 1.7, 0.1)],
    actors=[CANA_D] + [
        dict(desenho="terra", pos=(1450, 1180), s=1.2),
        A(VO_DIA, 1250, [(0, "empurra")], h=VO_H, y=1215, look=0.4, mood="worried"),
        A(CAIO, 1620, [(0, "stand")], h=CAIO_H, y=1195, look=-0.4, mood="worried", vivo=True),
        COVER("parede_janela", "w:depois"),
        dict(desenho="riscos_madeira", de="w:riscos"),
        dict(desenho="rotulo", txt="ALTURA DA CAMA", pos=(860, 520), de="w:altura", some="w:hoje"),
        A(VO_DIA, 1300, [(0, "stand")], h=VO_H, y=1215, de="w:depois", look=-0.5, mood="worried", talk_voice="V", vivo=True),
        A(CAIO, 1750, [(0, "stand")], h=CAIO_H, y=1195, de="w:depois", look=-0.5, mood="worried", vivo=True),
        COVER("terreiro_noite", "w:noite")])

# ------------------------------------------------------------------ CENA 4: sala -> cozinha -> terreiro, segunda noite (1:40)
VISUAL[4] = dict(
    bg="sala_noite", tensao=0.55, foco=0, clock_card=0.3, clock_text="01:40", clock_s=0.5, clock_x=0.86, clock_y=190,
    cam25=[(0, 1000, 700, 1.15, 0.0), ("w:peguei-0.01", 1000, 700, 1.15, 0.0), ("w:peguei", 800, 820, 1.6, 0.1), ("w:destranquei-0.01", 800, 820, 1.6, 0.1),
           ("w:destranquei", 700, 760, 1.6, 0.1), ("w:lua-0.01", 700, 760, 1.6, 0.1), ("w:lua", 900, 860, 1.3, 0.1), ("w:pararam-0.8", 1400, 860, 1.3, 0.1),
           ("end", 1450, 860, 1.5, 0.12)],
    beam=[(0, 0.5, 0.8, 6000), ("w:lua-0.05", 0.5, 0.8, 6000), ("w:lua", 0.39, 0.88, 330), ("w:décimo", 0.5, 0.88, 330), ("w:vigésimo", 0.62, 0.88, 330),
          ("w:pararam", 0.7, 0.88, 330)],
    tag=("10", (0.5, 0.62), "w:décimo"), tags=[("20", 3, "w:vigésimo")],
    actors=[
        A(VO, 700, [(0, "sit")], h=VO_H, y=C.CHAO - 8, corte_y=1052, prop="espingarda", eyes_at=0.01, noblink=True, mood="calm", vivo=True),
        dict(desenho="camada", layer="sala_noite_poltrona"),
        A(CAIO, 1000, [(0, "stand"), ("w:peguei", "reach")], h=CAIO_H, y=1195, prop="lanterna", prop_from="w:peguei", look=0.6, mood="worried", some="w:destranquei", vivo=True),
        COVER("cozinha_fundo", "w:destranquei", some="w:lua"),
        dict(desenho="porta", sprite="cozinha_porta", abre=("w:saí", "w:saí+0.9"), de="w:destranquei", some="w:lua"),
        A(CAIO, 430, [(0, "reach")], h=CAIO_H, y=1195, de="w:destranquei", some="w:lua", prop="lanterna", look=-0.6, mood="worried"),
        COVER("terreiro_noite", "w:lua"),
        A(CAIO, 650, [(0, "stand")], h=CAIO_H, y=1180, de="w:lua", prop="lanterna", costas=True,
          walk=("w:palmo", "w:pararam", _fx(650), _fx(1500)), mood="worried")])

# ------------------------------------------------------------------ CENA 5: o curral — a criatura com luz pela primeira vez
CABRA5 = dict(desenho="cabra", pos=(1500, 1150), s=1.2, furinhos=False)
VISUAL[5] = dict(
    bg="curral_noite", tensao=0.8, foco=0,
    cam25=[(0, 800, 760, 1.2, 0.0), ("w:cabra-0.01", 800, 760, 1.2, 0.0), ("w:cabra", 1250, 900, 1.45, 0.08), ("w:coisa", 1400, 860, 1.6, 0.1),
           ("w:espinho-0.01", 1400, 860, 1.6, 0.1), ("w:espinho", 1450, 900, 2.2, 0.12), ("w:barulho-0.01", 1450, 900, 2.2, 0.12),
           ("w:barulho", 1400, 960, 2.6, 0.12), ("w:tremeu-0.01", 1400, 960, 2.6, 0.12), ("w:tremeu", 650, 850, 2.4, 0.1),
           ("w:parou-0.01", 650, 850, 2.4, 0.1), ("w:parou", 1000, 840, 1.6, 0.15), ("end", 1250, 860, 1.9, 0.2)],
    beam=[(0, 0.30, 0.88, 330), ("w:cabra", 0.62, 0.89, 300), ("w:coisa-0.2", 0.62, 0.89, 300), ("w:coisa", 0.63, 0.72, 380),
          ("w:tremeu-0.3", 0.63, 0.72, 380), ("w:tremeu", 0.31, 0.66, 420), ("w:parou-0.2", 0.31, 0.66, 420), ("w:parou", 0.62, 0.72, 400),
          ("end", 0.62, 0.72, 420)],
    red_flash="w:virou",
    actors=[CABRA5,
            # de costas, agachada sobre a cabra: primeiro só o vulto (meia-luz), depois a pele cinza e a fileira de espinhos
            CRIA((1430, 1170), H=400, flip=True, escuro=0.82, de="w:coisa", some="w:pele", olho_k=0.6, boca=0.1),
            CRIA((1430, 1170), H=400, flip=True, escuro=0.0, de="w:pele", some="w:virou", espinhos="w:espinho", boca=0.1, vel=8),
            # ela gira o pescoço e encara a câmera (olhos acesos, boca fechada, na meia-sombra)
            CRIA((1430, 1170), H=400, flip=False, escuro=0.45, de="w:virou", boca=0.0, vel=3),
            A(CAIO, 620, [(0, "point_r")], h=CAIO_H, y=1195, prop="lanterna", mood="scared", look=0.8, noblink=True, vivo=True,
              costas=False)])

# ------------------------------------------------------------------ CENA 6: a corrida; a porta da cozinha; "TUM"
VISUAL[6] = dict(
    bg="terreiro_noite", tensao=1.0, foco=0, pops=[("TUM", "w:bateu", 0.17, 0.40), ("TUM", "w:junto", 0.2, 0.46)],
    cam25=[(0, 1300, 780, 1.1, 0.0), ("w:lanterna", 1250, 860, 1.25, 0.06), ("w:porta-0.01", 1250, 860, 1.25, 0.06),
           ("w:porta", 700, 800, 1.5, 0.1), ("w:bateu-0.01", 700, 800, 1.5, 0.1), ("w:bateu", 480, 760, 1.8, 0.15), ("end", 560, 780, 1.6, 0.1)],
    fx=dict(shake=("w:bateu", "w:junto+0.9")),
    actors=[CRIA((2000, 1000), H=360, escuro=1.0, anda=(0, "w:porta", (1250, 1160), 460), pula="w:pular", vel=14),
            A(CAIO, 1500, [(0, "run")], h=CAIO_H, y=1190, prop="lanterna", prop_until="w:caiu", mood="scared",
              mov=[(0, _fx(1500), _fy(980), 300), ("w:porta", _fx(1000), _fy(1200), 540)], passos=(0, "w:porta"), noblink=True),
            COVER("cozinha_fundo", "w:porta"),
            dict(desenho="porta", sprite="cozinha_porta", de="w:porta", abre=("w:porta", "w:porta+0.4", "w:bateu", "w:bateu+0.12"),
                 treme=[("w:bateu", "w:junto+1.0")], forca=2.0, poeira="w:bateu"),
            A(CAIO, 640, [(0, "run"), ("w:avô", "flinch")], h=CAIO_H, y=1195, de="w:porta", mood="scared",
              mov=[("w:porta", _fx(330), _fy(1000), 360), ("w:avô", _fx(620), _fy(1195), CAIO_H)], passos=("w:porta", "w:avô")),
            A(VO, 450, [(0, "stand"), ("w:pelo", "reach")], h=VO_H, y=1215, de="w:avô", mood="determined", talk_voice="V", look=0.5)])

# ------------------------------------------------------------------ CENA 7: manhã, as pegadas, o guarda-roupa, a espingarda
VISUAL[7] = dict(
    bg="curral_dia", tensao=0.5, foco=0,
    cam25=[(0, 1200, 900, 1.5, 0.0), ("w:meu-0.01", 1200, 900, 1.5, 0.0), ("w:meu", 1150, 760, 1.2, 0.0), ("w:pegada-0.01", 1150, 760, 1.2, 0.0),
           ("w:pegada", 1100, 860, 1.25, 0.05), ("w:parava", 1700, 860, 1.4, 0.06), ("w:embaixo-0.01", 1700, 860, 1.4, 0.06),
           ("w:embaixo", 1250, 930, 1.9, 0.1), ("w:esperando-0.01", 1250, 930, 1.9, 0.1), ("w:esperando", 1500, 880, 1.5, 0.05),
           ("w:foi-0.01", 1500, 880, 1.5, 0.05), ("w:foi", 1500, 800, 1.5, 0.05), ("w:hoje-0.01", 1500, 800, 1.5, 0.05),
           ("w:hoje", 1700, 860, 1.7, 0.1), ("w:deixa-0.01", 1700, 860, 1.7, 0.1), ("w:deixa", 1600, 760, 2.1, 0.1), ("w:nada", 1650, 780, 2.3, 0.15), ("end", 1650, 790, 2.4, 0.18)],
    actors=[dict(desenho="cabra", pos=(1250, 1130), s=1.3),
            A(VO_DIA, 800, [(0, "stand")], h=VO_H, y=1215, olhar="baixo", mood="worried", vivo=True),
            COVER("terreiro_dia", "w:pegada"),
            dict(desenho="trilha", pos0=(300, 1060), pos1=(2000, 1070), n=11, s=0.75, de="w:pegada"),
            A(VO_DIA, 1150, [(0, "stand")], h=VO_H, y=1215, de="w:pegada", olhar="baixo", mood="worried", some="w:embaixo"),
            COVER("parede_janela", "w:embaixo"),
            dict(desenho="terra", pos=(1250, 1085), s=1.5, de="w:embaixo"),
            A(VO_DIA, 900, [(0, "stand")], h=VO_H, y=1215, de="w:embaixo", some="w:foi", look=0.3, mood="worried", vivo=True),
            A(CAIO, 1700, [(0, "stand")], h=CAIO_H, y=1195, de="w:embaixo", some="w:foi", flip=True, look=0.6, mood="worried", talk_voice="C", vivo=True),
            COVER("quarto_vo_fundo", "w:foi"),
            dict(desenho="armario", de="w:foi+0.4"),
            A(VO, 1650, [(0, "reach"), ("w:hoje", "point_r")], h=VO_H, y=1215, de="w:foi", prop="espingarda", prop_from="w:hoje", mood="worried",
              talk_voice="V", look=-0.5, vivo=True),
            A(CAIO, 1150, [(0, "stand")], h=CAIO_H, y=1195, de="w:foi", look=0.8, mood="worried", talk_voice="C", vivo=True)])

# ------------------------------------------------------------------ CENA 8: CAPÍTULO 3 — a tocaia vira armadilha (00:30)
VISUAL[8] = dict(
    bg="curral_noite", tensao=0.75, foco=0, clock_card=0.3, clock_text="00:30", clock_s=0.5, clock_x=0.86, clock_y=190,
    cam25=[(0, 1250, 800, 1.2, 0.0), ("w:eu-0.01", 1250, 800, 1.2, 0.0), ("w:acendi", 1000, 1080, 2.0, 0.1), ("w:fresca-0.01", 1000, 1080, 2.0, 0.1),
           ("w:fresca", 1010, 1150, 2.7, 0.1), ("w:ela-0.01", 1010, 1150, 2.7, 0.1), ("w:ela", 1200, 800, 1.5, 0.05), ("w:apaga", 1300, 820, 1.7, 0.1),
           ("end", 1400, 860, 1.5, 0.1)],
    beam=[(0, 0.44, 0.9, 6000), ("w:acendi-0.1", 0.44, 0.9, 6000), ("w:acendi", 0.44, 0.92, 300), ("w:terra", 0.44, 0.92, 300),
          ("w:terra+0.6", 0.44, 0.92, 300), ("w:terra+0.7", 0.44, 0.92, 6000)],
    actors=[dict(desenho="cachorros", pos=(1700, 1140), s=0.72),
            dict(desenho="pegada", pos=(1020, 1205), s=1.2, fresca=True, ang=-90, de="w:pegada"),
            A(VO, 1250, [(0, "agacha")], h=VO_H, y=1195, prop="espingarda", look=0.8, mood="worried", talk_voice="V", vivo=True),
            A(CAIO, 950, [(0, "agacha")], h=CAIO_H, y=1210, look=0.8, mood="worried", prop="lanterna", vivo=True),
            dict(desenho="camada", layer="curral_cocho")])

# ------------------------------------------------------------------ CENA 9: três da manhã — os cachorros calam, o cocho range, a baba (3:00)
VISUAL[9] = dict(
    bg="curral_noite", tensao=0.9, foco=0, clock_card=0.2, clock_text="03:00", clock_s=0.5, clock_x=0.86, clock_y=190,
    cam25=[(0, 1350, 860, 1.4, 0.0), ("w:pararam", 1700, 1000, 1.9, 0.1), ("w:cocho-0.01", 1700, 1000, 1.9, 0.1), ("w:rangeu-0.4", 1100, 1260, 2.2, 0.1),
           ("w:meu-0.01", 1100, 1260, 2.2, 0.1), ("w:meu", 1100, 840, 1.4, 0.05), ("w:baba-0.01", 1100, 840, 1.4, 0.05), ("w:baba-0.5", 1000, 900, 2.8, 0.12),
           ("end", 1000, 880, 3.0, 0.15)],
    actors=[dict(desenho="cachorros", pos=(1700, 1140), s=0.72, calam="w:pararam"),
            A(VO, 1300, [(0, "agacha"), ("w:virou", "point_r")], h=VO_H, y=1195, prop="espingarda", look=0.8, mood="worried", vivo=True),
            A(CAIO, 1000, [(0, "agacha")], h=CAIO_H, y=1210, costas=True, mood="scared", vivo=True),
            dict(desenho="camada", layer="curral_cocho", sacode="w:rangeu"),
            dict(desenho="baba", pos=(1004, 690), cai=120, de="w:baba")])

# ------------------------------------------------------------------ CENA 10: o telhado — ela de cabeça pra baixo a um palmo do rosto
TEL = (1250, 545)           # a beira do telhado do curral (parede d=1.5)
VISUAL[10] = dict(
    bg="curral_noite", tensao=1.0, foco=0, red_flash="w:vermelhos",
    cam25=[(0, 1152, 700, 1.1, 0.0), ("w:apontou-0.01", 1152, 700, 1.1, 0.0), ("w:apontou", 1152, 760, 1.25, 0.05), ("w:vermelhos", 1152, 640, 1.5, 0.08),
           ("w:pendurada", 1152, 640, 1.6, 0.1), ("w:palmo-0.01", 1152, 640, 1.6, 0.1), ("w:palmo", 1050, 700, 2.6, 0.12), ("w:mirou-0.01", 1050, 700, 2.6, 0.12),
           ("w:mirou", 1200, 880, 1.8, 0.1), ("w:empurrei", 1150, 900, 2.2, 0.1), ("w:entra-0.01", 1150, 900, 2.2, 0.1), ("w:entra", 1200, 850, 2.0, 0.1), ("end", 1200, 850, 2.3, 0.14)],
    beam=[(0, 0.54, 0.42, 6000), ("w:apontou-0.1", 0.54, 0.42, 6000), ("w:apontou", 0.54, 0.45, 280), ("w:palmo", 0.46, 0.42, 300),
          ("w:mirou", 0.54, 0.44, 300), ("w:mirou+0.5", 0.56, 0.66, 480), ("end", 0.56, 0.66, 480)],
    actors=[CRIA(TEL, H=270, pende=True, escuro=0.15, de="w:vermelhos", boca=0.05, vel=6, d25=1.5),
            A(VO, 1350, [(0, "stand"), ("w:apontou", "mira_alto")], h=VO_H, y=1215, prop="lanterna", some="w:mirou", mood="terrified", look=-0.3, vivo=True),
            A(VO, 1350, [(0, "point_r")], h=VO_H, y=1215, prop="espingarda", de="w:mirou", mood="worried", look=-0.3, talk_voice="V"),
            A(CAIO, 1050, [(0, "stand"), ("w:empurrei", "empurra")], h=CAIO_H, y=1195, mood="terrified", look=0.3, vivo=True),
            dict(desenho="cabeca", pos=(1050, 590), s=0.55, gira=180, escuro=0.25, de="w:palmo", some="w:mirou", boca=0.0)])

# ------------------------------------------------------------------ CENA 11: a porta (do lado de dentro) arranhada
VISUAL[11] = dict(
    bg="terreiro_noite", tensao=1.0, foco=0,
    cam25=[(0, 1500, 780, 1.2, 0.0), ("w:trancou-0.01", 1500, 780, 1.2, 0.05), ("w:trancou", 960, 700, 1.25, 0.05), ("w:força-0.5", 960, 700, 1.3, 0.1), ("end", 960, 700, 1.4, 0.14)],
    fx=dict(shake=("w:aí", "end")),
    actors=[CRIA((2260, 696), H=190, pende=True, escuro=1.0, d25=2.0),
            A(VO, 1800, [(0, "run")], h=520, y=1195, costas=True, mov=[(0, _fx(1900), _fy(1195), 560), ("w:trancou", _fx(1000), _fy(980), 340)], passos=(0, "w:trancou")),
            A(CAIO, 2000, [(0, "run")], h=430, y=1195, costas=True, mov=[(0, _fx(2050), _fy(1195), 440), ("w:trancou", _fx(1150), _fy(1000), 280)], passos=(0, "w:trancou")),
            COVER("sala_noite", "w:trancou"),
            dict(desenho="porta", sprite="sala_porta", treme=[("w:aí", "end")], forca=1.2, marcas="w:arranhar", fresta="w:força", poeira="w:aí"),
            A(VO, 760, [(0, "stand")], h=VO_H, y=1215, de="w:trancou", mood="terrified", look=-0.7, vivo=True, flip=True),
            A(CAIO, 1080, [(0, "flinch")], h=CAIO_H, y=1195, de="w:trancou", mood="scared", look=-0.7, vivo=True, flip=True)])

# ------------------------------------------------------------------ CENA 12: atrás do sofá, a porta tremendo
SOFA = dict(layer="sala_noite_sofa", d25=1.15)
VISUAL[12] = dict(
    bg="sala_noite", tensao=0.85, foco=0, fx=dict(shake=(0, "end")),
    cam25=[(0, 1150, 760, 1.35, 0.0), ("end", 1250, 800, 1.6, 0.1)],
    actors=[dict(desenho="porta", sprite="sala_porta", treme=[(0, "end")], forca=0.8, marcas=0, fresta=0, d25=1.6), SOFA,
            A(VO, 1500, [(0, "agacha")], h=VO_H, y=1225, mood="terrified", look=-0.6, prop="espingarda", vivo=True),
            A(CAIO, 1180, [(0, "agacha")], h=CAIO_H, y=1225, mood="scared", look=-0.6, talk_voice="C", vivo=True)])

# ------------------------------------------------------------------ CENA 13: dois furinhos (3:12) — a porta cedendo durante as falas
TRANCOS = [("w:pulou", "w:pulou+0.5"), ("w:abriu", "w:abriu+0.4"), ("w:cicatrizes", "w:cicatrizes+0.5"), ("w:atirou", "w:atirou+0.4"), ("w:parafuso", "w:parafuso+0.6"),
           ("w:sempre", "w:sempre+0.4"), ("w:novo", "w:novo+0.4")]
VISUAL[13] = dict(
    bg="sala_noite", tensao=0.9, foco=0, clock_card=0.3, clock_text="03:12", clock_s=0.5, clock_x=0.86, clock_y=190,
    cam25=[(0, 1150, 780, 1.4, 0.0), ("w:pulou-0.01", 1150, 780, 1.4, 0.0), ("w:pulou", 1250, 800, 1.5, 0.08), ("w:cicatrizes-0.01", 1250, 800, 1.5, 0.08),
           ("w:cicatrizes", 1500, 900, 2.8, 0.12), ("w:quando-0.01", 1500, 900, 2.8, 0.12), ("w:quando", 1350, 800, 1.6, 0.06),
           ("w:parafuso-0.01", 1350, 800, 1.6, 0.06), ("w:parafuso", 1330, 1180, 2.8, 0.1), ("w:quem-0.01", 1330, 1180, 2.8, 0.1),
           ("w:quem", 1350, 800, 1.5, 0.05), ("w:era-0.01", 1350, 800, 1.5, 0.05), ("w:era", 1180, 880, 2.3, 0.1), ("w:dia-0.01", 1180, 880, 2.3, 0.1),
           ("w:dia", 1350, 800, 1.5, 0.05), ("w:aguentar-0.01", 1350, 800, 1.5, 0.05), ("w:aguentar", 1170, 430, 3.0, 0.1), ("end", 1170, 440, 3.2, 0.15)],
    fx=dict(shake=("w:pulou", "w:pulou+0.5")),
    actors=[dict(desenho="porta", sprite="sala_porta", treme=TRANCOS, forca=1.4, marcas=0, fresta="w:atirou", d25=1.6),
            dict(desenho="pendulo", treme=TRANCOS, d25=1.6), SOFA,
            A(VO, 1500, [(0, "agacha")], h=VO_H, y=1225, mood="worried", look=-0.4, talk_voice="V", vivo=True),
            dict(desenho="cicatrizes", pos=(1500, 842), s=0.6, de="w:cicatrizes", some="w:quando"),
            A(CAIO, 1180, [(0, "agacha"), ("w:cicatrizes", "chin")], h=CAIO_H, y=1225, mood="scared", look=-0.5, talk_voice="C", vivo=True),
            dict(desenho="parafuso", pos=(1350, 1215), de="w:parafuso")])

# ------------------------------------------------------------------ CENA 14: o fogão a lenha — o pé de três dedos e o fogo
VISUAL[14] = dict(
    bg="sala_noite", tensao=0.9, foco=0,
    cam25=[(0, 1250, 760, 1.4, 0.0), ("w:silêncio-0.01", 1250, 760, 1.4, 0.0), ("w:silêncio", 1280, 800, 1.5, 0.06), ("w:fogão-0.01", 1280, 800, 1.5, 0.06),
           ("w:fogão", 1250, 720, 1.5, 0.08), ("w:descendo", 1250, 760, 2.1, 0.12), ("w:meu-0.01", 1250, 760, 2.1, 0.12), ("w:meu", 1050, 800, 1.4, 0.06),
           ("w:riscou", 1200, 760, 1.9, 0.1), ("w:gritou-0.01", 1200, 760, 1.9, 0.1), ("w:gritou", 800, 520, 1.6, 0.05), ("end", 820, 540, 1.8, 0.1)],
    fx=dict(shake=("w:gritou", "w:gritou+0.8")),
    actors=[dict(desenho="porta", sprite="sala_porta", treme=[(0, "w:parou")], forca=1.2, marcas=0, d25=1.6), SOFA,
            A(VO, 1450, [(0, "stand")], h=VO_H, y=1215, mood="terrified", look=-0.2, prop="espingarda", some="w:fogão", vivo=True),
            A(CAIO, 1100, [(0, "stand")], h=CAIO_H, y=1195, mood="scared", look=-0.2, some="w:fogão", vivo=True),
            COVER("cozinha_fundo", "w:fogão", some="w:gritou"),
            dict(desenho="fogao", cinza="w:caiu", fim_cinza="w:meu", pe=("w:descendo", "w:meu"), fogo=("w:riscou", "w:gritou"), de="w:fogão"),
            A(VO, 760, [(0, "stand"), ("w:jogou", "empurra"), ("w:riscou", "reach")], h=VO_H, y=1215, de="w:fogão", some="w:gritou", mood="determined",
              look=0.7, vivo=True),
            COVER("terreiro_noite", "w:gritou"),
            dict(desenho="faiscas", pos=(700, 330), de="w:gritou"),
            CRIA((700, 340), H=190, escuro=1.0, de="w:gritou+0.3", anda=("w:gritou+0.3", "end", (1150, 760), 190), vel=14)])

# ------------------------------------------------------------------ CENA 15: ela já estava dentro de casa
VISUAL[15] = dict(
    bg="cozinha", tensao=0.85, foco=0,
    cam25=[(0, 1250, 720, 1.5, 0.0), ("w:aí-0.01", 1250, 720, 1.5, 0.0), ("w:aí", 1660, 700, 1.8, 0.1), ("w:abriu", 1660, 640, 2.0, 0.12),
           ("w:janela-0.01", 1660, 640, 2.0, 0.12), ("w:janela", 950, 700, 1.5, 0.06), ("w:fugido-0.01", 950, 700, 1.5, 0.06), ("w:fugido", 1200, 800, 1.5, 0.06),
           ("w:dentro-0.01", 1200, 800, 1.5, 0.06), ("w:dentro", 1400, 840, 2.6, 0.1), ("end", 1400, 840, 2.8, 0.14)],
    actors=[dict(desenho="fogao", cinza=None, fogo=None),
            COVER("sala_noite", "w:aí", some="w:janela"),
            dict(desenho="porta", sprite="sala_porta_fundo", abre=("w:abriu", "w:abriu+1.6"), de="w:aí", some="w:janela"),
            COVER("quarto_fundo", "w:janela"),
            dict(desenho="janela_aberta", de="w:janela"),
            dict(desenho="trilha", pos0=(1000, 1090), pos1=(1580, 1010), n=5, s=0.9, de="w:janela"),
            A(VO, 1400, [(0, "stand")], h=VO_H, y=1215, moods=[(0, "worried"), ("w:aí", "terrified"), ("w:dentro", "scared")], look=0.5, prop="espingarda",
              noblink=False, vivo=True),
            A(CAIO, 1000, [(0, "stand")], h=CAIO_H, y=1195, de=0, mood="scared", look=0.5, vivo=True, some="w:aí")])

# ------------------------------------------------------------------ CENA 16: CAPÍTULO 5 — o corredor, ela fareja a cama (3:31)
PEN16 = dict(desenho="penumbra", forca=175, buracos=[(1500, 500, 420), (320, 600, 260), (2050, 600, 300)], de="w:apagou", fade=0.6, d25=0.97)
VISUAL[16] = dict(
    bg="sala_noite", tensao=0.95, foco=0, clock_card=0.3, clock_text="03:31", clock_s=0.5, clock_x=0.86, clock_y=190,
    cam25=[(0, 900, 760, 1.4, 0.0), ("w:unhas-0.01", 900, 760, 1.4, 0.0), ("w:unhas", 1800, 470, 1.5, 0.08), ("w:faltavam-0.01", 1800, 470, 1.5, 0.08),
           ("w:faltavam", 1300, 800, 1.5, 0.05), ("w:tapei-0.01", 1300, 800, 1.5, 0.05), ("w:tapei", 1180, 840, 2.4, 0.1), ("w:colocou-0.01", 1180, 840, 2.4, 0.1),
           ("w:colocou", 1500, 860, 2.7, 0.1), ("w:passou-0.01", 1220, 860, 2.7, 0.1), ("w:passou", 1500, 1120, 1.7, 0.1), ("w:quarto-0.01", 1500, 1120, 1.7, 0.1),
           ("w:quarto", 1250, 700, 1.4, 0.06), ("w:fungando", 1500, 800, 1.8, 0.1), ("w:aí-0.01", 1500, 800, 1.8, 0.1), ("w:aí", 1450, 760, 1.5, 0.08), ("end", 1450, 760, 2.0, 0.14)],
    actors=[dict(desenho="porta", sprite="sala_porta", d25=1.6),
            dict(desenho="porta", sprite="sala_porta_fundo", abre=(0, 0.1), d25=1.6),
            CRIA((2050, 880), H=360, pose="em_pe", escuro=1.0, de="w:unhas", some="w:faltavam", anda=("w:unhas", "w:chiado", (2050, 900), 420), vel=4, d25=1.6),
            SOFA,
            dict(desenho="pes", de="w:passou", ate="w:quarto", x0=2100, x1=700, y=1235, s=1.1),
            A(VO, 700, [(0, "reach"), ("w:voltou", "stand"), ("w:colocou", "reach")], h=VO_H, y=1215, prop="espingarda", prop_from="w:colocou", mood="terrified", look=0.5,
              walk=("w:voltou", "w:colocou", _fx(700), _fx(1500)), vivo=True),
            A(CAIO, 900, [(0, "stand"), ("w:tapei", "cobre_boca")], h=CAIO_H, y=1195, mood="terrified", look=0.5, noblink=True,
              walk=("w:voltou", "w:tapei", _fx(900), _fx(1180)), vivo=True),
            COVER("quarto_fundo", "w:quarto"),
            dict(desenho="cama", de="w:quarto"),
            CRIA((1560, 800), H=420, flip=True, escuro=1.0, de="w:quarto", some="w:aí", vel=4),
            CRIA((1700, 905), H=560, pose="em_pe", escuro=1.0, de="w:aí", vel=4),
            PEN16])

# ------------------------------------------------------------------ CENA 17: por cima do sofá — as mãos, a cabeça, a boca aberta
VISUAL[17] = dict(
    bg="sala_noite", tensao=1.0, foco=0, red_flash="w:abriu", fx=dict(shake=("w:agulha", "w:agulha+0.4")),
    cam25=[(0, 1350, 860, 1.25, 0.0), ("w:mãos-0.01", 1350, 860, 1.25, 0.0), ("w:mãos", 1350, 900, 1.8, 0.1), ("w:cabeça-0.01", 1350, 900, 1.8, 0.1),
           ("w:cabeça", 1350, 800, 1.45, 0.12), ("w:abriu-0.01", 1350, 780, 1.6, 0.12), ("w:abriu", 1350, 810, 2.9, 0.14), ("w:descendo-0.01", 1350, 810, 2.9, 0.14),
           ("w:descendo", 1120, 870, 2.2, 0.14), ("end", 1100, 860, 2.4, 0.18)],
    actors=[dict(desenho="porta", sprite="sala_porta", d25=1.6),
            dict(desenho="penumbra", forca=140, buracos=[(1500, 500, 420), (2050, 600, 300)], d25=1.3),
            dict(desenho="cabeca", pos=(1350, 1010), s=0.8, desce=("w:cabeça", -300), abre="w:abriu", boca_max=0.9, dentes=True, escuro=0.15, de="w:cabeça", d25=1.15,
                 vai=("w:descendo", -240, 70)),
            SOFA,
            dict(desenho="maos", pos=(1350, 884), sep=400, s=1.05, de="w:mãos", d25=1.15),
            A(VO, 1760, [(0, "agacha")], h=VO_H, y=1235, mood="terrified", look=-0.3, prop="espingarda", vivo=True),
            A(CAIO, 930, [(0, "agacha")], h=CAIO_H, y=1235, mood="terrified", look=-0.3, noblink=True, vivo=True)])

# ------------------------------------------------------------------ CENA 18: o tiro
VISUAL[18] = dict(
    bg="sala_noite", tensao=1.0, foco=0, flash="w:tiro", fx=dict(shake=("w:tiro", "w:tiro+0.5")),
    cam25=[(0, 1150, 800, 1.35, 0.0), ("w:fecha-0.01", 1150, 800, 1.35, 0.0), ("w:fecha", 800, 860, 2.4, 0.12), ("w:fechei-0.01", 800, 860, 2.4, 0.12),
           ("w:fechei", 1150, 800, 1.5, 0.05), ("end", 1150, 800, 1.6, 0.08)],
    actors=[dict(desenho="porta", sprite="sala_porta", d25=1.6),
            dict(desenho="penumbra", forca=130, buracos=[(1500, 500, 420), (2050, 600, 300)], d25=1.3),
            CRIA((1560, 1100), H=470, pose="em_pe", escuro=0.3, boca=0.5, vel=4, d25=1.15),
            SOFA,
            A(VO, 1120, [(0, "stand"), ("w:levantou", "point_r")], h=VO_H + 60, y=1250, costas=True, prop="espingarda", mood="determined", vivo=True),
            A(CAIO, 740, [(0, "agacha"), ("w:vô", "reach")], h=CAIO_H, y=1230, mood="scared", eyes_at="w:fecha", talk_voice="C", look=0.6, vivo=True),
            dict(desenho="preto", de="w:tiro+0.14", d25=0.9)])

# ------------------------------------------------------------------ CENA 19: o amanhecer
VISUAL[19] = dict(
    bg="sala_manha", tensao=0.4, foco=0,
    cam25=[(0, 1100, 760, 1.3, 0.0), ("w:porta-0.01", 1100, 760, 1.3, 0.0), ("w:porta", 800, 700, 1.5, 0.06), ("w:terreiro-0.01", 800, 700, 1.5, 0.06),
           ("w:terreiro", 1250, 1000, 1.5, 0.1), ("w:rastro", 1400, 1020, 1.6, 0.12), ("w:sulcos", 1580, 1000, 1.7, 0.12), ("w:nunca-0.01", 1580, 1000, 1.7, 0.12),
           ("w:nunca", 1300, 880, 1.2, 0.0), ("end", 1300, 900, 1.1, 0.0)],
    actors=[dict(desenho="clarao", box=(170, 260, 1300, 1250)),
            dict(layer="sala_manha_sofa", d25=1.15),
            A(CAIO, 1400, [(0, "agacha"), ("w:abri+1.5", "stand")], h=CAIO_H, y=1230, mood="worried", look=-0.6, some="w:terreiro", vivo=True),
            COVER("terreiro_dia", "w:terreiro"),
            dict(desenho="espingarda_chao", pos=(1000, 1150), s=1.0, de="w:terreiro"),
            dict(desenho="chapeu", pos=(1420, 1120), s=1.0, de="w:terreiro", some="w:nunca"),
            dict(desenho="trilha", pos0=(1180, 1085), pos1=(1700, 1075), n=6, s=0.75, sulcos=True, de="w:rastro"),
            dict(desenho="cana", layer="cana_dia", de="w:terreiro"),
            A(CAIO_CHAPEU, 1480, [(0, "stand")], h=380, y=1110, costas=True, de="w:nunca", mood="worried", vivo=True)])

# ------------------------------------------------------------------ CENA 20: hoje — o telefonema (3:00)
PIP20 = dict(bg="alojamento", crop=(1300, 500, 1250), t0="w:pai", t1="w:abri", rotulo="FILHO • acampamento",
             actors=[A(FILHO, 1210, [(0, "stand")], h=CAIO_H, y=700, deitada=90, mood="terrified", noblink=True, look=0.9),
                     dict(desenho="lencol", cama=(820, 820, 1700, 900), ini=330, cor=1),
                     dict(desenho="vidro", box=(1200, 230, 1800, 650), riscos=["w:janela", "w:janela+1.2", "w:cachorros-0.3"], seed=5)])
VISUAL[20] = dict(
    bg="apto", tensao=0.8, foco=0, pip=PIP20, fx=dict(shake=("w:cachorros", "w:cachorros+0.4")),
    cam25=[(0, 1100, 700, 1.3, 0.0), ("w:tocou-0.01", 1100, 700, 1.3, 0.0), ("w:tocou", 1480, 700, 3.0, 0.1), ("w:pai-0.01", 1480, 700, 3.0, 0.1),
           ("w:pai", 1250, 830, 1.8, 0.1), ("w:cachorros-0.01", 1250, 830, 1.8, 0.1), ("w:cachorros", 1250, 840, 2.0, 0.14), ("w:abri-0.01", 1250, 800, 2.1, 0.14),
           ("w:abri", 1750, 760, 1.5, 0.06), ("w:espingarda-0.01", 1750, 760, 1.5, 0.06), ("w:espingarda", 1700, 800, 1.8, 0.1), ("end", 1700, 800, 2.1, 0.14)],
    actors=[A(CAIO_ADULTO, 1085, [(0, "stand")], h=CAIO_H, y=772, deitada=90, mood="calm", some="w:pai", eyes_at=0.01),
            dict(desenho="lencol", cama=C.AP_CAMA, ini=300, cor=1, some="w:pai"),
            dict(desenho="celular", pos=(1480, 730), s=0.35, de="w:tocou", some="w:pai"),
            A(CAIO_ADULTO, 1250, [(0, "phone_up")], h=AD_H, y=1210, prop="phone", de="w:pai", some="w:abri", mood="worried", noblink=True, look=0.5, talk_voice=None, vivo=True),
            dict(desenho="cadeira", pos=(1950, 1215), de="w:abri"),
            A(CAIO_ADULTO, 1950, [(0, "reach_up")], h=600, y=1030, de="w:abri", some="w:espingarda", mood="worried", look=0.3),
            dict(desenho="pano", pos=(1950, 1215), de="w:espingarda"),
            A(CAIO_ADULTO, 1700, [(0, "stand")], h=AD_H, y=1210, de="w:espingarda", prop="espingarda", mood="worried", look=0.3, vivo=True)])

# ------------------------------------------------------------------ CENA 21: final e chamada (o terço direito é o Caio, o esquerdo é o cartão)
VISUAL[21] = dict(
    bg="apto", tensao=0.9, foco=0, cta_short="w:você", cta_txt=("VOCÊ", "ATIRARIA?"), cta_y=330, cta_x=0.27,
    cam25=[(0, 1250, 760, 1.15, 0.0), ("end", 1250, 760, 1.25, 0.04)],
    actors=[A(CAIO_ADULTO, 1990, [(0, "stand")], h=700, y=1215, prop="espingarda", mood="worried", look=-0.2, noblink=True, vivo=True)])
