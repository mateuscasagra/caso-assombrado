# -*- coding: utf-8 -*-
"""NARRAÇÃO do longo "O Assobiador" (2026-12-11). Motor ElevenLabs (cota conferida: starter, sobram 24160).
Duda (13 anos) narra em 1a pessoa. Voz de fora = a coisa repetindo a voz de quem está dentro (reverb + 1 s de atraso no sons.py)."""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),     # Dara (Duda, narradora jovem, tensa)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "P": dict(el=("xHUwLsLfyqiYOIVTzLRW", dict(stability=0.6, similarity_boost=0.8, style=0.2)),     # Marcos (pai Aurélio, grave, calmo)
              edge=("pt-BR-AntonioNeural", "-4%", "-12Hz")),
    "M": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.5, similarity_boost=0.8, style=0.3)),     # Lucinda (mãe Marta)
              edge=("pt-BR-FranciscaNeural", "+4%", "-4Hz")),
    "C": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.3, similarity_boost=0.8, style=0.55)),    # Weverton, tom subido (Caíque, 12 anos)
              edge=("pt-BR-AntonioNeural", "+8%", "+20Hz"), tom=1.19),
    "FM": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.8, similarity_boost=0.85, style=0.1)),   # voz de fora imitando a mãe (parada, sem emoção)
               edge=("pt-BR-FranciscaNeural", "+0%", "-4Hz")),
    "FP": dict(el=("xHUwLsLfyqiYOIVTzLRW", dict(stability=0.8, similarity_boost=0.85, style=0.1)),   # voz de fora imitando o pai
               edge=("pt-BR-AntonioNeural", "-4%", "-12Hz")),
    "FN": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.8, similarity_boost=0.85, style=0.1)),   # voz de fora imitando a Nola (7 anos)
               edge=("pt-BR-AntonioNeural", "+0%", "+20Hz"), tom=1.3),
}
VEL_VOZ = 1.0

