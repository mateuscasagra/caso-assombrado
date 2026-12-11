# Notas de produção (narração)
- ElevenLabs (Starter, sobravam 20.519 caracteres; falas ~1.336). Vozes: N=Dara (Bia), M=Angel (mãe), P=Marcos (pai).
- Duração ~110 s (VEL_VOZ 1.10). Os avisos de "deixa não existe" do --plan vêm do visual.py ainda do exemplo (outro agente).
- Deixas para o sonoplasta: galope crescente e relincho humano no gancho; silêncio de 1 s antes do vidro trincar (C3); respiração na fechadura (C4); sopro seco quando o fogo apaga (C7); casco de ferro caindo após o "shhh" (C9).

# Notas de produção (animação)
- Cenários 100% em código (`cenas.py`): pasto (visto da janela, moldura em primeiro plano), quarto (aceso no flashback / noturno), corredor (janela inteira / estourada), porta da frente (plano baixo), quarto dos pais, varanda com mesa e varal, cozinha noturna (janelão, porta dos fundos, mesa com toalha). Natureza em camadas com lua, cerca de arame, capim que balança.
- Extensão no `visual.py` (sem mexer no `motor.py`): campo `bgs=[(deixa, cenário)]` troca o cenário dentro da cena (cortes de lugar nas cenas 1, 4 e 9).
- A mula (`d_mula`): corpo inteiro, 4 patas com ferradura, cauda, coto de fogo, brasas; galope/passo/parada. Atrás do vidro/cortina na cena 3 (recortada ao vão do janelão); presente desde o 1º quadro nas cenas 0, 2, 3, 5 (na cena 5 já está atrás da porta, com luz de fogo nas frestas).
- Coerência conferida nas folhas: janelas fechadas até a C3; a do corredor estoura na C4 (cacos, abajur cai); vidro da cozinha racha na C3 e segue rachado em C5-C10; só a porta de trás abre; marcas de brasa no piso a partir da C5 e permanecem; o fogo apaga só na C7; mãe com a mesma camisola de flor (C1 até C10), Bia de camisola e descalça sempre; cachorro só na C2; o pai não vê a mãe; chinelos: 2 na C1, 1 na C4; escala: mula maior que a Bia e menor que a porta.
- Texto na tela revisado: "VOCÊ CONTARIA / PRO PAI?" + "CURTE E COMENTA" + "e segue o @CasoAssombrados" (cartão do motor). Sem cartão de título, sem rótulos.
- Conferido com `python ep.py --plan` (sem ATENÇÃO) e `python ../../automacao/folhas_animacao.py` (folhas em build/curadoria_anim/); não foi renderizado o vídeo final.
- Limitações conhecidas: a mãe "ajoelhada" é a mesma boneca menor, sem pés (corte); o rig não tem pose ajoelhada.
