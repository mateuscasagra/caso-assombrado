# -*- coding: utf-8 -*-
"""SOM do episódio (quem escreve: o agente sonoplasta). Longo "Algo estava atacando os animais do meu avô" (Chupa-Cabra, 2026-12-05).

SONS = {cena: dict(sfx=[...], music_off=True, triste=True)}   (cena = a mesma chave de falas.FALAS)
  "nome@0.3"            0,3 s depois do começo da cena
  "nome@w:palavra+0.2"  0,2 s depois da palavra (a palavra precisa existir na fala daquela cena)
  "nome@w:a~w:b"        efeito contínuo da palavra a até a palavra b (passos, batidas, chuva...)
  "nome@end-0.9"        0,9 s antes do fim da cena
  music_off=True        corta a música (silêncio dramático, antes e durante o susto)
  triste=True           troca a trilha de suspense pela triste (piano) nesta cena
Mixagem (teto rígido, o motor aplica): efeitos 6,5 dB abaixo da voz e abaixados enquanto alguém fala; música ~20 dB abaixo.

Extras deste episódio (sem mexer no motor.py):
  MUSICA_CORTE  corte de música DENTRO da cena (de uma deixa até outra), para o silêncio cair no ponto exato
  FILTRO_FONE   voz que sai com filtro de telefone (cena 20: o filho ao telefone)
  Os dois são aplicados por um invólucro do motor.build_audio no fim deste arquivo (só mexe no áudio).
Efeitos novos (todos sintetizados aqui, sem chiado contínuo de fundo: tudo é pulsado, tonal ou pontual):
  arranhao cacarejo trinco pa cabras chinelo succao chiado rosnado latidos latidos_tel choro pingo tec tum porta_treme
  arranha_porta tiro galo passaros chaleira brasas fungada couro cartuchos parafuso ofega respiracao lanterna vush cinza
  ronco rangido raspa toque telha
OBS: o motor._bp devolve zero com certos parâmetros, por isso os efeitos daqui usam _fbp (FFT).
"""
import os
import wave

import motor
from motor import np, SR, noise, _bp, _env, _norm  # noqa: F401  (para sintetizar efeitos novos)

