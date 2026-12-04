# -*- coding: utf-8 -*-
"""Caso Assombrado: gera a narração com o Chatterbox multilíngue (português) e os tempos de cada palavra.

Feito para rodar no Google Colab com GPU (o notebook narracao_chatterbox.ipynb chama este script),
mas também roda em qualquer PC com o pacote chatterbox-tts (bem mais devagar sem placa de vídeo).

Uso:
    python gerar.py --roteiro roteiro.json --saida pasta_saida [--simular]

--simular troca o modelo por um ruído com a duração certa, para testar o fluxo sem GPU nem download.

Saída (em pasta_saida/):
    segs/cb_<chave>.wav    um áudio por trecho (48 kHz mono), sem silêncio nas pontas
    segs/cb_<chave>.json   tempos por palavra [[inicio, fim, "palavra"], ...] (mesmo formato do cache da edge-tts)
    indice.json            ordem dos trechos, chaves, parâmetros, durações e pausas
    narracao_completa.wav  tudo junto com as pausas, para ouvir
    palavras_completa.json tempos de todas as palavras na narração completa
O cache é por trecho: se a sessão cair, rode de novo e ele continua de onde parou.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import wave

import numpy as np

SR = 48000                     # mesma taxa do pipeline do canal
LEAD, TAIL = 0.3, 0.5          # silêncio no começo e no fim da narração completa
PADRAO = dict(exaggeration=0.5, cfg_weight=0.5, temperature=0.8, vel=1.0, seed=7)
TENTATIVAS = 4                 # o Chatterbox às vezes engole ou repete palavras: gera de novo com outra semente


# ------------------------------------------------------------------ utilidades
def md5_arquivo(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def chave(texto, params, ref_md5):
    base = ref_md5 + json.dumps(params, sort_keys=True) + texto
    return hashlib.md5(base.encode("utf-8")).hexdigest()[:10]


def palavras(texto):
    """palavras como aparecem na legenda (sem pontuação nas pontas)"""
    out = []
    for tok in texto.split():
        w = tok.strip(".,;:!?…\"“”‘’'()[]—–-")
        if w:
            out.append(w)
    return out


def para_alinhar(w):
    """o alinhador só conhece a-z e apóstrofo: 'você' -> 'voce', 'Boas-Vindas' -> 'boasvindas'"""
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z']", "", w)


def salvar_wav(p, x, sr=SR):
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def ler_wav(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def aparar(x, sr=SR):
    """tira silêncio do começo e do fim, deixando uma folguinha"""
    pico = float(np.abs(x).max()) if len(x) else 0.0
    if pico <= 0:
        return x
    on = np.nonzero(np.abs(x) > 0.02 * pico)[0]
    return x[max(0, on[0] - int(0.03 * sr)): on[-1] + int(0.08 * sr)]


def mudar_velocidade(x, vel, pasta_tmp):
    """vel < 1 deixa mais lento, sem mudar o tom (ffmpeg atempo); bom entre 0.85 e 1.15"""
    if abs(vel - 1.0) < 1e-3:
        return x
    a, b = os.path.join(pasta_tmp, "_vel_in.wav"), os.path.join(pasta_tmp, "_vel_out.wav")
    salvar_wav(a, x)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a, "-af", f"atempo={vel:.4f}", "-ar", str(SR), "-ac", "1", b], check=True)
    y = ler_wav(b)
    os.remove(a); os.remove(b)
    return y


# ------------------------------------------------------------------ modelo (Chatterbox) e alinhador (MMS)
class Voz:
    def __init__(self, simular=False):
        self.simular = simular
        self.modelo = None
        self.ref_atual = None
        self.alinhador = None

    def _carregar(self):
        if self.simular or self.modelo is not None:
            return
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        if dev == "cpu":
            print("ATENÇÃO: sem GPU. No Colab: Ambiente de execução > Alterar o tipo > GPU T4. Vai funcionar, mas bem devagar.")
        t = time.time()
        try:
            self.modelo = ChatterboxMultilingualTTS.from_pretrained(device=dev)
        except Exception as e:
            # arquivo do modelo incompleto/corrompido no cache (download interrompido): apaga e baixa de novo
            import shutil
            from huggingface_hub import constants
            pasta = os.path.join(constants.HF_HUB_CACHE, "models--ResembleAI--chatterbox")
            print(f"modelo no cache com defeito ({type(e).__name__}: {e}). Apagando {pasta} e baixando de novo...")
            shutil.rmtree(pasta, ignore_errors=True)
            self.modelo = ChatterboxMultilingualTTS.from_pretrained(device=dev)
        self.dev = dev
        print(f"modelo carregado em {time.time() - t:.0f} s ({dev})")

    def falar(self, texto, ref, p, lingua):
        """devolve o áudio a 48 kHz"""
        n = len(palavras(texto))
        if self.simular:
            rng = np.random.default_rng(p["seed"])
            return (rng.standard_normal(int(n / 2.6 * SR)) * 0.1).astype(np.float32)
        import torch
        import torchaudio.functional as AF
        self._carregar()
        if ref and ref != self.ref_atual:
            self.modelo.prepare_conditionals(ref, exaggeration=p["exaggeration"])
            self.ref_atual = ref
        torch.manual_seed(p["seed"])
        wav = self.modelo.generate(texto, language_id=lingua, exaggeration=p["exaggeration"],
                                   cfg_weight=p["cfg_weight"], temperature=p["temperature"])
        wav = AF.resample(wav, self.modelo.sr, SR)
        return wav.squeeze(0).cpu().numpy().astype(np.float32)

    def alinhar(self, x, ws):
        """tempos [inicio, fim] de cada palavra (o texto é conhecido, então é alinhamento forçado)"""
        if self.simular:
            d = len(x) / SR
            return [[d * i / len(ws), d * (i + 0.9) / len(ws)] for i in range(len(ws))], 1.0
        import torch
        import torchaudio
        import torchaudio.functional as AF
        if self.alinhador is None:
            b = torchaudio.pipelines.MMS_FA
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            self.alinhador = (b, b.get_model(with_star=False).to(dev), b.get_tokenizer(), b.get_aligner(), dev)
        b, m, tok, ali, dev = self.alinhador
        idx = [i for i, w in enumerate(ws) if para_alinhar(w)]
        alvo = [para_alinhar(ws[i]) for i in idx]
        if not alvo:
            d = len(x) / SR
            return [[d * i / len(ws), d * (i + 0.9) / len(ws)] for i in range(len(ws))], 1.0
        wav16 = AF.resample(torch.from_numpy(x).unsqueeze(0), SR, int(b.sample_rate)).to(dev)
        with torch.inference_mode():
            emis, _ = m(wav16)
            spans = ali(emis[0], tok(alvo))
        frame = wav16.size(1) / emis.size(1) / b.sample_rate
        tempos = [None] * len(ws)
        score = []
        for i, sp in zip(idx, spans):
            tempos[i] = [sp[0].start * frame, sp[-1].end * frame]
            score += [s.score for s in sp]
        for i in range(len(ws)):          # palavra sem letras (ex.: número): encosta na anterior
            if tempos[i] is None:
                t = tempos[i - 1][1] if i else 0.0
                tempos[i] = [t, t]
        return tempos, float(np.mean(score)) if score else 0.0


# ------------------------------------------------------------------ geração
def gerar_trecho(voz, texto, ref, p, lingua, pasta_tmp):
    ws = palavras(texto)
    esperado = max(0.6, len(ws) / 2.5)              # ~150 palavras/min
    melhor = None
    for k in range(TENTATIVAS):
        q = dict(p, seed=p["seed"] + k)
        x = aparar(voz.falar(texto, ref, q, lingua))
        x = mudar_velocidade(x, p["vel"], pasta_tmp)
        tempos, conf = voz.alinhar(x, ws)
        d = len(x) / SR
        sobra = d - tempos[-1][1]                    # áudio depois da última palavra = provável ruído/repetição
        if sobra > 0.6:
            x = x[: int((tempos[-1][1] + 0.12) * SR)]
            d = len(x) / SR
        ok = 0.45 * esperado <= d <= 2.3 * esperado and conf > 0.25
        nota = conf - abs(np.log(d / esperado)) * 0.2
        if melhor is None or nota > melhor[0]:
            melhor = (nota, x, tempos, conf)
        if ok:
            break
        print(f"    tentativa {k + 1}: {d:.1f} s (esperado ~{esperado:.1f} s), confiança {conf:.2f} -> gerando de novo")
    _, x, tempos, conf = melhor
    return x, [[round(a, 4), round(b, 4), w] for (a, b), w in zip(tempos, ws)], conf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roteiro", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--simular", action="store_true")
    a = ap.parse_args()

    base = os.path.dirname(os.path.abspath(a.roteiro))
    cfg = json.load(open(a.roteiro, encoding="utf-8"))
    lingua = cfg.get("lingua", "pt")
    respiro = float(cfg.get("respiro", 0.08))       # pausa mínima entre trechos seguidos (igual ao GAPSEG)
    padrao = dict(PADRAO, **cfg.get("padrao", {}))
    vozes = cfg["vozes"]
    segs = cfg["segs"]
    pasta_segs = os.path.join(a.saida, "segs")
    os.makedirs(pasta_segs, exist_ok=True)

    refs = {}
    for vk, v in vozes.items():
        r = v.get("voz_base")
        if r:
            r = r if os.path.isabs(r) else os.path.join(base, r)
            if not os.path.exists(r):
                sys.exit(f"ERRO: não achei a voz base '{r}' da voz {vk}. Envie o arquivo junto com o roteiro.")
            refs[vk] = (r, md5_arquivo(r))
        else:
            refs[vk] = (None, "padrao")

    voz = Voz(simular=a.simular)
    falas = [s for s in segs if s[0] != "PAUSE"]
    total_pal = sum(len(palavras(s[1])) for s in falas)
    print(f"{len(falas)} trechos, {total_pal} palavras (~{total_pal / 2.5 / 60:.1f} min de fala)")

    indice, feitos, t0, pal_feitas = [], 0, time.time(), 0
    for i, s in enumerate(segs):
        if s[0] == "PAUSE":
            indice.append(dict(i=i, pausa=float(s[1])))
            continue
        vk, texto = s[0], s[1]
        if vk not in vozes:
            sys.exit(f"ERRO: a voz '{vk}' do trecho {i} não está em 'vozes'.")
        p = dict(padrao, **{k: vozes[vk][k] for k in PADRAO if k in vozes[vk]}, **(s[2] if len(s) > 2 else {}))
        ref, ref_md5 = refs[vk]
        k = chave(texto, p, ref_md5) + ("_sim" if a.simular else "")
        wav_p, js_p = os.path.join(pasta_segs, f"cb_{k}.wav"), os.path.join(pasta_segs, f"cb_{k}.json")
        feitos += 1
        if os.path.exists(wav_p) and os.path.exists(js_p):
            x, ws, conf, novo = ler_wav(wav_p), json.load(open(js_p, encoding="utf-8")), None, False
        else:
            ts = time.time()
            x, ws, conf = gerar_trecho(voz, texto, ref, p, lingua, a.saida)
            salvar_wav(wav_p, x)
            json.dump(ws, open(js_p, "w", encoding="utf-8"), ensure_ascii=False)
            novo = True
            pal_feitas += len(ws)
        d = len(x) / SR
        info = f"[{feitos}/{len(falas)}] {vk} {d:4.1f} s"
        if novo:
            gasto = time.time() - t0
            faltam = total_pal - sum(len(palavras(z[1])) for z in falas[:feitos])
            eta = gasto / max(pal_feitas, 1) * faltam
            info += f"  gerado em {time.time() - ts:.0f} s, confiança {conf:.2f}, falta ~{eta / 60:.0f} min"
        else:
            info += "  (cache)"
        print(info + f"  {texto[:50]!r}", flush=True)
        indice.append(dict(i=i, voz=vk, texto=texto, chave=k, params=p, dur=round(d, 3)))

    # junta tudo para ouvir (o pipeline do vídeo usa os trechos separados)
    partes, palavras_tot, t, ant_fala = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD, False
    for e in indice:
        if "pausa" in e:
            partes.append(np.zeros(int(e["pausa"] * SR), np.float32)); t += e["pausa"]; ant_fala = False
            continue
        if ant_fala:
            partes.append(np.zeros(int(respiro * SR), np.float32)); t += respiro
        x = ler_wav(os.path.join(pasta_segs, f"cb_{e['chave']}.wav"))
        for w0, w1, w in json.load(open(os.path.join(pasta_segs, f"cb_{e['chave']}.json"), encoding="utf-8")):
            palavras_tot.append([round(t + w0, 3), round(t + w1, 3), w, e["voz"]])
        e["inicio"] = round(t, 3)
        partes.append(x); t += len(x) / SR; ant_fala = True
    partes.append(np.zeros(int(TAIL * SR), np.float32))
    tudo = np.concatenate(partes)
    tudo = tudo / (np.abs(tudo).max() + 1e-9) * 0.89                     # pico em -1 dB
    salvar_wav(os.path.join(a.saida, "narracao_completa.wav"), tudo)
    json.dump(indice, open(os.path.join(a.saida, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(palavras_tot, open(os.path.join(a.saida, "palavras_completa.json"), "w", encoding="utf-8"), ensure_ascii=False)
    dur = len(tudo) / SR
    print(f"\nPRONTO: narração de {dur:.1f} s ({total_pal / dur * 60:.0f} palavras/min) em {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
