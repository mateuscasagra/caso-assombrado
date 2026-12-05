# -*- coding: utf-8 -*-
"""NARRAÇÃO do episódio (quem escreve: o agente narrador). Longo 16:9 "Algo estava atacando os animais do meu avô".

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

Este episódio: sem cartão de título (o capítulo é só o rótulo no canto). Motor ElevenLabs (refeito em 05/12/2026 após reprovação da edge-tts);
as vozes seguem o vid-7 (mesma história no Short). O "F" (filho ao telefone) recebe o filtro de telefone
no sons.py, não aqui.
"""
MOTOR_VOZ = "elevenlabs"

VOZES = {
    # N = o Caio adulto narrando, tenso e baixo, de quem ainda tem medo
    "N": dict(el=("liAlPCvGDJ0qsfPupueo", dict(stability=0.45, similarity_boost=0.8, style=0.35)),   # Paulo Becker
              edge=("pt-BR-AntonioNeural", "+0%", "-6Hz"), tensa=True),
    # V = o avô, 70 anos (mais lento e grave, como o "A" do vid-7)
    "V": dict(el=("X3j2R63Qu4Gdv6dsU2hB", dict(stability=0.4, similarity_boost=0.8, style=0.45)),    # Moutella (idoso)
              edge=("pt-BR-AntonioNeural", "-6%", "-14Hz")),
    # C = o Caio com doze anos (voz de criança: tom subido ~3 semitons, como o "C" do vid-7)
    "C": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.35, similarity_boost=0.8, style=0.5)),    # Weverton
              edge=("pt-BR-AntonioNeural", "+6%", "+20Hz"), tom=1.19),
    # F = o filho do Caio, doze anos, ao telefone (mesma base de criança, mais baixo e assustado)
    "F": dict(el=("YbP0Eq5RE5uOoCEl7F3T", dict(stability=0.3, similarity_boost=0.8, style=0.55)),    # Weverton
              edge=("pt-BR-AntonioNeural", "-2%", "+20Hz"), tom=1.19),
}
VEL_VOZ = 1.0

