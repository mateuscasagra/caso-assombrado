# Notas de produção (narração) 2026-12-11_longo
- Motor ElevenLabs (cota ok: 15.840/40.000 usados antes). Narradora Duda = Dara; pai = Marcos; mãe = Lucinda; Caíque = Weverton tom 1.19; voz de fora = FM (mãe), FP (pai), FN (Nola, tom 1.3), stability alta.
- Duração do plano: ~752 s (12:32), acima da meta de ~540 s e acima do mínimo de 480 s. Cena 5 cortada para dois ecos (mãe e pai ao telefone); cena 6 começa direto na Nola sonâmbula.
- Chapters: o CAPÍTULO UM entra no começo da cena 1 (o roteiro pedia 0:42; o motor marca no início da cena).
- Deixas para o sonoplasta: assobio (dá, dá, dá-dá, dá, dum) nas cenas 2 e 8, nota extra de menino no fim; clique no corredor (fim cena 2); estalo da mola da lona (cena 3); batidas na porta (cena 5, três e três mais altas, depois tap educado); telefone tocando (cena 5); batidas em todas as paredes e silêncio (cena 5); tap contínuo na lona e batida seca no vidro (cena 6); rangido de dedo no vidro (cena 6, D U D A); voz de fora (FM, FP, FN) com reverb e 1 s de atraso.
- visual.py/sons.py ainda trazem as deixas do modelo (w:surpresa, w:sua, w:corre...): precisam ser reescritos para as cenas 0 a 8 deste episódio, com as palavras das falas.
- Sem onomatopeia nas falas (batidas, clique, tap ficam só em sons.py).

# Animação (agente animador) 2026-12-11_longo
Arquivos: `cast.py` (Duda, Nola de maria-chiquinha, Caíque, pai, mãe, família do Caíque, família nova), `cenas.py` (quarto da Duda, quarto dos pais, sala; insertos: sala de manhã, rua de dia, rua à tarde, 3 janelas, relógio da cozinha, pais_full, fundo do título), `visual.py` (cenas 0 a 8 + título; desenhos animados: lona com luz do poste e sombra, relógio digital e de parede, porta, orvalho com letras CAÍQUE/DU/DUDA, recortes e folha da pasta, armário, caçarola etc.). Pequenos ajustes locais em `chars.py`/`rig.py` (cabelo "chiquinha"); `motor.py` intacto.
Conferido nos quadros (`python ep.py --frames`, montagens de ~10 momentos por cena):
- A coisa nunca é vista: só a sombra alta e fina na lona (cenas 2, 3, 6, 8: já na cena no primeiro quadro, atrás do pano e da cortina, nunca "surge"; na 5 entra andando pelo lado da janela só no fim; fresta sob a porta na 5). Quando a lona sobe, o vidro fica embaçado com clarão laranja (nada atrás).
- Estado coerente: lona fechada com cadeado até a Cena 3 (aberto e balançando depois da chave); sobe sozinha (mola) e desce quando Duda puxa o cordão; sala de manhã com lona recolhida; relógios 2:51 -> 3:01 (parede) -> 4:12/5:30 (cozinha) batem com a fala; o carro da Cena 7 está parado (Caíque olha pelo vidro de trás); chaveiro do pai com vão na mesinha (Cena 2) e aberto na mesinha de centro (Cena 8).
- Escala: carro e caminhão menores que a casa em perspectiva; adultos > crianças (Nola 470, Duda 620, pai 760).
- Objetos presos na mão: chave (prop), tacos, fone do telefone, travesseiro no peito da Nola, pasta no colo da Duda, caçarola nos braços do pai. Atores no chão ou atrás da frente da cama/sofá (camadas extraídas do próprio cenário).
- Texto na tela revisado: título "TODA NOITE, ÀS 3:03, ALGO PASSA ASSOBIANDO / O ASSOBIADOR / NUNCA OLHE PARA FORA"; recortes ("CARRO BATE EM POSTE NA RUA DOS IPÊS", "INCÊNDIO DESTRÓI CASA NO FIM DA RUA", "MORADORES SE REÚNEM EM FESTA DO BAIRRO"); folha "Quem olhou / O que a rua ganhou" com as linhas da fala; CTA "VOCÊ OLHARIA?" num terço (cta_x=0.3) e Duda no outro.
- Acabamento: textura/variação de cor em todo objeto, abajur quente x luar azul x poste laranja, bloom, grão, neblina e árvores em camadas na vista da janela, câmera sempre em movimento, cortes secos a cada 2-6 s, atores vivos (respiração, piscar).
Limites conhecidos: chão plano (d=1) nos cenários, então sem desfoque de profundidade; a paralaxe vem das camadas de primeiro plano e do dolly. O rótulo "CAPÍTULO UM" aparece no início da cena 1 (0:15) e há um cartão de título (cena "titulo" no falas.py): ambos vêm do falas.py, que o animador não altera.

# Animação r1 (refação após o painel de curadores, 2026-12-10)
Conferido nos quadros (fr.py por tempo + folhas_animacao.py; ep.py --plan sem ATENÇÃO; cena "titulo" removida de visual.py e sons.py; rótulo do cap. 8 = "DEPOIS DO ÚLTIMO TOM" em falas.py):
- Cena 0: abre com a sombra alta passando na lona da janela do quarto (visível desde o 1o quadro), depois o relógio 2:51.
- Cena 1: janelas de cozinha (azulejo, pia), quarto e banheiro (pequena e alta, banheira) em planos longos o bastante p/ aparecerem; travesseiro com tecido/dobras/costura e mãos agarradas; câmera sem cortar cabeças.
- Cena 2: lona sem sombra até "A luz do poste"; a sombra entra andando pela direita (32,5-40,6 s); mão sai do cobertor e o indicador sobe até a boca, close de ~4 s.
- Cena 4: cortes a cada 2-4 s (pai, Duda, Caíque, lábios, ombros); tacos com cabeça larga; pai e mãe afastados p/ não cobrirem rostos.
- Cena 5: Caíque atrás do pai (z-order), planos de porta tremendo, corredor, parede e teto com poeira grande; sombra já presente (sliver no canto da lona) desde o início.
- Cena 6: Nola sonâmbula com a sombra baixando até o rosto dela, mão perto do cordão; vão da porta com Duda em primeiro plano, armário de quarto (sem planta), pai ajoelhado com pasta + caneta nas mãos, mão no rosto e alívio; CAÍQUE / DU letra a letra, manga apaga, letras voltam, D-U-D-A letra a letra (traço fino).
- Cena 7: pasta fina com elástico (no armário, no colo e vista de cima), papel envelhecido com vinheta e luz de abajur, texto inteiro no quadro, linha "Caíque" em tinta azul fresca escrita da esquerda p/ direita, planos intercalados com a Duda, mão na boca, mãe inteira na porta.
- Cena 8: pasta (com elástico) debaixo do braço do pai; menina menor e mais longe; sombra caminhando desde o assobio; Nola inteira no tapete; cartão final num terço, Duda no outro.
- Texto na tela revisado: "DEPOIS DO ÚLTIMO TOM", recortes, folha ("Quem olhou" / "O que a rua ganhou"), "VOCÊ OLHARIA?".
