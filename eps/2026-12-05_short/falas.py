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
    "N": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.45, similarity_boost=0.8, style=0.35)),   # Paulo Becker (narrador, 1a pessoa)
              edge=("pt-BR-AntonioNeural", "+0%", "-6Hz"), tensa=True),
    "L": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.5, similarity_boost=0.8, style=0.3)),     # Lucinda (professora Marta)
              edge=("pt-BR-FranciscaNeural", "+4%", "-4Hz")),
    "D": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.3, similarity_boost=0.8, style=0.55)),    # Weverton (Davi, tom subido)
              edge=("pt-BR-AntonioNeural", "+8%", "+20Hz"), tom=1.19),
    "E": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Extra com a voz de Marta (sussurrado)
              edge=("pt-BR-FranciscaNeural", "+0%", "-4Hz")),
    "X": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Extra com a voz do narrador (sussurrado)
              edge=("pt-BR-AntonioNeural", "-4%", "-6Hz")),
}
VEL_VOZ = 1.1

FALAS = [
    dict(cena=0, segs=[("N", "Trinta e oito alunos saíram da sala no simulacro. / "), ("PAUSE", 0.3),
                       ("N", "A chamada tem **trinta e sete** nomes.")]),
    dict(cena=1, segs=[("N", "Marta chama pelo diário. / Presente. / Presente. / Presente. / Até a Yasmin, a trinta e sete. / Todo mundo respondeu."),
                       ("PAUSE", 0.5), ("N", "E ainda tem um de pé no fim da fila. / **Sem nome.**")], hold=0.4),
    dict(cena=2, segs=[("N", "Marta pergunta:"), ("L", "Qual é o seu nome?"), ("PAUSE", 0.4),
                       ("N", "Ele não responde. / Meu amigo Davi cochicha:"), ("D", "[whispers] Eu nunca vi esse cara."),
                       ("N", "Aí eu olho a camiseta dele. / É igual à minha. / E tem o meu número de chamada."),
                       ("PAUSE", 0.4), ("N", "**Vinte e um.**")], hold=0.4, punch=["w:Vinte"]),
    dict(cena=3, segs=[("N", "Marta se abaixa na frente dele e pergunta de novo. / Ele vira a cabeça devagar. / Abre a boca."),
                       ("PAUSE", 0.6), ("N", "E responde com a voz da própria **Marta.**"), ("PAUSE", 0.5),
                       ("E", "[whispers] Qual é o seu nome?")], hold=0.5),
    dict(cena=4, segs=[("N", "Os postes apagam. / Quando acendem, Marta sumiu. / Só a prancheta no chão, com uma trinta e oito escrita em vermelho. / A fila tem trinta e nove."),
                       ("PAUSE", 0.4), ("N", "E o Extra está do meu lado. / Ele olha pra mim e sussurra, com a **minha** voz:"),
                       ("PAUSE", 0.5), ("X", "[whispers] Vinte e um. / Presente.")], hold=0.7),
    dict(cena=5, hold=0.6, end_fade=True,
         segs=[("PAUSE", 0.5), ("N", "Agora tem dois vinte e um nessa escola. / E só um deles sou eu."), ("PAUSE", 0.4),
               ("N", "Quem você acha que é o extra? / Comenta o número dele. / A Parte dois sai amanhã.")]),
]