FALAS = [
    # ---------------------------------------------------------------- CAPÍTULO 1 — A JANELA
    dict(cena=0, chapter=("CAPÍTULO 1", "A JANELA"), hold=0.5, punch=["w:janela"],
         segs=[("N", "Alguma coisa atacava os bichos do sítio do meu avô. / Na minha primeira noite lá... / ela arranhou a minha **janela**.")]),

    dict(cena=1, hold=0.5, punch=["w:Comigo", "w:testa"],
         segs=[("N", "Eu tinha doze anos. / O arranhão veio de novo. / Devagar. / De cima pra baixo."),
               ("PAUSE", 0.3),
               ("N", "Eu puxei o lençol até o queixo... e vi dois pontinhos vermelhos do outro lado do vidro. / Olhando pra **cama**."),
               ("PAUSE", 0.5),
               ("N", "Lá fora, as galinhas começaram a gritar. / A porta do quarto abriu... era o meu avô, de lanterna na mão."),
               ("PAUSE", 0.2),
               ("V", "Fica longe dessa janela, Caio."), ("PAUSE", 0.35), ("V", "E não sai daqui por nada."),
               ("PAUSE", 0.4),
               ("N", "Ele pegou a espingarda atrás da porta e correu pro galinheiro. / Eu fiquei sozinho."),
               ("PAUSE", 0.3),
               ("N", "As galinhas gritando lá longe... e o arranhão voltou. / Na minha janela. / Mais forte."),
               ("PAUSE", 0.4),
               ("N", "Ela não tinha ido atrás das galinhas. / Ela tava ali. / **Comigo**."),
               ("PAUSE", 0.6),
               ("N", "O trinco da janela começou a girar. / **Sozinho**."),
               ("PAUSE", 0.4),
               ("N", "Eu gritei pelo meu avô... e quando ele entrou de novo, o vidro tava vazio. / Só embaçado."),
               ("PAUSE", 0.4),
               ("N", "Com a marca de uma testa encostada do lado de fora.")]),

    dict(cena=2, hold=0.6, punch=["w:bebe", "w:vento"],
         segs=[("N", "De manhã, o terreiro tava coberto de pena. / Nove galinhas no chão. / Nenhuma rasgada."),
               ("PAUSE", 0.3),
               ("N", "Só dois furinhos no pescoço... / e nem uma gota de **sangue**."),
               ("PAUSE", 0.4),
               ("C", "Foi raposa, vô?"),
               ("PAUSE", 0.5),
               ("V", "Raposa come, Caio."), ("PAUSE", 0.5), ("V", "Isso aqui... / só **bebe**."),
               ("PAUSE", 0.6),
               ("N", "Ele mandou eu buscar a enxada, na beira do canavial. / Eu fui. / A enxada tava encostada na cerca."),
               ("PAUSE", 0.3),
               ("N", "Quando eu abaixei pra pegar... ouvi uma respiração. / Bem baixinho. / Dentro da cana."),
               ("PAUSE", 0.4),
               ("N", "E a cana se mexeu, a um passo de mim. / Contra o **vento**."),
               ("PAUSE", 0.5),
               ("V", "Caio!"), ("PAUSE", 0.3), ("V", "Sai daí."), ("PAUSE", 0.3), ("V", "Agora.")]),

    dict(cena=3, hold=0.8, punch=["w:cama", "w:banheiro"],
         segs=[("N", "Ele enterrou as galinhas sem tirar o olho da cana. / Depois foi até a minha janela, do lado de fora. / E ficou **branco**."),
               ("PAUSE", 0.4),
               ("N", "Três riscos fundos na madeira. / Na altura exata da minha **cama**."),
               ("PAUSE", 0.3),
               ("N", "E presos no risco... uns pelos cinzentos, duros feito espinho."),
               ("PAUSE", 0.4),
               ("V", "Hoje você dorme no quarto do meio."),
               ("PAUSE", 0.5),
               ("N", "Eu achei que era exagero dele."),
               ("PAUSE", 0.5),
               ("N", "Na noite seguinte... / eu precisei ir no **banheiro**.")]),

    # ---------------------------------------------------------------- CAPÍTULO 2 — O BANHEIRO DE FORA
    dict(cena=4, chapter=("CAPÍTULO 2", "O BANHEIRO DE FORA"), hold=0.9, punch=["w:pararam"],
         segs=[("N", "No sítio, o banheiro ficava do lado de fora, do outro lado do terreiro. / Meu avô roncava na sala, com a espingarda no colo."),
               ("PAUSE", 0.3),
               ("N", "Eu peguei a lanterna dele, destranquei a porta da cozinha... e saí."),
               ("PAUSE", 0.5),
               ("N", "A lua tava escondida. / A lanterna só iluminava um palmo de chão na minha frente. / Trinta passos. / Eu contei."),
               ("PAUSE", 0.4),
               ("N", "No décimo, as cabras começaram a berrar no curral."),
               ("PAUSE", 0.4),
               ("N", "No vigésimo... **pararam**.")]),

    dict(cena=5, hold=0.7, punch=["w:espinho", "w:mim"],
         segs=[("N", "Eu devia ter corrido pra casa. / Mas eu virei a lanterna pro curral."),
               ("PAUSE", 0.4),
               ("N", "Tinha uma cabra deitada no chão. / E em cima dela, de costas pra mim, uma coisa agachada."),
               ("PAUSE", 0.3),
               ("N", "Do tamanho de um homem. / Pele cinza. / E uma fileira de **espinho** descendo pelas costas."),
               ("PAUSE", 0.5),
               ("N", "O barulho que ela fazia... era de quem chupa o resto do suco no canudo."),
               ("PAUSE", 0.6),
               ("N", "A lanterna tremeu na minha mão."),
               ("PAUSE", 0.6),
               ("N", "E ela parou. / Levantou a cabeça. / E virou pra **mim**.")]),

    dict(cena=6, hold=0.5, punch=["w:junto"],
         segs=[("N", "Eu corri. / Ouvi ela pular a cerca do curral atrás de mim. / A lanterna caiu."),
               ("PAUSE", 0.2),
               ("N", "Eu corri no escuro, pro único quadrado de luz: a porta da cozinha."),
               ("PAUSE", 0.2),
               ("N", "Faltavam cinco passos... quando meu avô apareceu nela, me puxou pelo braço e bateu a porta."),
               ("PAUSE", 0.4),
               ("N", "E do outro lado... / alguma coisa bateu **junto**."),
               ("PAUSE", 0.6),
               ("V", "Eu falei pra você não sair!")]),

    dict(cena=7, hold=1.0, punch=["w:Esperando", "w:nada"],
         segs=[("N", "De manhã, a cabra tava no curral. / Com os mesmos dois furinhos no pescoço."),
               ("PAUSE", 0.3),
               ("N", "Mas meu avô nem olhou pra ela. / Ele olhava pro chão."),
               ("PAUSE", 0.3),
               ("N", "Pegada de três dedos, rodeando a casa inteira. / Parava em cada janela."),
               ("PAUSE", 0.3),
               ("N", "E embaixo da janela do quarto do meio, o meu, a terra tava amassada. / "
                     "Como se ela tivesse ficado ali deitada a noite inteira."),
               ("PAUSE", 0.5),
               ("N", "**Esperando**."),
               ("PAUSE", 0.6),
               ("C", "Ela tá procurando o quê, vô?"),
               ("PAUSE", 0.6),
               ("N", "Ele não respondeu. / Foi no guarda-roupa e tirou uma caixa de cartucho."),
               ("PAUSE", 0.4),
               ("V", "Hoje a gente espera ela no curral."), ("PAUSE", 0.3), ("V", "Você vem comigo."),
               ("PAUSE", 0.4),
               ("C", "E se ela vier?"),
               ("PAUSE", 0.6),
               ("V", "Se ela vier..."), ("PAUSE", 0.4), ("V", "não deixa eu atirar, Caio."), ("PAUSE", 0.4),
               ("V", "Por **nada**.")]),

    # ---------------------------------------------------------------- CAPÍTULO 3 — A TOCAIA
    dict(cena=8, chapter=("CAPÍTULO 3", "A TOCAIA"), hold=0.5, punch=["w:Fresca"],
         segs=[("N", "A gente se escondeu atrás do cocho, no escuro. / Os três cachorros amarrados no mourão, latindo pro canavial."),
               ("PAUSE", 0.3),
               ("N", "Eu acendi a lanterna um segundo, só pra ver onde eu tava pisando... e do lado do meu pé tinha uma pegada de três dedos."),
               ("PAUSE", 0.4),
               ("N", "**Fresca**. / A terra ainda úmida."),
               ("PAUSE", 0.5),
               ("N", "Ela não tava na cana. / Ela tinha chegado no curral antes da gente."),
               ("PAUSE", 0.4),
               ("V", "Apaga essa luz.")]),

    dict(cena=9, hold=0.8, punch=["w:cima"],
         segs=[("N", "Às três da manhã... os cachorros pararam de latir. / Todos ao mesmo tempo."),
               ("PAUSE", 0.5),
               ("N", "E o cocho, atrás das nossas costas... **rangeu**."),
               ("PAUSE", 0.3),
               ("N", "Como se alguém tivesse apoiado o peso inteiro nele."),
               ("PAUSE", 0.5),
               ("N", "Meu avô virou com a espingarda. / Não tinha nada no cocho. / Só a madeira balançando."),
               ("PAUSE", 0.7),
               ("N", "E uma gota de baba quente pingou na minha nuca."),
               ("PAUSE", 0.4),
               ("N", "De **cima**.")]),

    dict(cena=10, hold=0.4, punch=["w:vermelhos", "w:espinho", "w:mim"],
         segs=[("N", "Aí a gente ouviu o chiado. / Vindo do telhado do curral. / Bem em cima da gente."),
               ("PAUSE", 0.3),
               ("N", "Meu avô apontou a lanterna."),
               ("PAUSE", 0.5),
               ("N", "Os olhos eram vermelhos. / Tinha espinho nas costas."),
               ("PAUSE", 0.3),
               ("N", "E ela tava pendurada na beira do telhado, de cabeça pra baixo... a um palmo do meu rosto. / Olhando pra **mim**."),
               ("PAUSE", 0.6),
               ("N", "Meu avô mirou. / O dedo no gatilho."),
               ("PAUSE", 0.4),
               ("N", "Aí eu lembrei do que ele tinha pedido... e empurrei o cano pra baixo."),
               ("PAUSE", 0.3),
               ("N", "Ele não atirou. / Só falou:"),
               ("PAUSE", 0.4),
               ("V", "Entra."), ("PAUSE", 0.4), ("V", "E não olha pra trás.")]),

    dict(cena=11, hold=0.4, punch=["w:força"],
         segs=[("N", "A gente correu pra dentro, e meu avô trancou a porta."),
               ("PAUSE", 0.3),
               ("N", "Aí a coisa pulou do telhado... e começou a arranhar a porta. / Com **força**.")]),

    dict(cena=12, hold=0.4,
         segs=[("N", "A gente se escondeu atrás do sofá."),
               ("PAUSE", 0.5),
               ("C", "O que a gente vai fazer, vô?")]),

    # ---------------------------------------------------------------- CAPÍTULO 4 — DOIS FURINHOS
    dict(cena=13, chapter=("CAPÍTULO 4", "DOIS FURINHOS"), hold=0.6, punch=["w:furinhos", "w:eu"],
         segs=[("C", "Por que o senhor não pode atirar nela?"),
               ("PAUSE", 0.5),
               ("N", "A porta pulou na dobradiça. / Meu avô abriu a gola da camisa."),
               ("PAUSE", 0.4),
               ("N", "No pescoço dele... duas cicatrizes redondinhas. / Dois **furinhos**."),
               ("PAUSE", 0.7),
               ("V", "Quando eu tinha a sua idade,"), ("PAUSE", 0.3), ("V", "meu pai atirou nela."), ("PAUSE", 0.4),
               ("V", "Ela levou ele... / no meu **lugar**."),
               ("PAUSE", 0.6),
               ("N", "Um parafuso da dobradiça voou e quicou no chão do meu lado."),
               ("PAUSE", 0.5),
               ("V", "Quem atira, ela leva."), ("PAUSE", 0.5), ("V", "E ela sempre volta... / pro mais novo da **casa**."),
               ("PAUSE", 0.8),
               ("N", "O mais novo da casa era **eu**."),
               ("PAUSE", 0.8),
               ("V", "De dia ela não sai da cana."), ("PAUSE", 0.3), ("V", "A gente só precisa aguentar até o sol nascer.")]),

    dict(cena=14, hold=0.5, punch=["w:chaminé", "w:gritou"],
         segs=[("N", "Aí o arranhão parou."),
               ("PAUSE", 0.4),
               ("N", "Silêncio. / Nem os cachorros lá fora."),
               ("PAUSE", 0.5),
               ("N", "Eu ouvi batidas leves em cima do telhado da cozinha. / E caiu cinza no chão. / Do fogão a lenha."),
               ("PAUSE", 0.4),
               ("N", "Tinha alguma coisa descendo pela **chaminé**."),
               ("PAUSE", 0.5),
               ("N", "Meu avô correu pra cozinha, jogou querosene na boca do fogão e riscou um fósforo. / O fogo subiu pela chaminé."),
               ("PAUSE", 0.4),
               ("N", "E lá em cima, ela gritou. / Um grito fino, de chaleira.")]),

    dict(cena=15, hold=0.9, punch=["w:Sozinha", "w:casa"],
         segs=[("N", "O fogo foi baixando. / Silêncio. / Meu avô soltou o ar, pela primeira vez na noite."),
               ("PAUSE", 0.6),
               ("N", "Aí, do fundo do corredor... a porta do meu quarto da primeira noite abriu. / **Sozinha**. / Rangendo."),
               ("PAUSE", 0.6),
               ("N", "A janela daquele quarto não fechava mais, desde o primeiro arranhão."),
               ("PAUSE", 0.3),
               ("N", "Ela não tinha fugido do fogo. / Ela tinha dado a volta."),
               ("PAUSE", 0.5),
               ("N", "E já tava dentro de **casa**.")]),

    # ---------------------------------------------------------------- CAPÍTULO 5 — O MAIS NOVO DA CASA
    dict(cena=16, chapter=("CAPÍTULO 5", "O MAIS NOVO DA CASA"), hold=0.6, punch=["w:voltou"],
         segs=[("N", "Meu avô apagou o lampião. / No escuro, eu ouvi as unhas no assoalho do corredor."),
               ("PAUSE", 0.4),
               ("N", "Devagar. / Uma unha de cada vez. / Cada vez mais perto."),
               ("PAUSE", 0.4),
               ("N", "E o chiado, cada vez mais perto. / Os espinhos raspando no forro."),
               ("PAUSE", 0.5),
               ("N", "Faltavam quase três horas pro sol nascer. / A gente voltou pra trás do sofá. / Eu tapei a boca com as duas mãos."),
               ("PAUSE", 0.3),
               ("N", "Meu avô colocou dois cartuchos na espingarda... sem fazer barulho nenhum."),
               ("PAUSE", 0.6),
               ("N", "Ela passou direto pelo sofá. / Foi até o quarto do meio."),
               ("PAUSE", 0.4),
               ("N", "Eu ouvi a cama ranger... e ela fungando o meu travesseiro."),
               ("PAUSE", 0.7),
               ("N", "Aí ela **voltou**.")]),

    dict(cena=17, hold=0.7, punch=["w:mim", "w:agulha"],
         segs=[("N", "Os passos pararam do outro lado do sofá."),
               ("PAUSE", 0.4),
               ("N", "Eu senti o cheiro. / Cachorro molhado... e ferrugem."),
               ("PAUSE", 0.5),
               ("N", "Aí duas mãos compridas, de dedo fino demais, com a unha preta, seguraram o encosto."),
               ("PAUSE", 0.4),
               ("N", "E a cabeça dela apareceu por cima. / Devagar. / Olhando pra baixo. / Pra **mim**."),
               ("PAUSE", 1.0),
               ("N", "Ela abriu a boca."),
               ("PAUSE", 0.4),
               ("N", "E lá dentro, no meio dos dentes, dois mais compridos que os outros. / Finos feito **agulha**."),
               ("PAUSE", 0.4),
               ("N", "Descendo na direção do meu pescoço.")]),

    dict(cena=18, hold=1.5, punch=["w:tiro"],
         segs=[("N", "Meu avô se levantou entre nós dois. / E encostou o cano da espingarda na testa dela."),
               ("PAUSE", 0.6),
               ("V", "Você não vai levar o meu neto."),
               ("PAUSE", 0.3),
               ("C", "Vô, não!"),
               ("PAUSE", 0.5),
               ("V", "Fecha o olho, Caio."),
               ("PAUSE", 0.7),
               ("N", "Eu fechei."),
               ("PAUSE", 0.6),
               ("N", "E ouvi o **tiro**.")]),

    dict(cena=19, hold=0.8, punch=["w:leva"],
         segs=[("N", "Quando eu abri o olho, já era dia. / O galo cantava. / A porta da frente tava aberta, balançando."),
               ("PAUSE", 0.4),
               ("N", "No terreiro, a espingarda do meu avô, ainda quente. / E o chapéu de palha dele."),
               ("PAUSE", 0.5),
               ("N", "Um rastro de três dedos ia até o canavial. / E do lado... dois sulcos compridos na terra."),
               ("PAUSE", 0.4),
               ("N", "De calcanhar sendo arrastado."),
               ("PAUSE", 0.9),
               ("N", "Meu avô tinha atirado. / E quem atira... / ela **leva**."),
               ("PAUSE", 0.6),
               ("N", "Nunca acharam o meu avô. / E nenhum bicho do sítio foi atacado de novo.")]),

    dict(cena=20, hold=0.8, punch=["w:janela", "w:avô"],
         segs=[("N", "Isso foi há vinte e nove anos. / Hoje eu tenho um filho. / Ele tem doze anos."),
               ("PAUSE", 0.3),
               ("N", "E esse fim de semana, ele foi pra um acampamento numa fazenda, no interior."),
               ("PAUSE", 0.5),
               ("N", "Ontem, às três da manhã, o meu celular tocou."),
               ("PAUSE", 0.6),
               ("F", "Pai..."), ("PAUSE", 0.5), ("F", "tem alguma coisa arranhando a **janela** do meu quarto."),
               ("PAUSE", 0.7),
               ("N", "E atrás da voz dele... os cachorros da fazenda tinham parado de latir. / Todos ao mesmo tempo."),
               ("PAUSE", 0.7),
               ("N", "Eu abri o guarda-roupa. / Lá em cima, enrolada num pano, tava a espingarda do meu avô.")]),

    dict(cena=21, hold=0.6, end_fade=True,
         segs=[("PAUSE", 0.4), ("N", "E você? / Atirava?"), ("PAUSE", 0.4), ("N", "Segue o Caso Assombrado.")]),
]
