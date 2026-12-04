# -*- coding: utf-8 -*-
"""NARRAÇÃO do episódio (quem escreve: o agente narrador). EXEMPLO do modelo: o começo do Short "O Outro".

MOTOR_VOZ: "elevenlabs" ou "edge" (um só por vídeo; veja automacao/cota_elevenlabs.py).
VOZES: uma chave por personagem. Cada voz tem as duas versões, e o motor usa a do MOTOR_VOZ:
  el=(voice_id, ajustes)               ElevenLabs (as vozes brasileiras aprovadas estão na seção 7 do guia)
  edge=(voz, velocidade, tom)          edge-tts. Narradora: ("pt-BR-FranciscaNeural", "+8%", "+4Hz") com tensa=True.
                                       Narrador: pt-BR-AntonioNeural. NUNCA ThalitaMultilingual (sotaque americano).
  tensa=True   passa pelo tense_voice (voz contida com eco de cômodo; só na edge-tts)
  tom=1.19     sobe o tom sem mudar a duração (voz de criança)
VEL_VOZ: acelera a voz sem mudar o tom (Short 1.10; longo 1.0).

FALAS: uma entrada por cena, na ordem do vídeo. 'cena' é a chave que liga com visual.py e sons.py (use o número da cena do
roteiro; o gancho é 0 e o cartão de título é "titulo").
  segs=[("N", "frase / frase"), ("PAUSE", 0.4), ("M", "...")]   '/' = respiro, **palavra** = ênfase (com pausa antes)
  hold=0.6              segura a cena depois da última fala (silêncio antes do susto)
  punch=["w:palavra"]   zoom de impacto na palavra
  title=True, dur=2.3   cartão de título (o texto do cartão fica em visual.TITULO)
  chapter=("CAPÍTULO UM", "A COZINHA")   etiqueta de capítulo no começo da cena (longos)
  end_fade=True         escurece no fim (última cena)
Marcações entre colchetes ([laughs], [whispers]) só funcionam no ElevenLabs: na edge-tts, escreva a risada por extenso ou tire.
Confira com: python ep.py --plan
"""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.45, similarity_boost=0.8, style=0.35)),   # Paulo Becker (narrador)
              edge=("pt-BR-AntonioNeural", "+0%", "-6Hz"), tensa=True),
    "M": dict(el=("qiPEUVsraZ9jPQZFYhfc", dict(stability=0.4, similarity_boost=0.8, style=0.4)),     # Angel (a mãe)
              edge=("pt-BR-FranciscaNeural", "+4%", "-4Hz")),
    "V": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.3, similarity_boost=0.8, style=0.55)),    # Weverton (Léo)
              edge=("pt-BR-AntonioNeural", "+8%", "+20Hz")),
    "O": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Weverton (o Outro)
              edge=("pt-BR-AntonioNeural", "+0%", "+20Hz")),
}
VEL_VOZ = 1.10

FALAS = [
    dict(cena=0, segs=[("N", "Você chega em casa duas horas mais cedo. / A professora faltou.")]),
    dict(cena=1, segs=[("N", "Você abre a porta devagar, pra fazer surpresa... / e da cozinha vem uma risada."),
                       ("PAUSE", 0.2), ("M", "[laughs] Hahaha!"), ("O", "[laughs] Hahaha!")]),
    dict(cena=2, segs=[("N", "A risada da sua mãe. / E a **sua**.")], hold=0.6, punch=["w:sua"]),
    dict(cena="titulo", title=True, dur=2.3),
    dict(cena=3, chapter=("CAPÍTULO UM", "A COZINHA"),
         segs=[("N", "Lá dentro, alguém conta pra sua mãe como foi o seu dia. / A prova de matemática. / A briga do Caio com a namorada.")]),
    dict(cena=4, segs=[("N", "A cadeira arrasta. / Passos vindo pro corredor. / E você corre.")]),
    dict(cena=5, hold=0.6, end_fade=True,
         segs=[("PAUSE", 0.8), ("N", "Se fosse você... / o que você faria?"), ("PAUSE", 0.6),
               ("N", "O resto da história tá no vídeo completo, lá no canal.")]),
]