SONS = {
    # gancho: arranhão agudo no vidro já no quadro 1, grilos, pulso grave no "janela", segundo arranhão no "arranhou"
    0: dict(sfx=["arranhao@0.15", "crickets@0.0~end", "boom@w:janela", "arranhao@w:arranhou+0.1"]),
    # 1ª noite: arranhão que volta devagar, lençol, galinhas longe, porta, passos do Vô, arranhão perto e alto, trinco, grito, testa
    1: dict(sfx=["arranhao@w:veio+0.1", "farfalha@w:lençol-0.1",
                 "cacarejo@w:galinhas", "creak@w:abriu", "click@w:lanterna+0.35", "clac@w:espingarda+0.3",
                 "steps@w:correu~w:sozinho", "cacarejo@w:gritando",
                 "arranhao@w:voltou", "arranhao@w:forte+0.3", "heartbeat@w:Ela~w:Comigo",
                 "trinco@w:girar~w:gritei", "grito@w:gritei+0.15",
                 "steps@w:entrou-0.8~w:entrou+0.3", "gotas@w:testa+0.1", "sting@w:testa+0.2"]),
    # manhã: vento leve, passos até a cerca, respiração úmida na cana, a cana se mexendo, os cães rosnando fora de quadro
    2: dict(sfx=["sting@w:sangue+0.5", "steps@w:fui+0.3~w:encostada", "wind@w:buscar~w:vento+0.6",
                 "respiracao@w:baixinho~w:passo", "mato@w:mexeu", "rosnado@w:passo+0.5~w:Sai"]),
    # pá na terra, passos até a janela, riscos na madeira, banheiro (boom de fim de capítulo)
    3: dict(sfx=["pa@0.2~w:Depois", "steps@w:Depois+0.2~w:branco", "arranhao@w:riscos+0.1",
                 "crickets@w:seguinte~end", "boom@w:banheiro+0.2"]),
    # 2ª noite: Vô roncando, chave, chinelos na terra, cabras que berram e cortam de uma vez (silêncio total depois)
    4: dict(sfx=["crickets@0.0~w:vigésimo", "ronco@w:roncava~w:colo+0.3", "macaneta@w:destranquei",
                 "lock@w:destranquei+0.5", "chinelo@w:saí+0.2~w:pararam", "cabras@w:décimo+0.6~w:pararam"]),
    # curral: coração, sucção úmida sob a voz, chiado + sting quando ela vira
    5: dict(sfx=["heartbeat@w:Tinha~w:tremeu", "succao@w:barulho+0.3~w:tremeu", "chiado@w:virou", "sting@w:virou+0.25"]),
    # corrida: ofegante, passos, pulo da cerca, lanterna caindo, porta batendo, "TUM" do outro lado
    6: dict(sfx=["ofega@0.0~w:apareceu", "steps@0.0~w:apareceu", "hit@w:pular+0.2", "lanterna@w:caiu",
                 "heartbeat@w:caiu+0.5~end", "bate@w:bateu", "lock@w:bateu+0.25", "tum@w:junto", "porta_treme@w:junto+0.1"]),
    # manhã: galo longe, vento, cartuchos; silêncio antes do "Por nada" e boom depois
    7: dict(sfx=["galo@0.3", "wind@0.0~w:Mas", "creak@w:Foi+0.5", "cartuchos@w:caixa+0.5", "boom@w:nada+0.4"]),
    # tocaia: latidos em camadas, grilos, clique da lanterna, pegada fresca, coração baixo
    8: dict(sfx=["latidos@0.0~end", "crickets@0.0~end", "click@w:acendi+0.8", "sting@w:Fresca+0.4",
                 "heartbeat@w:Ela~end", "click@w:luz+0.3"], ),
    # cães calam juntos, choro baixinho, rangido do cocho, pingo seco no silêncio; música cortada na cena toda
    9: dict(sfx=["latidos@0.0~w:pararam", "choro@w:Todos+0.3~w:rangeu", "rangido@w:rangeu", "rangido@w:balançando",
                 "pingo@w:pingou+0.15"], music_off=True),
    # telhado: chiado e telha, lanterna, olhos vermelhos, rosnado baixo no "pra mim", gatilho
    10: dict(sfx=["chiado@w:chiado+0.1", "telha@w:telhado+0.2", "click@w:apontou+0.4", "sting@w:vermelhos",
                  "rosnado@w:Olhando~w:mirou", "clac@w:gatilho+0.3", "heartbeat@w:mirou~w:falou"]),
    # corrida pra porta, tranca, o pulo do telhado, arranhões com força
    11: dict(sfx=["steps@0.0~w:trancou", "lock@w:trancou+0.1", "hit@w:pulou+0.2", "rosnado@w:pulou+0.5~w:arranhar",
                  "arranha_porta@w:arranhar~end", "tum@w:força"]),
    # arranhões ritmados que cortam seco no "vô?"
    12: dict(sfx=["arranha_porta@0.0~w:vô+0.2"]),
    # a porta cedendo por baixo de todas as falas, parafuso, relógio
    13: dict(sfx=["arranha_porta@0.0~end", "tum@w:pulou+0.1", "sting@w:furinhos+0.4", "boom@w:lugar+0.5",
                  "parafuso@w:quicou", "tick@w:dia~end"]),
    # arranhão para, telha no tec-tec, cinza, fósforo, vush da chama, grito de chaleira sob a voz
    14: dict(sfx=["batida_telhado@w:batidas~w:telhado+0.4", "cinza@w:cinza+0.1", "fosforo@w:riscou+0.1", "vush@w:riscou+0.55",
                  "chaleira@w:gritou+0.15"]),
    # brasas estalando, silêncio, rangido longo da porta, boom no "dentro de casa"
    15: dict(sfx=["brasas@0.0~w:Silêncio+0.3", "sopro@w:soltou+0.2", "rangido@w:abriu~w:Sozinha",
                  "wind@w:janela~w:volta", "boom@w:casa+0.2"]),
    # unhas no assoalho, chiado crescendo, raspar no forro, coração alto, cartuchos, fungada; sem música
    16: dict(sfx=["unha_lenta@w:corredor+0.05~w:chiado", "chiado@w:chiado~w:Faltavam", "raspa@w:forro",
                  "heartbeat@w:Faltavam~end", "cartuchos@w:cartuchos+0.2", "tec@w:passou~w:quarto+0.5",
                  "creak@w:ranger-0.2", "fungada@w:fungando-0.1", "sting@w:voltou+0.1"], music_off=True),
    # silêncio quase total: respiração úmida, couro do sofá, passos que param, dentes de agulha
    17: dict(sfx=["tec@0.0~w:pararam", "respiracao@w:senti~end", "couro@w:encosto+0.1",
                  "heartbeat@w:senti~end", "sting@w:agulha+0.2", "chiado@w:Descendo"], music_off=True),
    # Vô firme, silêncio, disparo seco e grave depois da voz; 1,4 s de silêncio
    18: dict(sfx=["couro@w:levantou", "clac@w:encostou+0.1", "heartbeat@w:Fecha~w:ouvi", "tiro@end-1.45"], music_off=True),
    # galo, passarinhos, porta balançando, vento na cana; trilha triste
    19: dict(sfx=["galo@0.0", "passaros@0.3~end", "creak@w:balançando-0.6", "wind@w:canavial~end",
                  "mato@w:canavial+0.5"], triste=True),
    # celular vibrando, atende, filho com filtro de telefone, arranhão fino no silêncio, latidos que cortam, coração, pano
    20: dict(sfx=["vibe@w:tocou+0.3", "toque@w:Pai-0.15", "arranhao@w:atrás-0.55", "latidos_tel@w:atrás~w:parado",
                  "heartbeat@w:abri~end", "farfalha@w:pano+0.3"], music_off=True),
    # arranhão no vidro uma última vez, corte de tudo
    21: dict(sfx=["arranhao@end-0.55"], music_off=True),
}

# música cortada dentro da cena: {cena: [(de, até), ...]}
MUSICA_CORTE = {
    1: [("w:sozinho", "end")],              # "Música cortada no 'Sozinho'"
    3: [("w:exagero", "w:seguinte")],       # silêncio antes de "Na noite seguinte"
    4: [("w:pararam-0.15", "end")],         # silêncio total depois do "pararam"
    5: [("w:tremeu", "end")],               # silêncio de 0,6 s antes do "E ela parou"
    7: [("w:vier", "end")],                 # silêncio antes do "Por nada"
    10: [("w:falou", "end")],               # silêncio antes do "Entra"
    12: [("w:vô+0.2", "end")],              # corte seco no "vô?"
    13: [("w:Quem", "w:dia-0.3")],          # corta no "Quem atira, ela leva" e volta baixa no relógio
    14: [("w:Silêncio", "w:ouvi+0.6")],     # o silêncio depois do arranhão
    15: [("w:Silêncio", "end")],            # depois das brasas, silêncio total
}

