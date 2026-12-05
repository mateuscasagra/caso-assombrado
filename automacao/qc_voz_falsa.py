"""QC sem rede: roda o ep.py com uma voz FALSA (silêncio com tempos de palavra estimados).
Só para conferir duração aproximada (--plan) e quadros (--frames) nesta nuvem, onde a edge-tts
(WebSocket) e o ElevenLabs não respondem. Não grava nada em voz_cache/ nem em build/vo_*.
Uso (de dentro de eps/<id>/): python /caminho/qc_voz_falsa.py --plan | --frames | --shot N"""
import os, re, runpy, sys
import numpy as np
sys.path.insert(0, os.getcwd())
import motor

CPS = 15.5   # caracteres por segundo da edge-tts pt-BR (+8%), estimativa

def tts_falsa(vk, text, enf=False):
    limpo = re.sub(r"\[[^\]]*\]", "", text)
    pal = [p for p in limpo.split() if p.strip(".,;:!?…\"“”()-")]
    dur = max(0.35, len(limpo) / CPS)
    tot = sum(len(p) + 1 for p in pal) or 1
    t, ws = 0.0, []
    for p in pal:
        d = dur * (len(p) + 1) / tot
        ws.append([t, t + d * 0.9, p.strip(".,;:!?…\"“”()")])
        t += d
    return np.zeros(int(dur * motor.SR), np.float32) + 1e-3, ws

motor.tts = tts_falsa
motor.tts_el = lambda vk, text: tts_falsa(vk, text)
sys.argv = ["ep.py"] + sys.argv[1:]
runpy.run_path("ep.py", run_name="__main__")