FALAS = [
    # gancho: pessoa + chave + relógio nos primeiros segundos
    dict(cena=0, segs=[("N", "Toda noite, às três e três da manhã, / alguma coisa passa assobiando na minha rua."), ("PAUSE", 0.5),
                       ("N", "E hoje, às duas e cinquenta e um, / um menino de doze anos está com a **chave** da persiana na mão.")],
         hold=0.4, punch=["w:chave"]),

    dict(cena=1, chapter=("CAPÍTULO UM", "A CHAVE"),
         segs=[("N", "O nome dele é Caíque. / Ele dormiu aqui em casa hoje. / E a chave que ele tá segurando abre a persiana da sala."), ("PAUSE", 0.5),
               ("C", "Seu pai guarda a chave no chaveiro, / na mesinha de cabeceira. / Eu vi. / Vamos olhar."), ("PAUSE", 0.4),
               ("N", "Eu falei baixinho:"), ("N", "Não fala isso, Caíque."), ("PAUSE", 0.6),
               ("N", "A gente tem uma regra só. / A Regra Grande. / Quando o assobio passar, / **ninguém olha.**"), ("PAUSE", 0.3),
               ("N", "Meu pai tranca todas as janelas da casa antes de dormir. / A da cozinha. / A do quarto. / A do banheiro. / Todas com uma lona grossa e um cadeadinho, do tamanho de um diário."), ("PAUSE", 0.4),
               ("N", "A Nola abraçava o travesseiro e olhava pra mim sem piscar. / Ela tem sete anos. / Ela entende mais do que a gente pensa."), ("PAUSE", 0.5),
               ("N", "Eu mandei os dois ficarem quietos. / E fui ver se ele tava mentindo.")], hold=0.5, punch=["w:ninguém"]),

    dict(cena=2, chapter=("CAPÍTULO DOIS", "DOIS MINUTOS ANTES"),
         segs=[("N", "O quarto dos meus pais tava escuro. / A minha mãe dormia de costas. / O meu pai, de barriga pra cima. / E o chaveiro tava na mesinha, no lugar de sempre."), ("PAUSE", 0.5),
               ("N", "Só que faltava uma chave no meio dele."), ("PAUSE", 0.7),
               ("N", "Eu ia voltar. / Aí o assobio começou."), ("PAUSE", 1.2),
               ("N", "Três e um. / Dois minutos **antes** da hora. / Em sete anos, ele nunca chegou adiantado. / E nunca tinha chegado tão perto."), ("PAUSE", 0.5),
               ("N", "Eu virei devagar pra janela. / A luz do poste atravessou a lona e fez uma sombra alta de ponta a ponta. / Andando devagar. / Eu dei um passo pra trás e bati o calcanhar na cama."), ("PAUSE", 0.8),
               ("N", "E foi aí que eu vi que os olhos do meu pai estavam **abertos.**"), ("PAUSE", 0.6),
               ("N", "Fixos no teto. / Ele levou o dedo à boca, devagar, sem olhar pra mim. / Depois virou o rosto. / E olhou direto pra mim."), ("PAUSE", 0.8),
               ("N", "O assobio sumiu dentro da casa. / Ficou um silêncio de um segundo inteiro."), ("PAUSE", 0.9),
               ("N", "Ele já sabia. / E lá do corredor... / veio um clique.")], hold=0.7, punch=["w:abertos"]),

    dict(cena="titulo", title=True, dur=2.3),

    dict(cena=3, chapter=("CAPÍTULO TRÊS", "A PERSIANA"),
         segs=[("N", "Eu corri. / Eu não corro. / Nunca fui de esporte. / Mas cheguei na sala num segundo."), ("PAUSE", 0.4),
               ("N", "O Caíque tava junto da janela da frente, com a chave na trava, sorrindo nervoso. / A Nola de pijama do lado dele, encolhida, curiosa e com medo. / O cadeadinho aberto, balançando no gancho."), ("PAUSE", 0.5),
               ("N", "O assobio já tava do lado de fora. / Bem do outro lado da lona."), ("PAUSE", 0.4),
               ("N", "A luz amarela do poste acendia o pano por trás. / E nele, uma sombra fina e alta, parada, com a cabeça inclinada. / Exatamente na altura do rosto da Nola."), ("PAUSE", 0.7),
               ("C", "Eu só quero ver."), ("PAUSE", 0.7),
               ("N", "Ele puxou a lona pra baixo. / E ela começou a subir sozinha, a mola estalando."), ("PAUSE", 0.4),
               ("N", "Eu agarrei a Nola e virei ela de costas pra janela. / E fechei os olhos o mais forte que eu pude."), ("PAUSE", 0.9),
               ("N", "O assobio **parou.** / De uma vez."), ("PAUSE", 1.0),
               ("N", "Eu não vi nada. / Só senti. / O vidro tava gelado. / Mais gelado do que devia. / E quanto mais eu procurava o cordão da persiana, mais o vidro esquentava, com um zumbido baixinho nos meus dedos."), ("PAUSE", 0.8),
               ("N", "Achei o cordão. / Puxei. / A lona desceu."), ("PAUSE", 1.4),
               ("N", "E um grito agudo do Caíque cortou a casa inteira.")], hold=0.6, punch=["w:parou"]),

    dict(cena=4, chapter=("CAPÍTULO QUATRO", "ELE OLHOU"),
         segs=[("N", "O Caíque tava branco. / Tinha mordido o lábio até sair sangue. / E tinha molhado a calça."), ("PAUSE", 0.5),
               ("N", "As luzes do corredor acenderam uma a uma. / Meus pais entraram na sala, cada um com um taco de beisebol na mão."), ("PAUSE", 0.5),
               ("P", "O que aconteceu?"), ("PAUSE", 0.6),
               ("N", "Eu respondi só uma coisa."), ("PAUSE", 0.3), ("N", "Ele olhou."), ("PAUSE", 1.0),
               ("N", "Meu pai não tem medo de nada. / E naquela noite, pela primeira vez, eu vi o rosto dele **soltar.** / Os ombros desceram. / Ele soltou o ar devagar."), ("PAUSE", 0.4),
               ("N", "Perguntou só mexendo os lábios: / só o Caíque? / Eu disse que sim. / E ele respirou aliviado."), ("PAUSE", 0.9),
               ("N", "Aliviado. / Eu ainda lembrava do dedo dele na boca.")], hold=0.7, punch=["w:soltar"]),

    # cena 5 cortada (~55 s): só dois ecos, a mãe e o pai ao telefone
    dict(cena=5, chapter=("CAPÍTULO CINCO", "A VOZ"),
         segs=[("N", "Então bateram na porta."), ("PAUSE", 0.7),
               ("N", "Todo mundo congelou na sala. / O Caíque abraçado no meu pai. / Eu e a Nola no sofá vermelho, com a minha mãe."), ("PAUSE", 0.3),
               ("M", "Não atende."), ("PAUSE", 0.4),
               ("C", "Por favor... / não abre."), ("PAUSE", 0.4),
               ("P", "Ninguém vai abrir. / Nada entra aqui hoje."), ("PAUSE", 0.6),
               ("N", "Minha mãe sussurrou pro meu pai: / chama a polícia. / E a batida parou. / No mesmo segundo."), ("PAUSE", 1.0),
               ("FM", "Polícia. / Chama... / a polícia."), ("PAUSE", 0.8),
               ("N", "Era a voz da minha mãe. / Do jeito exato que ela falou. / Como um papagaio."), ("PAUSE", 0.5),
               ("N", "Minha mãe pôs a mão na boca. / Uma lágrima desceu, e ela não tirou os olhos da porta."), ("PAUSE", 0.8),
               ("N", "De repente o telefone da sala tocou, alto. / Era a mãe do Caíque ligando da estrada, sem saber de nada. / Meu pai atendeu."), ("PAUSE", 0.4),
               ("P", "Ele tá bem. / Tá aqui com a gente."), ("PAUSE", 0.9),
               ("FP", "Tá bem. / Tá aqui com a gente."), ("PAUSE", 0.8),
               ("N", "A coisa repetiu a frase. / Igualzinho. / Com a voz do meu pai. / E a mãe do Caíque ainda no telefone."), ("PAUSE", 0.5),
               ("N", "Ela tava aprendendo com a gente. / Cada palavra que a gente falava dentro da casa."), ("PAUSE", 0.7),
               ("N", "Aí a batida voltou. / Na porta da frente. / Na dos fundos. / Na janela. / Na parede. / Tudo ao mesmo tempo, e poeira caindo do teto."), ("PAUSE", 0.3),
               ("C", "**PAREM!**"), ("PAUSE", 1.0),
               ("C", "Eu não vou contar pra ninguém. / Eu prometo. / Só vão embora."), ("PAUSE", 2.0),
               ("N", "Ficou um silêncio de dois segundos. / E então, bem de leve, bateram na janela em que ele tinha olhado.")], hold=0.6, punch=["w:papagaio"]),

    # cena 6 começa direto na Nola sonâmbula
    dict(cena=6, chapter=("CAPÍTULO SEIS", "O NOME NO VIDRO"),
         segs=[("N", "Ficaram batendo na janela a noite toda. / Quando a gente tentava ir pro quarto, o barulho voltava mais alto e a parede tremia. / A gente aprendeu rápido: / ninguém sai da sala."), ("PAUSE", 0.5),
               ("N", "Quatro e doze no relógio da cozinha. / Depois cinco e meia. / A Nola dormia no colo da minha mãe, sem tirar o olho da lona."), ("PAUSE", 0.7),
               ("N", "Perto das cinco e meia, ela levantou do colo. / De olhos abertos. / E andou até a janela."), ("PAUSE", 0.6),
               ("N", "Passos miúdos, de sonâmbula. / A sombra alta na lona se abaixou até o rosto dela."), ("PAUSE", 0.7),
               ("FN", "Abre. / Abre. / Abre."), ("PAUSE", 0.9),
               ("N", "Era a voz dela. / Pedindo pra abrir."), ("PAUSE", 0.5),
               ("N", "Eu pulei do sofá e agarrei minha irmã pela cintura. / Arrastei ela pra trás. / A mão dela ainda esticada, os dedos a um palmo do cordão."), ("PAUSE", 0.8),
               ("N", "Uma batida só no vidro. / Forte. / Seca."), ("PAUSE", 1.0),
               ("N", "A Nola piscou. / Acordou. / E começou a chorar baixinho."), ("PAUSE", 0.8),
               ("N", "Às sete, quando o sol nasceu, parou. / Esperamos mais duas horas. / Meu pai mandou eu e a Nola pro quarto dele e foi abrir uma persiana."), ("PAUSE", 0.4),
               ("P", "Pronto. / Acabou."), ("PAUSE", 0.7),
               ("N", "Mas ele não foi pra cozinha. / Foi direto pro quarto. / Direto pro armário. / Sem acender a luz. / Como quem sabe exatamente onde tá o que procura."), ("PAUSE", 0.5),
               ("N", "Pelo vão da porta, eu vi meu pai de joelhos no fundo do armário. / Ele tirou uma pasta de papel pardo, anotou alguma coisa com uma caneta, e guardou de volta. / Passou a mão no rosto. / Aliviado."), ("PAUSE", 0.6),
               ("N", "Eu não entendi. / Por que um pai teria alívio depois de uma noite daquelas? / Quando ele saiu, eu fui até a janela da sala olhar o vidro. / Só o vidro."), ("PAUSE", 0.9),
               ("N", "Por fora, no orvalho, alguém tinha escrito com a ponta do dedo, na altura dos olhos de uma criança: / Caíque. / E embaixo, mais fino: / D, U."), ("PAUSE", 0.7),
               ("N", "Eu apaguei tudo com a manga do pijama. / Aí olhei de novo."), ("PAUSE", 1.2),
               ("N", "As letras se formavam outra vez. / De fora pra dentro. / Sozinhas. / O orvalho escorrendo sob um dedo que não tinha ninguém."), ("PAUSE", 0.8),
               ("N", "D. / U. / D. / A."), ("PAUSE", 0.9),
               ("N", "O meu nome. / Inteiro. / Torto. / Bem na altura do meu rosto.")], hold=1.0, punch=["w:nome"]),

    dict(cena=7, chapter=("CAPÍTULO SETE", "A PASTA"),
         segs=[("N", "Os pais do Caíque voltaram na hora do almoço. / Na quinta-feira tinha um caminhão de mudança na porta deles. / E os três com a mesma cara, sem luz nenhuma nos olhos."), ("PAUSE", 0.4),
               ("N", "O Caíque olhou pra trás pelo vidro do carro. / Direto pra mim. / Sem expressão nenhuma."), ("PAUSE", 0.6),
               ("N", "Mas o que me prendeu foi a pasta."), ("PAUSE", 0.7),
               ("N", "Naquela noite, às dez, com meus pais na cozinha, eu fui até o fundo do armário. / Atrás de uma caixa de sapato. / A pasta de papel pardo, com elástico, amarelada. / Abri em cima da cama, na luz do abajur."), ("PAUSE", 0.5),
               ("N", "A pasta que o Comitê de Boas-Vindas deu pros meus pais quando a gente se mudou. / A que meu pai nunca deixou eu ver."), ("PAUSE", 0.6),
               ("N", "Eram recortes de jornal. / Um carro batido. / Uma casa que pegou fogo. / Fotos de gente sorrindo. / E em cima de cada um, uma data e um nome, em caneta azul."), ("PAUSE", 0.5),
               ("N", "Cada recorte era de alguém que olhou."), ("PAUSE", 0.6),
               ("N", "E do lado de cada nome, na letra do meu pai, tinha uma outra anotação. / Duas colunas. / **Quem olhou.** / E **o que a rua ganhou.**"), ("PAUSE", 0.8),
               ("N", "Seu Anselmo, dois mil e três: / a Dona Maddie ficou curada. / Rita, mil novecentos e noventa e oito: / o concurso do rádio. / Zé do Posto, dois mil e onze: / o poço do Toles deu água."), ("PAUSE", 0.7),
               ("N", "Toda sorte da rua tinha um nome do lado. / Alguém olhou. / E a rua ganhou."), ("PAUSE", 1.0),
               ("N", "Eu parei na última linha preenchida. / Casa do Anselmo, onze de março: / a Nola respirou sozinha."), ("PAUSE", 0.7),
               ("N", "A semana em que a minha irmã parou de depender da máquina. / Era a mesma semana em que o Seu Anselmo olhou."), ("PAUSE", 0.8),
               ("N", "E embaixo, com a tinta ainda fresca, a linha de hoje."), ("PAUSE", 0.9),
               ("N", "**Caíque.**"), ("PAUSE", 1.2),
               ("N", "Eu tapei a boca com a mão. / E quando levantei os olhos, minha mãe tava na porta. / De camisola. / Sem fazer barulho. / Olhando a pasta aberta com o rosto cansado, e **nenhuma** surpresa."), ("PAUSE", 1.0),
               ("N", "E eu lembrei da chave. / Tão fácil de achar, justo na noite em que o Caíque dormiu aqui. / Do dedo do meu pai na boca. / Do alívio."), ("PAUSE", 0.8),
               ("N", "Fechei a pasta. / Empurrei pro fundo do armário. / Sem chorar."), ("PAUSE", 1.2),
               ("N", "Eu nunca perguntei. / Minha mãe nunca falou.")], hold=1.0, punch=["w:Caíque"]),

    dict(cena=8, chapter=("CAPÍTULO OITO", "O QUE VEM DEPOIS DO ÚLTIMO TOM"), end_fade=True, hold=1.0,
         segs=[("N", "Uma semana depois, tinha uma família nova na casa do Caíque. / Meu pai foi lá de caçarola, como sempre."), ("PAUSE", 0.4),
               ("N", "Atravessou a rua com a caçarola debaixo de um braço e a pasta no outro. / Uma menina de uns dez anos olhava ele de longe. / Ele sorriu pra ela. / Calmo."), ("PAUSE", 0.8),
               ("N", "Na noite seguinte, eu fiquei acordada."), ("PAUSE", 0.6),
               ("N", "Três e dois da manhã. / Eu e minha mãe no sofá vermelho, no escuro, com a cabeça meio de lado. / A Nola dormindo no tapete. / E na mesinha de centro, o chaveiro do meu pai. / Aberto. / Esquecido."), ("PAUSE", 1.2),
               ("N", "Eu ouvi o assobio passar na frente da minha casa, como em todas as noites."), ("PAUSE", 0.9),
               ("N", "E desta vez, depois do último tom... / teve uma **nota a mais.**"), ("PAUSE", 1.2),
               ("N", "Aguda. / Num timbre de menino. / A mesma nota que o Caíque assobiava, sentado no meu sofá."), ("PAUSE", 0.8),
               ("N", "A sombra se afastou na lona. / Parou. / E a cabeça dela virou pra dentro da sala, por um segundo."), ("PAUSE", 1.0),
               ("N", "Você olharia? / Comenta aí. / E segue o Caso Assombrado.")]),
]