# filtro de telefone: {voz: cenas}
FILTRO_FONE = {"F": {20}}


# ------------------------------------------------------------------ utilidades
def _fbp(x, lo, hi):
    """passa-faixa por FFT com bordas suaves (lo=0 vira passa-baixa)"""
    x = np.asarray(x, np.float32)
    if len(x) < 4:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo > 0:
        m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)


def _t(dur):
    return np.arange(int(max(dur, 0.05) * SR)) / SR


def _cola(out, sig, s):
    i = int(s * SR)
    e = min(len(out), i + len(sig))
    if e > i >= 0:
        out[i:e] += sig[: e - i]


def _out(dur):
    return np.zeros(int(max(dur, 0.2) * SR), np.float32)


def _arco(m):
    return np.sin(np.linspace(0, np.pi, m)).astype(np.float32)


def _fim(x, ms=25):
    k = min(len(x), int(ms / 1000 * SR))
    if k > 1:
        x[-k:] *= np.linspace(1, 0, k, dtype=np.float32)
    return x


# ------------------------------------------------------------------ efeitos novos
def s_arranhao(dur=0.9):
    """unha arranhando o vidro: três riscos agudos de cima pra baixo (seco, sem chiado contínuo)"""
    n = min(max(dur, 0.4), 1.1)
    out = _out(n)
    for k, s in enumerate((0.0, 0.3, 0.6)):
        m = int(0.26 * SR)
        if s + 0.26 > n:
            break
        tt = np.arange(m) / SR
        x = _fbp(noise(m, 200 + k), 2500, 8500) * _arco(m) ** 1.4 * (0.65 + 0.35 * np.sin(2 * np.pi * 75 * tt))
        x += np.sin(2 * np.pi * np.cumsum(3600 - 1500 * tt / 0.26) / SR) * _arco(m) * 0.25
        _cola(out, x.astype(np.float32) * (1 - 0.15 * k), s)
    return _norm(_fim(out))


def s_cacarejo(dur=3.5):
    """galinhas desesperadas LÁ LONGE (abafado): rajadas de cacarejo"""
    n = min(max(dur, 1.0), 4.0)
    out = _out(n)
    rng = np.random.default_rng(210)
    s = 0.0
    while s < n - 0.15:
        m = int(rng.uniform(0.09, 0.15) * SR)
        tt = np.arange(m) / SR
        f0 = rng.uniform(560, 760)
        ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.35 * np.exp(-tt * 20)) + 25 * np.sin(2 * np.pi * 40 * tt)) / SR
        x = sum(np.sin(k * ph) / k for k in (1, 2, 3, 4)) * np.exp(-tt * 14) * np.minimum(tt / 0.005, 1)
        _cola(out, x.astype(np.float32) * rng.uniform(0.5, 1.0), s)
        s += rng.uniform(0.12, 0.26)
    out *= (0.6 + 0.4 * np.sin(2 * np.pi * 0.9 * _t(n)[: len(out)])).astype(np.float32)
    return _norm(_fim(_fbp(out, 350, 2200)))


def s_trinco(dur=2.0):
    """trinco de ferro da janela girando aos trancos"""
    n = max(dur, 0.8)
    out = _out(n)
    rng = np.random.default_rng(220)
    s = 0.0
    while s < n - 0.2:
        m = int(0.14 * SR)
        tt = np.arange(m) / SR
        x = (np.sin(2 * np.pi * 1050 * tt) * np.exp(-tt * 70) * 0.5 + _fbp(noise(m, int(s * 100) + 3), 900, 4500) * np.exp(-tt * 90)
             + np.sin(2 * np.pi * 160 * tt) * np.exp(-tt * 50) * 0.5)
        _cola(out, x.astype(np.float32) * rng.uniform(0.6, 1.0), s)
        s += rng.choice([0.22, 0.34, 0.55, 0.8])
    return _norm(_fim(out))


def s_pa(dur=3.0):
    """pá cavando terra: raspada + terra caindo"""
    n = max(dur, 1.0)
    out = _out(n)
    s = 0.0
    k = 0
    while s < n - 0.5:
        m = int(0.28 * SR)
        sc = _fbp(noise(m, 230 + k), 500, 3500) * _arco(m) ** 2
        _cola(out, sc.astype(np.float32) * 0.8, s)
        m2 = int(0.35 * SR)
        tt = np.arange(m2) / SR
        th = (_fbp(noise(m2, 240 + k), 80, 700) * np.exp(-tt * 14) + np.sin(2 * np.pi * 80 * tt) * np.exp(-tt * 20) * 0.5)
        _cola(out, th.astype(np.float32), s + 0.5)
        s += 1.15
        k += 1
    return _norm(_fim(out))


def s_cabras(dur=4.0):
    """cabras berrando no curral, cada vez mais alto (corta de uma vez)"""
    n = max(dur, 1.5)
    out = _out(n)
    rng = np.random.default_rng(250)
    for voz in range(3):
        s = voz * 0.23
        while s < n - 0.4:
            m = int(rng.uniform(0.55, 0.85) * SR)
            tt = np.arange(m) / SR
            f = (360 + 70 * voz + rng.uniform(-30, 40)) * (1 + 0.12 * np.sin(np.pi * tt / (m / SR))) + 14 * np.sin(2 * np.pi * 26 * tt)
            ph = 2 * np.pi * np.cumsum(f) / SR
            x = sum(np.sin(k * ph) / k ** 0.7 for k in range(1, 9))
            x = _fbp(x.astype(np.float32), 280, 3200) * _arco(m) ** 0.6
            _cola(out, x.astype(np.float32), s)
            s += rng.uniform(0.7, 1.1)
    out *= (0.3 + 0.7 * np.linspace(0, 1, len(out)) ** 1.3).astype(np.float32)
    return _norm(out)


