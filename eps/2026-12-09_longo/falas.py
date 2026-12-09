# -*- coding: utf-8 -*-
"""NARRAÇÃO do longo "Trinta e oito entraram no simulacro" (2026-12-09). Motor ElevenLabs (cota conferida)."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.45, similarity_boost=0.8, style=0.35)),   # Paulo Becker (Léo, 1a pessoa)
              edge=("pt-BR-AntonioNeural", "+0%", "-6Hz"), tensa=True),
    "L": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.5, similarity_boost=0.8, style=0.3)),     # Lucinda (Marta)
              edge=("pt-BR-FranciscaNeural", "+4%", "-4Hz")),
    "F": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Lucinda (falsa Marta, doce, parada)
              edge=("pt-BR-FranciscaNeural", "+0%", "-4Hz")),
    "A": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Lucinda = ALTO-FALANTE (filtro + reverb no sons.py)
              edge=("pt-BR-FranciscaNeural", "+0%", "-4Hz")),
    "D": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.3, similarity_boost=0.8, style=0.55)),    # Weverton (Davi, tom subido)
              edge=("pt-BR-AntonioNeural", "+8%", "+20Hz"), tom=1.19),
    "E": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Extra com a voz de Marta (sussurrado)
              edge=("pt-BR-FranciscaNeural", "+0%", "-4Hz")),
    "X": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.8, similarity_boost=0.85, style=0.1)),    # Extra com a voz do Léo (sussurrado)
              edge=("pt-BR-AntonioNeural", "-4%", "-6Hz")),
    "T": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.3, similarity_boost=0.8, style=0.5)),     # Léo no microfone (tremendo, firme no fim)
              edge=("pt-BR-AntonioNeural", "+0%", "-6Hz")),
    "R": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.6, similarity_boost=0.8, style=0.2)),     # Rafael (Weverton fininho, de longe)
              edge=("pt-BR-AntonioNeural", "+0%", "+20Hz"), tom=1.3),
}
VEL_VOZ = 1.0

FALAS = [
    dict(cena=0, segs=[("N", "Trinta e oito alunos saíram da sala no simulacro."), ("PAUSE", 0.4),
                       ("N", "A chamada tem **trinta e sete** nomes.")], hold=0.4),

    dict(cena=1, chapter=("CAPÍTULO UM", "A CONTA"),
         segs=[("N", "Marta chama pelo diário. / Presente. / Presente. / Presente. / Até a Yasmin, a trinta e sete. / Todo mundo respondeu."),
               ("PAUSE", 0.6), ("N", "E ainda tem um de pé no fim da fila. / **Sem nome.**"), ("PAUSE", 0.3),
               ("L", "Qual é o seu nome?"), ("PAUSE", 0.5),
               ("N", "Ele não responde. / Eu sou o Léo. / Número vinte e um."), ("PAUSE", 0.3),
               ("N", "Meu amigo Davi cochicha que nunca viu esse cara. / Eu olho a camiseta dele. / É igual à minha. / E tem o meu número."), ("PAUSE", 0.4),
               ("N", "Eu falo baixinho pro Davi:"), ("D", "[whispers] É o meu. / Vinte e um."), ("PAUSE", 0.5),
               ("N", "O Extra sorri. / E a sombra dele cai pro lado errado. / Pra perto do poste. / **Não** pra longe.")],
         hold=0.5, punch=["w:vinte"]),

    dict(cena=2, segs=[("N", "Marta se abaixa na frente dele e pergunta de novo. / Ele vira a cabeça devagar. / Abre a boca."),
                       ("PAUSE", 0.6), ("N", "E responde com a voz da própria **Marta.**"), ("PAUSE", 0.6),
                       ("E", "[whispers] Qual é o seu nome?"), ("PAUSE", 0.5),
                       ("N", "Os postes apagam. / Quando acendem, Marta sumiu. / Só a prancheta no chão, com uma linha a mais no diário, em vermelho. / A fila tem trinta e nove."),
                       ("PAUSE", 0.4), ("N", "E o Extra está do meu lado. / Ele sussurra, com a **minha** voz."), ("PAUSE", 0.6),
                       ("X", "[whispers] Vinte e um. / Presente."), ("PAUSE", 0.7),
                       ("N", "E o número da minha camiseta apaga.")], hold=0.8),

    dict(cena="titulo", title=True, dur=2.3),

    dict(cena=3, chapter=("CAPÍTULO DOIS", "O PORTÃO"),
         segs=[("N", "Todo mundo corre pro portão. / Trancado. / Com um cadeado novo, por fora. / Ninguém acha o número da portaria. / O relógio de todo celular parou em dezessete e quarenta."),
               ("PAUSE", 0.3), ("N", "Davi bate na grade com as duas mãos. / Aí a sirene volta. / Sozinha. / O alto-falante da diretoria estala."),
               ("PAUSE", 0.5), ("N", "E a voz de Marta sai dele. / Calma. / Como se nada tivesse acontecido."), ("PAUSE", 0.4),
               ("A", "Voltem pra fila. / Eu vou terminar a chamada."), ("PAUSE", 0.6),
               ("N", "E eles voltam. / Um por um. / Sem falar nada. / Como quem anda dormindo."),
               ("N", "Eu seguro a Yasmin pelo braço. / Ela nem olha. / Os olhos dela estão **secos.** / Não piscam."),
               ("N", "Davi me puxa pela camiseta e a gente se joga atrás da cantina.")], hold=0.5),

    dict(cena=4, chapter=("CAPÍTULO TRÊS", "A CHAMADA"),
         segs=[("N", "Número um."), ("A", "Ana."), ("PAUSE", 0.3),
               ("N", "Presente, diz a Ana na fila. / E um segundo depois outra Ana responde, no escuro, atrás da quadra. / Presente. / A mesma voz. / **Igualzinha.**"),
               ("PAUSE", 0.4), ("N", "Número dois. / Bruno. / Presente. / E presente de novo, lá no escuro."),
               ("PAUSE", 0.4), ("N", "Eu olho pro fundo da quadra e vejo as silhuetas saindo da sombra. / Uma pra cada nome. / Elas ficam paradas atrás de cada aluno da fila, com a cabeça inclinada."),
               ("PAUSE", 0.5), ("N", "A voz está no oito. / Davi é o nove. / Eu sou o vinte e um. / Eu conto nos dedos. / Faltam **treze** nomes pro meu."),
               ("PAUSE", 0.6), ("N", "Atrás da gente, a porta da cantina range. / Uma lanterna acende. / É a Marta. / Descabelada, agachada, com o dedo na boca.")],
         hold=0.5, punch=["w:treze"]),

    dict(cena=5, chapter=("CAPÍTULO QUATRO", "A REGRA"),
         segs=[("N", "Ela puxa a gente pro depósito de bolas e trava a porta com um cabo de vassoura. / Pela fresta, silhuetas já se arrastam pelo pátio. / Marta fala no meu ouvido, rápido."),
               ("PAUSE", 0.4), ("L", "[whispers] Não fala. / Nem o nome de vocês. / Nem presente."), ("PAUSE", 0.3),
               ("L", "[whispers] Ele pega o nome que a gente fala com medo. / Na voz de quem falou."), ("PAUSE", 0.4),
               ("N", "Do outro lado da parede, o alto-falante já chama. / E ela ainda não terminou."), ("PAUSE", 0.3),
               ("L", "[whispers] Quem responde some."), ("PAUSE", 0.4),
               ("A", "Nove. / Davi."), ("PAUSE", 0.5),
               ("N", "Alguma coisa bate na porta do depósito. / O cabo de vassoura treme. / Na fila, alguém responde com a voz do Davi. / O Davi do meu lado fica **branco.** / Ele abre a boca pra gritar. / Eu tapo com a mão."),
               ("PAUSE", 0.3), ("N", "Eu só tinha falado vinte e um. / Pro Davi. / Baixinho."),
               ("N", "Pela fresta eu vejo: um Davi igualzinho, de camiseta suja de tinta, olhando direto pra porta do depósito. / Sorrindo."),
               ("PAUSE", 0.4), ("N", "Outra batida. / Mais forte. / As sombras de pés se alinham debaixo da porta. / Uma. / Duas. / Cinco."),
               ("PAUSE", 0.6), ("N", "E ninguém respira.")], hold=0.8),

    dict(cena=6, chapter=("CAPÍTULO CINCO", "A FALSA MARTA"),
         segs=[("N", "Marta diz que tem uma saída pelos fundos. / Que a gente vai agora. / Davi acende a lanterna do celular pra achar a chave na parede. / A luz bate de frente nela."),
               ("PAUSE", 0.5), ("N", "E a sombra da Marta não cai pra trás. / Cai pra cima de mim. / Igual à do Extra."),
               ("PAUSE", 0.4), ("N", "Eu olho pra ela. / Ela não piscou desde que entrou. / Ela sorri. / E abre a boca."),
               ("PAUSE", 0.6), ("N", "E sai a voz da Marta, certinha."), ("PAUSE", 0.6),
               ("F", "Qual é o seu nome?"), ("PAUSE", 0.5),
               ("N", "O Davi, que já estava com a boca aberta, começa a dizer o próprio nome. / Eu tapo a boca dele com as duas mãos. / Chuto o cabo de vassoura. / Abro a porta. / E a gente corre.")],
         hold=0.4),

    dict(cena=7, chapter=("CAPÍTULO SEIS", "A TURMA DE 2011"),
         segs=[("N", "A gente corre colado na parede da quadra, no meio das silhuetas. / Elas viram a cabeça pra gente uma por uma, sem mexer o corpo."),
               ("A", "Treze. / Quatorze."), ("PAUSE", 0.3),
               ("N", "A gente se joga no corredor da diretoria. / Na parede, o quadro de fotos das turmas. / A luz do celular passa por uma. / Turma de dois mil e onze."),
               ("PAUSE", 0.4), ("N", "Trinta e oito alunos de uniforme, na quadra. / Na legenda, só trinta e sete nomes."),
               ("PAUSE", 0.5), ("N", "E o vinte e um da foto, o garoto do canto, sorrindo, é **ele.** / O Extra."),
               ("PAUSE", 0.4), ("N", "Alguém raspou o nome dele da placa. / Dá pra ler só as letras: R. S."),
               ("PAUSE", 0.5), ("N", "E a data do simulacro. / **Hoje.** / Dezessete e quarenta.")], hold=0.6, punch=["w:ele."]),

    dict(cena=8, chapter=("CAPÍTULO SETE", "AS PORTAS"),
         segs=[("N", "A gente corre. / O alto-falante diz:"), ("A", "Quinze."), ("N", "A lâmpada do corredor estoura."), ("A", "Dezesseis."),
               ("N", "A diretoria é a última porta. / Quinze metros. / Atrás da gente, as portas das salas começam a abrir sozinhas. / Uma por uma."),
               ("A", "Dezessete. / Dezoito."), ("PAUSE", 0.3),
               ("N", "Cada número, uma dobradiça. / E de dentro de cada sala sai alguém que eu conheço.")], hold=0.5),

    dict(cena=9, chapter=("CAPÍTULO OITO", "O MICROFONE"),
         segs=[("N", "A gente chega. / Davi tranca a porta e empurra a mesa na frente dela. / Eles batem do outro lado. / A madeira vai rachando."),
               ("PAUSE", 0.3), ("N", "Eu pego o microfone, velho, com fio."), ("A", "Dezenove. / Vinte. / Vinte e um."),
               ("N", "Eu passo o dedo no botão. / E vejo, na mesa, um papel de chamada da diretoria. / Ele diz: Turma dois mil e onze, aluno vinte e um, R. S. / E embaixo, na assinatura da diretora, o nome inteiro:"),
               ("PAUSE", 0.5), ("N", "**Rafael Sampaio.**"), ("PAUSE", 0.5),
               ("N", "Faz onze anos que ele repete o nome dos outros. / Porque ninguém nunca chamou o dele."), ("PAUSE", 0.8),
               ("N", "E atrás de mim, no vidro da janela, eu vejo o reflexo. / O Extra. / Na minha nuca. / O rosto a um palmo do meu."), ("PAUSE", 0.6),
               ("X", "[whispers] Vinte e um. / Presente."), ("PAUSE", 0.8),
               ("N", "Eu aperto o botão. / E, pela primeira vez na vida, eu chamo um nome que não é o meu."), ("PAUSE", 0.6),
               ("T", "Rafael Sampaio. / Número **trinta e oito.**"), ("PAUSE", 3.0),
               ("N", "Silêncio. / Três segundos. / A porta para de bater. / Aí, de algum lugar do pátio, uma voz fininha de menino. / A primeira que não é de ninguém que eu conheço."),
               ("PAUSE", 0.5), ("R", "Presente."), ("PAUSE", 1.0),
               ("N", "As luzes voltam de uma vez.")], hold=1.0),

    dict(cena=10, chapter=("CAPÍTULO NOVE", "A SOMBRA"),
         segs=[("N", "A gente sai pelo pátio. / A fila está lá. / Trinta e sete alunos, piscando, confusos. / Ninguém lembra de nada. / O portão está aberto. / Marta está em pé, com a prancheta na mão."),
               ("PAUSE", 0.4), ("L", "O que eu estou fazendo aqui?"), ("PAUSE", 0.5),
               ("N", "Eu olho o diário por cima do ombro dela. / Trinta e oito nomes. / O último, em tinta preta: Rafael Sampaio. / Davi ri de nervoso. / Eu rio também."),
               ("PAUSE", 0.4), ("N", "O sol de fim de tarde bate de frente em todo mundo. / E eu olho pro chão. / A sombra do Davi cai pra trás. / A da Marta cai pra trás. / A de trinta e sete alunos cai pra trás."),
               ("PAUSE", 0.7), ("N", "A minha cai pra **frente.**"), ("PAUSE", 0.5),
               ("N", "Eu olho a minha camiseta. / Sem número. / Marta levanta os olhos pra mim."), ("PAUSE", 0.6),
               ("L", "Aluno? / Qual é o seu nome?"), ("PAUSE", 0.8),
               ("N", "Eu abro a boca. / E não lembro."), ("PAUSE", 0.6),
               ("N", "Quem é o vinte e um dessa escola? / Eu? / Ou o que ficou do meu lado?"), ("PAUSE", 0.4),
               ("N", "Comenta o número que você acha que é o meu. / E segue o Caso Assombrado.")],
         hold=1.0, end_fade=True),
]
