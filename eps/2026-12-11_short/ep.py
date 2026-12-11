# -*- coding: utf-8 -*-
"""Caso Assombrado — junta o episódio e roda o motor.

  falas.py  (narrador):    MOTOR_VOZ, VOZES, FALAS = [dict(cena=..., segs=[...], ...), ...]
  visual.py (animador):    VISUAL = {cena: dict(bg=..., cam25=[...], foco=..., actors=[...], ...)}, TITULO, LUZ_BG
  sons.py   (sonoplasta):  SONS = {cena: dict(sfx=[...], music_off=..., tensao=...)}, SFX_EXTRA, GAIN_EXTRA
  cenas.py  (animador):    desenha os cenários em bg/ e define C25 (as camadas de cada cenário 2.5D)
  config_ep.py:            FORMATO ("short" | "longo") e SAIDA (o .mp4)

Uso: python ep.py [--plan | --frames | --shot N]
  --plan    gera as vozes, mostra a duração de cada cena e confere as deixas (w:palavra) do visual e dos sons
  --frames  2 quadros por cena em build/frames/ (--shot N: 3 quadros só da cena N)
  (nada)    renderiza o vídeo (o cache de cada cena continua de onde parou)
"""
import motor
from motor import main

import cenas
import falas
import sons
import visual


def _montar():
    """uma cena por entrada de FALAS, na ordem; o visual e os sons entram pela chave 'cena'"""
    chaves = [f.get("cena") for f in falas.FALAS]
    if None in chaves or len(set(chaves)) != len(chaves):
        raise SystemExit("falas.py: toda entrada de FALAS precisa de uma 'cena' única (ex.: cena=1, cena='titulo')")
    sobra = (set(visual.VISUAL) | set(sons.SONS)) - set(chaves)
    if sobra:
        print(f"ATENÇÃO: visual.py/sons.py têm cenas que não estão em falas.py: {sorted(map(str, sobra))}")
    shots = []
    for f in falas.FALAS:
        sh = dict(f)
        for parte, nome in ((visual.VISUAL, "visual.py"), (sons.SONS, "sons.py")):
            extra = parte.get(f["cena"], {})
            dup = set(extra) & set(sh) - {"cena"}
            if dup:
                raise SystemExit(f"cena {f['cena']}: {nome} repete campos que já estão definidos: {sorted(dup)}")
            sh.update(extra)
        if not sh.get("title"):
            sh.setdefault("segs", [])
        shots.append(sh)
    return shots


# vozes
motor.USAR_EL = falas.MOTOR_VOZ == "elevenlabs"
if falas.MOTOR_VOZ not in ("elevenlabs", "edge"):
    raise SystemExit("falas.MOTOR_VOZ precisa ser 'elevenlabs' ou 'edge'")
motor.EL_VOZES = {k: v["el"] for k, v in falas.VOZES.items() if v.get("el")}
motor.VOICES = {k: v["edge"] for k, v in falas.VOZES.items() if v.get("edge")}
motor.TENSAS = {k for k, v in falas.VOZES.items() if v.get("tensa")}
motor.TOM = {k: v["tom"] for k, v in falas.VOZES.items() if v.get("tom")}
motor.VEL_VOZ = getattr(falas, "VEL_VOZ", motor.VEL_VOZ)
_falta = [k for k in falas.VOZES if k not in (motor.EL_VOZES if motor.USAR_EL else motor.VOICES)]
if _falta:
    raise SystemExit(f"falas.py: as vozes {_falta} não têm '{'el' if motor.USAR_EL else 'edge'}' (não misture os motores no mesmo vídeo)")

# cenários, visual e sons
motor.C25.update(cenas.C25)
motor.TITULO.update(getattr(visual, "TITULO", {}))
motor.LUZ_BG.update(getattr(visual, "LUZ_BG", {}))
motor.DESENHOS.update(getattr(visual, "DESENHOS", {}))
motor.SFX9.update(getattr(sons, "SFX_EXTRA", {}))
motor.GAIN9.update(getattr(sons, "GAIN_EXTRA", {}))
motor.SHOTS[:] = _montar()

if __name__ == "__main__":
    main()