def s_chinelo(dur=3.0):
    """chinelo arrastando na terra, passo lento e cuidadoso"""
    n = max(dur, 0.8)
    out = _out(n)
    s, k = 0.0, 0
    while s < n - 0.2:
        m = int(0.18 * SR)
        tt = np.arange(m) / SR
        x = (_fbp(noise(m, 260 + k), 300, 2400) * np.exp(-tt * 38) + np.sin(2 * np.pi * 95 * tt) * np.exp(-tt * 40) * 0.5
             + _fbp(noise(m, 280 + k), 1500, 5000) * _arco(m) * 0.12)
        _cola(out, x.astype(np.float32) * (1 if k % 2 == 0 else 0.8), s)
        s += 0.55 + 0.05 * (k % 3)
        k += 1
    return _norm(_fim(out))


def s_succao(dur=4.0):
    """sucção úmida e ritmada (canudo no fim do copo), pulsada"""
    n = min(max(dur, 1.0), 12.0)
    out = _out(n)
    s, k = 0.0, 0
    while s < n - 0.3:
        m = int(0.24 * SR)
        tt = np.arange(m) / SR
        x = _fbp(noise(m, 300 + k), 200 + 150 * (k % 2), 1500) * _arco(m) ** 1.5
        x += np.sin(2 * np.pi * np.cumsum(520 - 330 * tt / 0.24) / SR) * _arco(m) ** 2 * 0.25
        x += _fbp(noise(m, 330 + k), 1500, 4500) * np.exp(-tt * 60) * 0.3
        _cola(out, x.astype(np.float32), s)
        s += 0.42
        k += 1
    return _norm(_fim(out))


def s_chiado(dur=1.6):
    """chiado da criatura: ar sibilante com um grave rouco por baixo (cresce até o fim)"""
    n = min(max(dur, 0.6), 2.4)
    t = _t(n)
    sw = (0.25 + 0.75 * (t / t[-1]) ** 1.3) * (0.75 + 0.25 * np.sin(2 * np.pi * 5.5 * t))
    x = _fbp(noise(len(t), 400), 2200, 9000) * sw * 0.6
    x += (np.sign(np.sin(2 * np.pi * np.cumsum(85 + 8 * np.sin(2 * np.pi * 3 * t)) / SR)) * 0.25 * sw)
    x = _fbp(x.astype(np.float32), 70, 9000)
    x *= np.minimum(t / 0.12, 1).astype(np.float32)
    return _norm(_fim(x, 50))


def s_rosnado(dur=3.0):
    """rosnado baixo (pulsado, grave)"""
    n = min(max(dur, 0.8), 6.0)
    t = _t(n)
    f = 78 + 9 * np.sin(2 * np.pi * 0.7 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 7)) * (0.55 + 0.45 * np.sin(2 * np.pi * 27 * t))
    x += _fbp(noise(len(t), 410), 150, 600) * 0.5
    x = _fbp(x.astype(np.float32), 60, 1000) * (0.5 + 0.5 * np.sin(np.pi * np.clip(t / t[-1], 0, 1)) ** 0.5).astype(np.float32)
    x *= np.minimum(t / 0.2, 1).astype(np.float32)
    return _norm(_fim(x, 60))


def _latido(seed, f0):
    rng = np.random.default_rng(seed)
    m = int(rng.uniform(0.15, 0.22) * SR)
    tt = np.arange(m) / SR
    ph = 2 * np.pi * np.cumsum(f0 * (1.3 - 0.9 * tt / (m / SR))) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 7))
    x = x * np.exp(-tt * 14) * np.minimum(tt / 0.006, 1)
    x += _fbp(noise(m, seed + 1), 600, 2500) * np.exp(-tt * 25) * 0.6
    return _fbp(x.astype(np.float32), 250, 3500)


def s_latidos(dur=4.0):
    """três cachorros latindo em camadas, em ritmos diferentes"""
    n = min(max(dur, 1.0), 40.0)
    out = _out(n)
    rng = np.random.default_rng(430)
    for voz, f0 in enumerate((300, 380, 460)):
        s = voz * 0.31
        k = 0
        while s < n - 0.25:
            _cola(out, _latido(430 + voz * 97 + k, f0) * rng.uniform(0.6, 1.0), s)
            s += rng.choice([0.38, 0.45, 0.5, 0.9, 1.2])
            k += 1
    return _norm(_fim(out))


def s_latidos_tel(dur=3.0):
    """os cachorros da fazenda ouvidos pelo telefone (abafados)"""
    return _norm(_fbp(s_latidos(dur), 350, 2600))


def s_choro(dur=3.0):
    """choro baixinho de cachorro (ganidos curtos)"""
    n = min(max(dur, 1.0), 4.0)
    out = _out(n)
    for k, s in enumerate((0.0, 0.95, 1.9, 2.6)):
        m = int((0.55 - 0.05 * k) * SR)
        if s + m / SR > n:
            break
        tt = np.arange(m) / SR
        f = 650 + 330 * np.sin(np.pi * tt / (m / SR)) + 18 * np.sin(2 * np.pi * 7 * tt)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * _arco(m)
        _cola(out, x.astype(np.float32) * (1 - 0.2 * k), s)
    return _norm(_fim(out))


