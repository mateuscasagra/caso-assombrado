# -*- coding: utf-8 -*-
"""NARRAÇÃO do episódio (quem escreve: o agente narrador). Short "Seu motorista chegou" (2026-12-05).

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
# Nesta rodada (nuvem) não há chave/cota do ElevenLabs para conferir: vídeo inteiro na edge-tts (gerada no render do Actions).
MOTOR_VOZ = "edge"

VOZES = {
    # Larissa, 19 anos: narradora em 1ª pessoa e também as falas diretas dela
    "N": dict(el=("hgTbkcw2ddnzYh66cwCI", dict(stability=0.35, similarity_boost=0.8, style=0.5)),    # Aninha
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    # o motorista do carro preto: baixo, calmo e lento demais
    "M": dict(el=("MuKUXM4fZKfBOoaVaYap", dict(stability=0.6, similarity_boost=0.8, style=0.2)),     # Thiago
              edge=("pt-BR-AntonioNeural", "-14%", "-16Hz")),
    # Seu Valdir, motorista idoso do Mobi branco, no telefone (filtro de telefone fica no sons.py/pós)
    "V": dict(el=("X3j2R63Qu4Gdv6dsU2hB", dict(stability=0.4, similarity_boost=0.8, style=0.45)),   # Moutella
              edge=("pt-BR-AntonioNeural", "-8%", "+6Hz")),
}
VEL_VOZ = 1.1

FALAS = [
    dict(cena=0, hold=0.3, punch=["w:chegou"],
         segs=[("N", "Eu já tô dentro do carro do aplicativo... / quando chega a notificação: / Seu motorista **chegou**.")]),
    dict(cena=1, hold=0.4,
         segs=[("N", "O meu carro é um Mobi branco, do Seu Valdir. / Esse aqui é preto."), ("PAUSE", 0.3),
               ("N", "E o motorista não tira o olho do retrovisor.")]),
    dict(cena=2, hold=0.5, punch=["w:Larissa"],
         segs=[("N", "Eu falo que errei de carro."), ("PAUSE", 0.6),
               ("M", "Põe o cinto..."), ("PAUSE", 0.5), ("M", "Larissa."), ("PAUSE", 0.4),
               ("N", "Eu não falei o meu nome.")]),
    dict(cena=3, hold=0.5,
         segs=[("N", "O celular toca. / É o Seu Valdir."), ("PAUSE", 0.2),
               ("V", "Moça, tô aqui na porta da festa. / Cadê você?"), ("PAUSE", 0.3),
               ("N", "Eu tô no carro... / você não tá vendo?")]),
    dict(cena=4, hold=0.4, punch=["w:saiu"],
         segs=[("N", "Eu olho pela janela."), ("PAUSE", 2.0),
               ("N", "A gente nunca saiu.")]),
    dict(cena=5,
         segs=[("N", "Eu bato no vidro. / Grito."), ("PAUSE", 0.3),
               ("N", "Ele olha pra dentro do carro... / e não me **vê**.")], hold=0.5),
    dict(cena=6, punch=["w:vai"],
         segs=[("PAUSE", 0.7), ("M", "Agora..."), ("PAUSE", 0.4), ("M", "a gente vai.")], hold=0.8),
    dict(cena=7, end_fade=True,
         segs=[("N", "Você confere a placa antes de entrar? / Segue o Caso Assombrado.")]),
]
