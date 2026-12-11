# -*- coding: utf-8 -*-
"""Narracao do longo "O galo cantou depois das 3" (Duda, 16, 1a pessoa, tensa).
Elenco (ElevenLabs): N Duda narradora (Dara); V vo da cama (Lucinda, cansada); Q voz do quintal (Lucinda, doce, sem respirar);
C vo de verdade chorando/quebrada (Lucinda emotiva); Z dona Zefa (Lucinda rouca, so um grito); M mae (Angel);
D voz da Duda do quintal (Dara parada, sem emocao); G a mesma, rachando num grito.
"""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    "N": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.4, similarity_boost=0.8, style=0.4)),      # Dara (Duda, narradora)
              edge=("pt-BR-FranciscaNeural", "+8%", "+4Hz"), tensa=True),
    "V": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.6, similarity_boost=0.8, style=0.2)),      # Lucinda (vo da cama)
              edge=("pt-BR-FranciscaNeural", "-12%", "-10Hz")),
    "Q": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.85, similarity_boost=0.85, style=0.05)),   # Lucinda (voz do quintal, doce)
              edge=("pt-BR-FranciscaNeural", "-4%", "-2Hz")),
    "C": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.3, similarity_boost=0.8, style=0.6)),      # Lucinda (vo chorando)
              edge=("pt-BR-FranciscaNeural", "-6%", "-8Hz")),
    "Z": dict(el=("fs3nd19KF2GO2hLTzkBm", dict(stability=0.3, similarity_boost=0.8, style=0.7)),      # Lucinda rouca (dona Zefa)
              edge=("pt-BR-FranciscaNeural", "-8%", "-14Hz")),
    "M": dict(el=("qiPEUVsraZ9jPQZFYhfc", dict(stability=0.5, similarity_boost=0.8, style=0.25)),     # Angel (a mae, sono)
              edge=("pt-BR-FranciscaNeural", "+4%", "-4Hz")),
    "D": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.9, similarity_boost=0.85, style=0.05)),    # Dara parada (Duda do quintal)
              edge=("pt-BR-FranciscaNeural", "+0%", "+0Hz")),
    "G": dict(el=("ZPsRjgkcEZrCBONpMnfV", dict(stability=0.25, similarity_boost=0.8, style=0.8)),     # Dara gritando
              edge=("pt-BR-FranciscaNeural", "+10%", "+8Hz")),
}
VEL_VOZ = 1.0