def s_pingo(dur=0.4):
    """gota grossa de baba, seca e alta"""
    m = int(0.45 * SR)
    tt = np.arange(m) / SR
    x = np.sin(2 * np.pi * np.cumsum(1700 - 900 * np.minimum(tt / 0.05, 1)) / SR) * np.exp(-tt * 35)
    x += _fbp(noise(m, 440), 1000, 5000) * np.exp(-tt * 200) * 0.5
    out = np.zeros(m, np.float32)
    _cola(out, x.astype(np.float32), 0.0)
    _cola(out, x.astype(np.float32) * 0.15, 0.09)
    return _norm(out)


def s_tec(dur=3.0):
    """unhas compridas no assoalho: tec... tec... (seco, ritmado)"""
    n = max(dur, 0.6)
    out = _out(n)
    s, k = 0.0, 0
    while s < n - 0.1:
        m = int(0.05 * SR)
        tt = np.arange(m) / SR
        x = (_fbp(noise(m, 450 + k), 2000, 7000) * np.exp(-tt * 140) + np.sin(2 * np.pi * 1300 * tt) * np.exp(-tt * 100) * 0.5)
        _cola(out, x.astype(np.float32), s)
        _cola(out, x.astype(np.float32) * 0.45, s + 0.07)
        s += 0.62 + 0.08 * (k % 2)
        k += 1
    return _norm(_fim(out))


def s_tum(dur=0.6):
    """TUM de corpo batendo na madeira, do outro lado da porta"""
    m = int(0.7 * SR)
    tt = np.arange(m) / SR
    x = np.sin(2 * np.pi * np.cumsum(90 - 40 * np.minimum(tt / 0.2, 1)) / SR) * np.exp(-tt * 9)
    x += _fbp(noise(m, 460), 100, 1000) * np.exp(-tt * 28) * 0.7
    x += _fbp(noise(m, 461), 1500, 4000) * np.exp(-tt * 120) * 0.2
    return _norm(np.tanh(x.astype(np.float32) * 1.3))


def s_porta_treme(dur=1.2):
    """porta de madeira tremendo: tranca e dobradiças chocalhando"""
    n = 1.0
    out = _out(n)
    rng = np.random.default_rng(470)
    for k in range(14):
        s = rng.uniform(0, 0.8)
        m = int(0.07 * SR)
        tt = np.arange(m) / SR
        x = (np.sin(2 * np.pi * rng.uniform(1500, 3200) * tt) * np.exp(-tt * 70) * 0.5
             + _fbp(noise(m, 470 + k), 200, 1200) * np.exp(-tt * 60))
        _cola(out, x.astype(np.float32) * (1 - s / 1.2), s)
    return _norm(_fim(out))


def s_arranha_porta(dur=6.0):
    """unhas na madeira da porta e pancadas de corpo: sobe nos intervalos das falas (o motor abaixa sob a voz)"""
    n = min(max(dur, 1.0), 70.0)
    out = _out(n)
    rng = np.random.default_rng(480)
    s, k = 0.2, 0
    while s < n - 0.5:
        m = int(rng.uniform(0.3, 0.5) * SR)
        tt = np.arange(m) / SR
        x = _fbp(noise(m, 480 + k), 350 + 400 * (k % 3), 3200) * _arco(m) ** 1.2 * (0.6 + 0.4 * np.sin(2 * np.pi * 55 * tt))
        _cola(out, x.astype(np.float32), s)
        if k % 3 == 2:
            _cola(out, s_tum() * 0.9, s + 0.55)
        s += rng.uniform(0.9, 1.7)
        k += 1
    return _norm(_fim(out))


def s_tiro(dur=1.5):
    """disparo de espingarda: estampido seco, corpo grave e eco curto"""
    m = int(1.4 * SR)
    tt = np.arange(m) / SR
    x = _fbp(noise(m, 490), 150, 7000) * np.exp(-tt * 45)
    x += np.sin(2 * np.pi * np.cumsum(70 - 35 * np.minimum(tt / 0.3, 1)) / SR) * np.exp(-tt * 7) * 1.1
    x += _fbp(noise(m, 491), 70, 800) * np.exp(-tt * 5) * 0.35
    x[: int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    return _norm(np.tanh(x.astype(np.float32) * 1.4))


def s_galo(dur=2.2):
    """galo cantando distante: có-ca-ri-cóóó"""
    out = _out(2.2)
    segs = ((0.0, 0.22, 520, 780), (0.28, 0.2, 720, 640), (0.52, 0.22, 650, 930), (0.8, 1.2, 960, 560))
    for s, d, f0, f1 in segs:
        m = int(d * SR)
        tt = np.arange(m) / SR
        f = f0 + (f1 - f0) * (tt / d) + (18 * np.sin(2 * np.pi * 9 * tt) if d > 1 else 0)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(k * ph) / k for k in range(1, 8)) * _arco(m) ** 0.5 * np.minimum(tt / 0.01, 1)
        _cola(out, x.astype(np.float32), s)
    return _norm(_fim(_fbp(out, 350, 3200)))


def s_passaros(dur=4.0):
    """passarinhos de manhã (o motor sintetiza; só limita a duração)"""
    return _norm(motor.s_birds(min(max(dur, 1.0), 40.0)))


def s_chaleira(dur=0.9):
    """grito agudo, fino, de chaleira fervendo (curto)"""
    m = int(0.95 * SR)
    tt = np.arange(m) / SR
    f = 1700 + 900 * np.minimum(tt / 0.3, 1) + 40 * np.sin(2 * np.pi * 11 * tt)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * np.minimum(tt / 0.04, 1) * np.minimum((0.95 - tt) / 0.08, 1)
    return _norm(x.astype(np.float32))


def s_brasas(dur=3.0):
    """estalos esparsos de brasa (cada vez menos)"""
    n = min(max(dur, 1.0), 8.0)
    out = _out(n)
    rng = np.random.default_rng(500)
    for k in range(int(n * 7)):
        s = rng.uniform(0, n - 0.1) ** 1.0
        m = int(rng.uniform(0.01, 0.03) * SR)
        tt = np.arange(m) / SR
        x = _fbp(noise(m, 500 + k), 800, 6000) * np.exp(-tt * rng.uniform(150, 400))
        _cola(out, x.astype(np.float32) * rng.uniform(0.3, 1.0) * (1 - s / n), s)
    return _norm(_fim(out))


def s_fungada(dur=1.3):
    """a criatura fungando: duas puxadas de ar úmidas e uma longa"""
    out = _out(1.4)
    for s, d, g in ((0.0, 0.25, 0.8), (0.32, 0.25, 0.9), (0.65, 0.65, 1.0)):
        m = int(d * SR)
        x = _fbp(noise(m, 510 + int(s * 10)), 400, 3200) * _arco(m) ** 0.8
        x += _fbp(noise(m, 520 + int(s * 10)), 1500, 5000) * _arco(m) * 0.2 * (0.5 + 0.5 * np.sin(2 * np.pi * 30 * np.arange(m) / SR))
        _cola(out, x.astype(np.float32) * g, s)
    return _norm(_fim(out))


def s_couro(dur=0.8):
    """couro do sofá rangendo sob um peso"""
    m = int(0.75 * SR)
    tt = np.arange(m) / SR
    f = 150 + 90 * tt / 0.75 + 20 * np.sin(2 * np.pi * 17 * tt)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * tt))
    x = _fbp(x.astype(np.float32), 200, 1500) * _arco(m) ** 1.2
    x += _fbp(noise(m, 530), 1200, 4000) * _arco(m) * 0.12
    return _norm(_fim(x))


def s_cartuchos(dur=0.6):
    """cartuchos de latão batendo uns nos outros"""
    out = _out(0.6)
    for k, s in enumerate((0.0, 0.07, 0.15, 0.2, 0.33)):
        m = int(0.12 * SR)
        tt = np.arange(m) / SR
        x = (np.sin(2 * np.pi * 2300 * tt) + 0.6 * np.sin(2 * np.pi * 3700 * tt)) * np.exp(-tt * 55)
        x += _fbp(noise(m, 540 + k), 2500, 7000) * np.exp(-tt * 150) * 0.5
        _cola(out, x.astype(np.float32) * (1 - 0.12 * k), s)
    return _norm(out)


def s_parafuso(dur=1.2):
    """parafuso de metal quicando no assoalho"""
    out = _out(1.3)
    s, g, gap = 0.0, 1.0, 0.3
    while gap > 0.025:
        m = int(0.25 * SR)
        tt = np.arange(m) / SR
        x = (np.sin(2 * np.pi * 3900 * tt) + 0.5 * np.sin(2 * np.pi * 5600 * tt)) * np.exp(-tt * 45)
        x += _fbp(noise(m, 550 + int(s * 100)), 800, 4000) * np.exp(-tt * 200) * 0.5
        _cola(out, x.astype(np.float32) * g, s)
        s += gap
        gap *= 0.62
        g *= 0.78
    return _norm(out)


def _fole(n, ciclo, lo_in, hi_in, lo_ex, hi_ex, seed, umido=0.0):
    out = _out(n)
    s, k = 0.0, 0
    while s < n - 0.2:
        mi, me = int(ciclo * 0.38 * SR), int(ciclo * 0.5 * SR)
        _cola(out, (_fbp(noise(mi, seed + k), lo_in, hi_in) * _arco(mi) ** 1.3).astype(np.float32) * 0.8, s)
        e = _fbp(noise(me, seed + 50 + k), lo_ex, hi_ex) * _arco(me)
        if umido:
            e += _fbp(noise(me, seed + 90 + k), 1200, 5000) * (np.random.default_rng(seed + k).random(me) > 0.997) * 12 * umido
        _cola(out, e.astype(np.float32), s + ciclo * 0.42)
        s += ciclo
        k += 1
    return _norm(_fim(out))


def s_ofega(dur=4.0):
    """respiração ofegante de quem corre (ciclos curtos)"""
    return _fole(min(max(dur, 1.0), 12.0), 0.7, 700, 3500, 400, 2600, 560)


def s_respiracao(dur=6.0):
    """respiração lenta, úmida e grave de algo grande bem perto (pulsada)"""
    n = min(max(dur, 2.0), 20.0)
    x = _fole(n, 2.3, 250, 1400, 150, 1100, 570, umido=1.0)
    t = _t(n)[: len(x)]
    x = x + (_fbp(noise(len(x), 580), 60, 260) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 2.3)) * 0.8).astype(np.float32)
    return _norm(x)


def s_lanterna(dur=1.0):
    """lanterna de metal quicando e rolando no chão de terra"""
    out = _out(1.2)
    s, g, gap = 0.0, 1.0, 0.24
    while gap > 0.03:
        m = int(0.2 * SR)
        tt = np.arange(m) / SR
        x = (np.sin(2 * np.pi * 480 * tt) + 0.5 * np.sin(2 * np.pi * 810 * tt)) * np.exp(-tt * 30)
        x += _fbp(noise(m, 590 + int(s * 100)), 300, 2500) * np.exp(-tt * 70) * 0.6
        _cola(out, x.astype(np.float32) * g, s)
        s += gap
        gap *= 0.68
        g *= 0.72
    return _norm(out)