FALAS = [
    dict(cena=0, hold=0.6, segs=[
        ("N", "O galo da vizinha cantou às três e dez. / E alguém respondeu do quintal, com a voz da **minha vó**."),
        ("PAUSE", 0.5), ("Q", "Já vou, galo."), ("PAUSE", 0.7),
        ("N", "Só que a minha vó estava do meu lado. / Dormindo. / De **boca fechada**.")]),

    dict(cena=1, segs=[
        ("N", "Eu passava as férias na casa dela, no sítio. / E a minha vó tinha uma regra só."),
        ("PAUSE", 0.4), ("N", "Galo depois das três, ninguém responde. / **Nunca**."), ("PAUSE", 0.9),
        ("N", "Eu olhei pra ela na cama ao lado, / depois pra janela. / No capim, perto do galinheiro, tinha uma velha de camisola de flor. / De costas. / Com a cabeça um pouco baixa."),
        ("PAUSE", 0.6),
        ("N", "O galo era da dona Zefa, a vizinha do muro. / Ela acordava junto com ele e ficava na janela até ele calar. / Na casa dela, a luz da lamparina já estava acesa, e a silhueta dela olhava pro nosso quintal."),
        ("PAUSE", 0.5), ("N", "O galo cantou de novo. / Mais perto."), ("PAUSE", 0.3), ("Q", "Já vou, galo."), ("PAUSE", 0.6),
        ("N", "Era o jeito dela de falar com ele. / Toda manhã, às cinco. / Cinquenta anos."),
        ("PAUSE", 0.5),
        ("N", "O vulto saiu andando pelo capim, de passos curtos e arrastados. / O varal balançou quando ele passou por baixo. / Ele parou colado na parede de fora, embaixo do peitoril. / E a sombra dele no vidro foi esticando."),
        ("PAUSE", 0.8), ("Q", "Duda. / Vem abrir a porta pra vó."), ("PAUSE", 0.9),
        ("N", "Ela sabia o **meu nome**.")], hold=0.8, chapter=("CAPÍTULO 1", "O PRIMEIRO CANTO")),

    dict(cena=2, segs=[
        ("N", "Eu sacudi a minha vó. / Chamei baixinho. / Ela não acordou. / A mão dela estava **fria**."),
        ("PAUSE", 0.5),
        ("N", "Peguei o celular, com uma barrinha de sinal piscando, / e liguei pra minha mãe. / Ela atendeu no terceiro toque."),
        ("PAUSE", 0.4), ("M", "Duda? / Filha, são três horas da manhã."), ("PAUSE", 0.5),
        ("N", "Eu fiquei de joelhos na cama, com a mão em concha na boca, e sussurrei."),
        ("PAUSE", 0.2), ("N", "Mãe... / tem alguém no quintal. / Com a voz da vó."), ("PAUSE", 1.0),
        ("N", "Na janela, a sombra ficou parada. / Como quem escuta. / Com a cabeça inclinada."), ("PAUSE", 0.8),
        ("M", "Fala de novo, filha? / Não ouvi."), ("PAUSE", 0.6),
        ("N", "Eu abri a boca pra repetir. / E parei."), ("PAUSE", 0.9),
        ("N", "Porque eu ouvi. / Do outro lado da linha. / Depois do meu sussurro."), ("PAUSE", 0.8),
        ("D", "Mãe, tem alguém no quintal. / Com a voz da vó."), ("PAUSE", 1.0),
        ("N", "Era a minha voz. / Um segundo atrasada. / Sem emoção nenhuma. / Eu larguei o celular na cama como se ele queimasse."),
        ("PAUSE", 1.2),
        ("N", "Ela não só falava como a minha vó. / Ela **repetia** tudo o que eu dizia.")], hold=0.8,
         chapter=("CAPÍTULO 2", "O TELEFONE")),

    dict(cena=3, segs=[
        ("N", "Eu desliguei e fiquei calada, de pé no meio do quarto, com as duas mãos na boca. / E foi aí que o telhado começou a **andar**."),
        ("PAUSE", 0.9),
        ("N", "Primeiro uma telha estalou. / Depois outra. / A poeira caía do forro em fios finos, e o peso ia de um canto pro outro, devagar, em direção à porta do corredor."),
        ("PAUSE", 1.0), ("Q", "Duda... / aqui em cima."), ("PAUSE", 0.8),
        ("N", "Não era mais do quintal. / Era de cima de mim."), ("PAUSE", 0.5),
        ("N", "Eu recuei até a parede. / O galo cantou lá fora, e do teto caiu um pó branco na cara da minha vó. / Ela não piscou."),
        ("PAUSE", 0.6),
        ("N", "Eu agarrei o pé da cama dela e arrastei até o meio do quarto, longe da parede, com toda a força que eu tinha. / E o telhado **parou**."),
        ("PAUSE", 0.8), ("N", "Em cima da porta."), ("PAUSE", 1.3),
        ("N", "Pingou alguma coisa úmida do batente, na maçaneta. / Eu esperei um segundo inteiro."), ("PAUSE", 1.0),
        ("N", "A maçaneta girou devagar, sozinha. / A porta abriu uma fresta pro corredor escuro. / E não tinha nada na fresta."),
        ("PAUSE", 0.9),
        ("N", "Alguém tinha descido pelo corredor. / Sem fazer **barulho**.")], hold=0.8,
         chapter=("CAPÍTULO 3", "O TELHADO")),

    dict(cena=4, segs=[
        ("N", "Eu corri até a porta da frente. / Descalça, escorregando no tapete. / Trancada. / A chave ficava embaixo do vaso da varanda, e só a minha vó sabia."),
        ("PAUSE", 0.7),
        ("N", "Por baixo da porta entrava a luz azul do luar. / E duas sombras de pés."), ("PAUSE", 0.9),
        ("Q", "A chave tá embaixo do vaso, minha filha."), ("PAUSE", 0.8),
        ("N", "Eu ouvi o vaso de barro mexer. / Ouvi o metal na fechadura. / A chave entrou, e girou. / Eu empurrei a tramela de ferro até o fim com as duas mãos."),
        ("PAUSE", 0.7),
        ("N", "A porta tremeu no batente. / A tramela **segurou**. / Mas a voz já não estava só na porta. / Estava dentro da casa também. / Lá no fundo. / Na cozinha.")],
         hold=0.8, chapter=("CAPÍTULO 4", "A CHAVE")),

    dict(cena=5, segs=[
        ("N", "Fui até a cozinha na ponta dos pés. / Só pra olhar pela fresta. / Eu não ia abrir."), ("PAUSE", 0.7),
        ("N", "Encostei o olho na madeira. / Lá fora, o galo no muro. / E a minha vó de camisola de flor, no meio do capim, de costas, imóvel. / A névoa baixa escondia a barra da camisola."),
        ("PAUSE", 0.8),
        ("N", "Ela estava de costas. / Parada. / E então apareceu outra pessoa, bem em frente à fresta."), ("PAUSE", 0.9),
        ("N", "Um rosto encheu a fresta, a dois dedos do meu olho. / A dona Zefa. / De bobes, com a lamparina apagada, os olhos arregalados, sem piscar, a pele branca de luar."),
        ("PAUSE", 0.8),
        ("N", "Eu pulei pra trás. / A boca dela começou a mexer, devagar. / E a voz que saiu dela não era a dela."), ("PAUSE", 0.8),
        ("Q", "Abre, Duda. / Sou eu, a Zefa. / A vó tá machucada."), ("PAUSE", 0.9),
        ("N", "Era a boca dela. / Mas a voz era a da **minha vó**."), ("PAUSE", 0.6),
        ("N", "Uma mão passou pela fresta, com os dedos abertos, apalpando a madeira até achar a tramela de dentro. / Os dedos puxaram. / A porta empurrou pra dentro e a fresta alargou um palmo. / Eu me joguei de ombro, com as duas mãos na tramela e os pés escorregando no chão."),
        ("PAUSE", 0.7),
        ("N", "Os dedos agarraram o meu pulso. / A mão dela era forte, e fria como a da minha vó."), ("PAUSE", 0.6),
        ("N", "Eu **mordi**."), ("PAUSE", 0.3), ("Z", "Ai!"), ("PAUSE", 0.8),
        ("N", "Pela fresta, a dona Zefa caiu de joelhos no capim, com os olhos revirados, e por um segundo foi só uma velha assustada. / Depois a boca voltou a mexer sozinha, os joelhos se ergueram como puxados por fios, e ela se afastou de costas pela névoa, indo pro muro."),
        ("PAUSE", 0.6),
        ("N", "Eu fechei o ferrolho com as duas mãos."), ("PAUSE", 0.7),
        ("N", "A dona Zefa não ia me ajudar. / Ela já era **da voz**.")], hold=0.8,
         chapter=("CAPÍTULO 5", "A FRESTA")),

    dict(cena=6, segs=[
        ("N", "Voltei correndo pro quarto. / E a cama da minha vó estava **vazia**."), ("PAUSE", 0.8),
        ("N", "O lençol puxado. / O terço no chão. / E a minha vó em pé, de costas, na frente da janela, de olhos abertos, olhando pro vidro. / Do lado de fora, colada no vidro, a sombra do quintal."),
        ("PAUSE", 1.0), ("V", "Não responde."), ("PAUSE", 0.8),
        ("N", "Ela disse isso olhando pro vidro, sem mexer a cabeça. / E então andou."), ("PAUSE", 0.5),
        ("N", "Passos duros, de sonâmbula. / Passou por mim sem olhar e saiu pro corredor. / Eu segurei o braço dela, e ela me arrastou junto, com uma força que uma velha de setenta e quatro anos não tem. / Eu escorreguei no tapete, bati no aparador, e o porta-retrato caiu e quebrou."),
        ("PAUSE", 0.7),
        ("N", "Ela foi direto pra tramela da porta de fundo. / A mão dela chegou no ferro. / Eu me joguei em cima, com os dois braços. / E a tramela subiu um dedo."),
        ("PAUSE", 1.0),
        ("V", "Duda, abre."), ("Q", "Duda, abre."), ("PAUSE", 0.8),
        ("N", "A minha vó virou o rosto devagar. / A boca dela mexia junto com a voz da porta, o mesmo tom, a mesma pausa. / Com um sorriso largo demais, e os olhos fixos nos meus. / Eu larguei a mão dela e dei um passo pra trás."),
        ("PAUSE", 1.0),
        ("N", "A voz da porta falava pela boca da minha vó.")], hold=0.8,
         chapter=("CAPÍTULO 6", "A VÓ QUE LEVANTOU")),

    dict(cena=7, segs=[
        ("N", "Eu fiz a única coisa que me veio na cabeça. / Empurrei a minha vó pra dentro do quarto e fechei a porta com a chave."), ("PAUSE", 0.6),
        ("N", "Ela caiu sentada na cama, sorrindo, e se levantou devagar. / Eu bati a porta e girei a chave do lado de fora. / Ela começou a bater com as duas mãos. / Devagar. / Depois mais forte."),
        ("PAUSE", 0.9),
        ("C", "Duda... / Duda, me tira daqui. / Que lugar é esse? / Eu quero ir pra casa."), ("PAUSE", 1.0),
        ("N", "No fim do corredor, a tramela da porta de fundo sacudia sozinha. / Eu me ajoelhei e olhei pelo buraco da fechadura."), ("PAUSE", 0.7),
        ("N", "E vi a minha vó. / Descalça. / Pequena. / Chorando, com as mãos no rosto, no meio do quarto vazio. / Com pés de gente, enrugados, no assoalho."), ("PAUSE", 0.8),
        ("N", "Os olhos dela piscavam."), ("PAUSE", 0.5),
        ("N", "Era ela. / Tinha acordado. / E não sabia onde estava."), ("PAUSE", 0.7),
        ("N", "Eu girei a chave e abri. / Ela se jogou nos meus braços, tremendo. / Eu tapei a boca dela com a mão, pedindo silêncio, e olhei pro corredor."), ("PAUSE", 0.8),
        ("C", "Sonhei que alguém me chamava pelo meu nome. / E eu ia."), ("PAUSE", 0.8),
        ("N", "Eu apontei pro quarto, e nós duas nos escondemos atrás da cama, no meio do chão.")], hold=0.8,
         chapter=("CAPÍTULO 7", "A PORTA TRANCADA")),

    dict(cena=8, segs=[
        ("N", "Contei tudo num sussurro, de boca colada no ouvido dela. / Ela segurou a minha mão com o terço enrolado nos dedos."), ("PAUSE", 0.6),
        ("N", "Ela pegou do chão o porta-retrato quebrado. / Uma moça de olhar duro, de trança, do lado da minha vó mais nova."), ("PAUSE", 0.8),
        ("V", "Quem responde, ele aprende a voz. / Depois ele usa."), ("PAUSE", 0.9),
        ("N", "A tia Eulália, irmã dela, respondeu uma noite. / Nunca mais voltou. / A voz dela volta todo mês."), ("PAUSE", 0.8),
        ("N", "A minha vó beijou o vidro do retrato, pôs no chão e apertou a minha mão com as duas dela. / Na janela, enorme, o galo olhava pra dentro."), ("PAUSE", 1.8),
        ("D", "Vó, eu quebrei o porta-retrato de propósito."), ("PAUSE", 1.0),
        ("N", "A minha vó olhou pra mim e balançou a cabeça, sem abrir a boca. / Eu cobri a minha com a mão, com os olhos cheios de lágrima."), ("PAUSE", 0.6),
        ("N", "Eu nunca tinha dito isso. / Era **mentira**. / Ela inventava coisas na minha voz."), ("PAUSE", 1.8),
        ("D", "Vó, eu nunca gostei de ficar aqui com você."), ("PAUSE", 1.0),
        ("N", "A minha vó fechou os olhos e apertou a minha mão até os nós dos dedos ficarem brancos."), ("PAUSE", 0.8),
        ("N", "Doeu. / Mas a minha vó não respondeu. / Ela só me apertou **mais**."), ("PAUSE", 1.8),
        ("G", "Vó! / Me ajuda! / Ela tá me machucando!"), ("PAUSE", 1.0),
        ("N", "Era a minha voz. / Gritando. / E eu estava ali do lado dela, de **boca fechada**.")], hold=0.8,
         chapter=("CAPÍTULO 8", "A VOZ DA DUDA")),

    dict(cena=9, segs=[
        ("N", "Eu soube na hora. / Cinquenta anos de manhã. / Cinquenta anos respondendo o galo."), ("PAUSE", 0.7),
        ("N", "A mão dela soltou a minha."), ("PAUSE", 1.0),
        ("C", "Já vou, minha filha!"), ("PAUSE", 1.5),
        ("N", "Eu tapei a boca dela. / Tarde demais."), ("PAUSE", 1.0),
        ("N", "O vidro da janela estalou. / No corredor, a tramela da porta da frente caiu sozinha. / A porta abriu devagar, rangendo, com a luz azul entrando. / E o galo parou de cantar."), ("PAUSE", 1.0),
        ("N", "A porta abriu sem ninguém tocar. / E a do quarto também."), ("PAUSE", 1.0),
        ("N", "No fundo do corredor, na porta aberta, estava ela. / De frente, pela primeira vez. / A mesma camisola de flor, o mesmo coque, o sorriso aberto demais. / Os olhos fixos, brilhando como os de uma galinha na luz. / E, saindo da barra da camisola, pés de galo, com esporão, pisando no tapete."), ("PAUSE", 1.5),
        ("N", "Ela estendeu a mão. / E a minha vó foi até ela, passo a passo, sem olhar pra trás. / Eu me agarrei no braço dela. / Ela me soltou como quem solta uma criança."), ("PAUSE", 0.9),
        ("N", "A coisa abriu a boca bem na frente da boca da minha vó. / E a minha vó abriu a dela. / Um fio de luz saiu da garganta da minha vó e entrou na coisa."), ("PAUSE", 0.8),
        ("N", "A minha vó fechou a boca, com os olhos vazios. / Eu gritei o nome dela. / Ela não respondeu."), ("PAUSE", 1.0),
        ("Q", "Já vou, minha filha."), ("PAUSE", 1.4),
        ("N", "Quando amanheceu, a minha vó estava sentada no quintal, de olhos abertos, com a boca mexendo sem som. / A voz dela eu ouvi só uma vez depois disso. / Às cinco da manhã, do quintal, falando com o galo.")],
         hold=1.0),

    dict(cena=10, hold=0.8, end_fade=True, segs=[
        ("PAUSE", 0.6),
        ("N", "Se você ouvisse a sua própria voz gritando por socorro às três da manhã, / você conseguiria ficar **calado**, como a minha vó tentou? / Segue o Caso Assombrado.")]),
]