def s_vush(dur=1.3):
    """chama de querosene subindo: VUSH"""
    m = int(1.4 * SR)
    tt = np.arange(m) / SR
    x = _fbp(noise(m, 600), 80, 1800) * np.minimum(tt / 0.07, 1) * np.exp(-tt * 2.6)
    x += np.sin(2 * np.pi * 65 * tt) * np.minimum(tt / 0.1, 1) * np.exp(-tt * 3) * 0.5
    return _norm(_fim(x.astype(np.float32), 60))


def s_cinza(dur=1.5):
    """cinza caindo da chaminé: toquinhos macios"""
    out = _out(1.5)
    rng = np.random.default_rng(610)
    for k in range(14):
        s = rng.uniform(0, 1.3)
        m = int(0.06 * SR)
        tt = np.arange(m) / SR
        _cola(out, (_fbp(noise(m, 610 + k), 200, 2200) * np.exp(-tt * 70) * rng.uniform(0.2, 1.0)).astype(np.float32), s)
    return _norm(_fim(out))


def s_ronco(dur=3.0):
    """o Vô roncando na poltrona (grave, ritmado)"""
    n = min(max(dur, 1.5), 12.0)
    out = _out(n)
    s, k = 0.0, 0
    while s < n - 0.6:
        m = int(1.0 * SR)
        tt = np.arange(m) / SR
        f = 58 + 10 * np.sin(np.pi * tt)
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * tt))
        x = _fbp(x.astype(np.float32), 50, 500) + _fbp(noise(m, 620 + k), 100, 900) * 0.5
        _cola(out, (x * _arco(m) ** 1.3).astype(np.float32), s)
        s += 2.6
        k += 1
    return _norm(_fim(out))


def s_rangido(dur=3.0):
    """rangido longo de madeira cedendo (cocho, porta)"""
    n = min(max(dur, 1.2), 3.6)
    t = _t(n)
    f = 95 + 45 * np.sin(np.pi * t / n) + 12 * np.sin(2 * np.pi * 3.1 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.55 + 0.45 * np.sin(2 * np.pi * 14 * t + 0.4 * np.sin(2 * np.pi * 2 * t)))
    x = _fbp(x.astype(np.float32), 90, 1100)
    x += _fbp(noise(len(t), 630), 800, 3000) * 0.08
    x *= (np.sin(np.pi * np.clip(t / n, 0, 1)) ** 0.8).astype(np.float32)
    return _norm(_fim(x))


def s_raspa(dur=1.5):
    """espinhos raspando no forro: arrasto seco e irregular"""
    n = min(max(dur, 0.8), 2.0)
    t = _t(n)
    x = _fbp(noise(len(t), 640), 700, 4500) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t + 3 * np.sin(2 * np.pi * 1.3 * t))) ** 2
    x *= _arco(len(t)) ** 0.8
    return _norm(_fim(x.astype(np.float32)))


def s_toque(dur=0.2):
    """o toque do dedo atendendo a ligação"""
    m = int(0.06 * SR)
    tt = np.arange(m) / SR
    return _norm((_fbp(noise(m, 650), 1200, 5000) * np.exp(-tt * 200)).astype(np.float32))


def s_telha(dur=3.0):
    """telha estalando e cedendo sob um peso (tec-tec, ritmo irregular)"""
    n = min(max(dur, 0.8), 6.0)
    out = _out(n)
    rng = np.random.default_rng(660)
    s = 0.0
    while s < n - 0.2:
        m = int(0.06 * SR)
        tt = np.arange(m) / SR
        x = (np.sin(2 * np.pi * rng.uniform(900, 1700) * tt) * np.exp(-tt * 90) * 0.5
             + _fbp(noise(m, int(s * 100) + 660), 900, 4500) * np.exp(-tt * 110))
        _cola(out, x.astype(np.float32) * rng.uniform(0.5, 1.0), s)
        s += rng.choice([0.28, 0.5, 0.7, 1.1])
    return _norm(_fim(out))


def s_batida_telhado(dur=3.0):
    """batidas leves e espaçadas no telhado (surdas, madeira/telha, sem ritmo certo)"""
    n = min(max(dur, 0.8), 8.0)
    out = _out(n)
    rng = np.random.default_rng(1405)
    s = 0.15
    while s < n - 0.3:
        m = int(0.18 * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(150, 210)
        x = (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 28)
             + _fbp(noise(m, int(s * 100) + 1405), 300, 1400) * np.exp(-tt * 55) * 0.6)
        _cola(out, x.astype(np.float32) * rng.uniform(0.6, 1.0), s)
        s += rng.choice([0.9, 1.3, 1.7])
    return _norm(_fim(out))


def s_unha_lenta(dur=6.0):
    """unha raspando devagar no assoalho: um arranhão curto por vez, cada vez mais forte e mais perto"""
    n = min(max(dur, 1.5), 12.0)
    out = _out(n)
    rng = np.random.default_rng(1605)
    s, k = 0.1, 0
    while s < n - 0.4:
        a = 0.2 + 0.8 * (s / n)
        m = int(rng.uniform(0.22, 0.34) * SR)
        tt = np.arange(m) / SR
        env = np.minimum(tt * 40, 1) * np.exp(-tt * 7)
        x = _fbp(noise(m, 1605 + k), 1500, 6000) * env * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * tt) ** 2)
        _cola(out, x.astype(np.float32) * a, s)
        s += max(0.55, 1.2 - 0.7 * (s / n)) + rng.uniform(0, 0.15)
        k += 1
    return _norm(_fim(out))


SFX_EXTRA = dict(batida_telhado=s_batida_telhado, unha_lenta=s_unha_lenta, arranhao=s_arranhao, cacarejo=s_cacarejo, trinco=s_trinco, pa=s_pa, cabras=s_cabras, chinelo=s_chinelo,
                 succao=s_succao, chiado=s_chiado, rosnado=s_rosnado, latidos=s_latidos, latidos_tel=s_latidos_tel,
                 choro=s_choro, pingo=s_pingo, tec=s_tec, tum=s_tum, porta_treme=s_porta_treme, arranha_porta=s_arranha_porta,
                 tiro=s_tiro, galo=s_galo, passaros=s_passaros, chaleira=s_chaleira, brasas=s_brasas, fungada=s_fungada,
                 couro=s_couro, cartuchos=s_cartuchos, parafuso=s_parafuso, ofega=s_ofega, respiracao=s_respiracao,
                 lanterna=s_lanterna, vush=s_vush, cinza=s_cinza, ronco=s_ronco, rangido=s_rangido, raspa=s_raspa,
                 toque=s_toque, telha=s_telha,
                 grito=lambda d=0.5: s_grito())


def s_grito():
    """o grito curto do Caio, seco e cortado"""
    x = motor.s_scream()[: int(0.5 * SR)].copy()
    x = _fbp(x, 250, 3000)
    return _norm(_fim(x, 15))


# ganhos calibrados para o pico de cada efeito ficar ~9-12 dB abaixo da fala (o teto do motor segura em -6,5 dB)
GAIN_EXTRA = dict(batida_telhado=0.07, unha_lenta=0.07, arranhao=0.1, cacarejo=0.042, trinco=0.084, pa=0.06, cabras=0.045, chinelo=0.072, succao=0.06, chiado=0.042,
                  rosnado=0.072, latidos=0.042, latidos_tel=0.042, choro=0.036, pingo=0.084, tec=0.084, tum=0.108,
                  porta_treme=0.06, arranha_porta=0.13, tiro=0.12, galo=0.03, passaros=0.03, chaleira=0.03, brasas=0.042,
                  fungada=0.06, couro=0.054, cartuchos=0.042, parafuso=0.048, ofega=0.048, respiracao=0.054, lanterna=0.054,
                  vush=0.06, cinza=0.042, ronco=0.042, rangido=0.072, raspa=0.048, toque=0.12, telha=0.06, grito=0.084,
                  # efeitos prontos do motor com ganho menor neste episódio
                  heartbeat=0.042, vibe=0.057, boom=0.042, sting=0.042, creak=0.048, click=0.06, clac=0.06, hit=0.06,
                  steps=0.072, lock=0.072, wind=0.042, crickets=0.03, farfalha=0.042, mato=0.048, macaneta=0.06, fosforo=0.06,
                  sopro=0.048, bate=0.08, gotas=0.06, tick=0.042)


# ------------------------------------------------------------------ invólucro do build_audio: filtro de telefone + cortes de música
def _fone(data):
    """voz de telefone: passa-faixa 300-3400 Hz, leve saturação, mesmo volume (RMS) da original"""
    x = _fbp(data, 320, 3300)
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.6)
    r0 = np.sqrt(np.mean(np.asarray(data, np.float64) ** 2)) + 1e-9
    return (x * r0 / (np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-9)).astype(np.float32)


def _abs(sh, deixa):
    return sh["start"] + (float(deixa) if isinstance(deixa, (int, float)) else motor.cue(sh, deixa))


_build_audio_motor = motor.build_audio


def _build_audio(total):
    originais = {}
    for sh in motor.SHOTS:
        if any(sh.get("cena") in cenas for cenas in FILTRO_FONE.values()):
            originais[sh["i"]] = sh["vo"]
            sh["vo"] = [(off, vk, _fone(d) if sh.get("cena") in FILTRO_FONE.get(vk, ()) else d) for off, vk, d in sh["vo"]]
    try:
        _build_audio_motor(total)
    finally:
        for sh in motor.SHOTS:
            if sh["i"] in originais:
                sh["vo"] = originais[sh["i"]]
    if not MUSICA_CORTE:
        return
    path = os.path.join(motor.BUILD, "music.wav")
    with wave.open(path) as w:
        p = w.getparams()
        m = np.frombuffer(w.readframes(p.nframes), np.int16).astype(np.float32)
    g = np.ones(len(m), np.float32)
    for sh in motor.SHOTS:
        for a, b in MUSICA_CORTE.get(sh.get("cena"), []):
            i, e = int(_abs(sh, a) * SR), int(_abs(sh, b) * SR)
            g[max(0, i):max(0, min(len(g), e))] = 0.0
    k = int(0.12 * SR)                                           # fade de 0,12 s nas bordas do corte
    g = np.convolve(g, np.ones(k, np.float32) / k, "same").astype(np.float32)
    with wave.open(path, "wb") as w:
        w.setparams(p)
        w.writeframes(np.clip(m * g, -32767, 32767).astype(np.int16).tobytes())


motor.build_audio = _build_audio

_checar_motor = motor.checar_deixas


def _checar_deixas():
    """as deixas do MUSICA_CORTE também aparecem como ATENÇÃO no --plan"""
    erros = _checar_motor()
    for sh in motor.SHOTS:
        for par in MUSICA_CORTE.get(sh.get("cena"), []):
            for d in par:
                try:
                    _abs(sh, d)
                except (ValueError, IndexError):
                    erros.append(f"cena {sh.get('cena')} (sons.py MUSICA_CORTE): a deixa '{d}' não existe")
    return erros


motor.checar_deixas = _checar_deixas
