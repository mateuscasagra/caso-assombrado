# Notas de produção — longo "Chupa-Cabra no sítio do meu avô" (animador)

Arquivos: `cast.py`, `cenas.py`, `visual.py` (+ `criatura.py`, copiado do vid-7). `falas.py`, `sons.py` e `motor.py` não foram tocados.

## Validação
- `python ep.py --plan`: 22 cenas, 596,3 s (>= 480 s), sem ATENÇÃO (todas as deixas `w:palavra` do visual existem).
- `python cenas.py` gera 12 cenários em `bg/` (quarto, terreiro dia/noite, curral dia/noite, parede_janela, sala noite/manhã, cozinha,
  quarto_vo, apto, alojamento) + camadas (sofá, poltrona, cocho, cana) + sprites de primeiro plano.
- `python ep.py --frames` (44 quadros) e `--shot N` com quadros nas deixas de cada cena: todos olhados e corrigidos.
- Obs.: o edge-tts falhou na rede do ambiente (certificado). As vozes já estão em `build/vo_*`; para gerar de novo use o CA do proxy
  (`certifi.where` apontando para `/root/.ccr/ca-bundle.crt`).

## Conferência quadro a quadro (regras)
- Objetos presos na mão: lanterna e espingarda são `prop` do rig; celular é `prop="phone"` na orelha; a espingarda no chão, o chapéu e o
  pano são objetos do cenário. O chapéu na cena 19 (Caio) está na CABEÇA (não há prop de chapéu na mão). Não há lata de querosene nem
  caixa de cartucho (não existem como prop): a ação é mostrada pelo gesto e pelo fogo.
- Braço não passa da cabeça: o Caio adulto sobe numa cadeira (`d_cadeira`) para o guarda-roupa; Vô e Caio nunca alcançam acima da cabeça.
- Personagens no chão: pés em y=1195-1235 do plano; deitados (cama) ficam em cima do colchão.
- Cano da espingarda nunca aponta pro rosto do Caio: nas cenas com os dois, o Vô fica à direita do Caio (a arma aponta pra direita/cima).
- Ameaça de corpo inteiro: gancho/cena 1 (silhueta de corpo inteiro atrás do vidro), 4 (silhueta), 5 (curral), 6 (salto da cerca), 10 (pendurada),
  14 (silhueta no telhado), 16 (corredor e cama), 18 (de pé atrás do sofá). Revelação gradual cumprida: silhueta preta com olhos nítidos do
  gancho à cena 4; pele cinza e espinhos na 5 (`espinhos="w:espinho"`); mãos só na 17 (`d_maos`); boca aberta e dentes de agulha só na 17.
- Perigo na tela em 2 s: o gancho já abre com a silhueta e os olhos vermelhos no vidro embaçado, com os riscos no "arranhou".
- Sem cartão de título (`TITULO` vazio, sem entrada "titulo"); rótulo de capítulo vem de `falas.chapter` (canto superior esquerdo, sobre a cena).
- Legenda (y=930) sem rosto: nos close-ups o rosto principal fica acima de y~800; corrigidos os casos da cena 11 (zoom menor) e 15.
  Cartão final: texto num terço (`cta_x=0.27`), Caio no terço direito, sem texto em cima do rosto.
- Câmera sempre em movimento (cam25 com deriva, mão tremida do motor, shake nas pancadas); cortes secos por keyframes de 0,01 s nas deixas.
- Animação viva: piscar/respirar (`vivo`), cana ondulando e invertendo contra o vento (`d_cana`), pêndulo, brasa do fogão, trinco girando,
  porta tremendo com lascas/riscos de luar, cortina voando, baba pingando, cocho afundando e rangendo.
- Acabamento (regra 46): texturas e manchas de tom em tudo, sujeira/rachaduras, várias luzes (lamparina laranja, luar azul, brasa, luz de cidade),
  grade de cor, bloom, neblina baixa; natureza em camadas (céu com estrelas e lua com halo, morros azulados, mata, cana, capim, primeiro plano
  desfocado com paralaxe).

## Limitações conhecidas
- O motor só aceita um `bg` por cena: as trocas de local dentro da cena (3, 4, 6, 7, 11, 14, 15, 16, 19) usam `d_cenario`, que cola o PNG do
  outro cenário no plano (sem paralaxe nem desfoque de fundo nesses trechos).
- `rotulos` do motor não some no corte; a etiqueta "ALTURA DA CAMA" é `d_rotulo` (entre `de` e `some`).
- Cena 13: a cicatriz fica num pescoço desenhado por cima do boneco (`d_cicatrizes`); o relógio de parede é a caixa do cenário + pêndulo animado.
- Cachorros do `d_cachorros` e a criatura de perfil vêm do vid-7 (estilo aprovado); a criatura de frente (cabeça/mãos) é nova (`d_cabeca`, `d_maos`).

## Revisão de 05/12/2026 (refação após reprovação do dono)
- Texto na tela revisado: rótulos de capítulo (falas.py: "CAPÍTULO 1 — A JANELA" ... "CAPÍTULO 5 — O MAIS NOVO DA CASA"), "ALTURA DA CAMA", "FILHO • acampamento",
  "TUM", cartão final ("VOCÊ ATIRARIA?", "CURTE E COMENTA", "e segue o @CasoAssombrados") e legenda: sem erro de concordância, acento ou crase.
- Relógios padronizados em HH:MM (01:40, 00:30, 03:00, 03:12, 03:31; celular "FILHO 03:00"), coerentes com a fala ("Às três da manhã", "Ontem, às três da manhã").
- Cena 20: câmera reenquadrada (cy 830-840, zoom 1,8-2,0); no quadro de 639 s a testa do Caio adulto estava cortada no topo.
- Coerência cena a cena (folhas de `automacao/folhas_animacao.py`): casa parada, sem veículo; porta fechada/trancada de 11 a 18 e aberta na 19 (manhã);
  hora/luz batem com a fala (noite 0-1 e 4-6, manhã 2-3, 7 e 19; 8-18 noite); espingarda/lanterna na mão; chapéu do Vô no chão na 19 e na cabeça do Caio depois; escala Caio/Vô/criatura coerente.
- `python ep.py --plan` sem ATENÇÃO (22 cenas, 658,0 s); `cenas.py`, `--frames` e folhas rodados e olhados (cenas 0, 1, 4, 5, 10, 13, 17, 18, 19, 20, 21 em detalhe).
- Ponto fraco conhecido: na cena 17 o cano da espingarda do Vô cruza na frente do rosto dele (apoiada no ombro), não aponta para o Caio.

## Revisão 2 (curadoria de animação, rodada 1, nota 5,9) — correções feitas em 05/12/2026
- Sofá na frente dos corpos (12, 13, 14, 16, 17, 18): `SOFA` agora é `camada` em d25=0.97 (por cima dos bonecos); só cabeça e ombros aparecem; pés/sombras sumiram. Cena 19: Caio atrás do sofá da manhã, pés no chão.
- Cano da espingarda fora do rosto do Vô: pose `point_r` (mão na altura do ombro, cano sobe pela direita) nas cenas 8, 9, 10, 12-18; sem `agacha` com arma.
- Cena 6: terreiro até o Vô aparecer (porta da cozinha com luz laranja, Caio correndo, criatura longe pulando a cerca); só corta pra cozinha no `w:avô`; Caio e Vô separados.
- Cena 15: Vô e Caio ficam na cozinha/sala; o quarto da primeira noite aparece vazio (janela aberta, cortina, rastro); volta pra sala no "dentro de casa".
- Cena 10: criatura de corpo inteiro de cabeça pra baixo, clara, olhos acesos, perto do rosto do Caio; facho mais aberto + `amb`.
- Cenas 4, 5, 8: `amb` (máscara `amb_luar.png`, gerada em cenas.py) e facho maior: sai do preto; névoa/motes animados (`d_nevoa`); cena 4: manta e espingarda deitada no colo do Vô (`d_colo`).
- Cena 16: breu azul a partir de "apagou" (penumbra 222 + luar azul), Caio com `mao_boca`, close de recarga (`d_recarga`), criatura menos chapada, enquadramento do final sem cortar a cabeça.
- Cena 13 em 7 planos: sofá, porta pulando na dobradiça, Vô, insert do pescoço (`d_cicatrizes` refeito), Caio + parafuso quicando, Vô, Caio, relógio com pêndulo.
- Cena 14: fogo de chamas em três camadas dentro da boca do fogão, brasas, lata de querosene com fio e respingo (`d_lata`), luz laranja sobre o Vô.
- Vô de costas (11, 18): cabelo cinza com fios e dobra da nuca (rig.py `head_back_part`), não é mais bola branca; cena 11 mostra a tranca de madeira (`d_tranca`).
- Cena 19: chapéu com copa, pegadas menores, porta da frente balançando (`d_porta_frente`). Cena 21: Caio recuado 140 px; cartão "VOCÊ ATIRAVA?" alinhado com a voz ("Atirava?").
- Texto da tela revisado de novo. `--plan` sem ATENÇÃO (658,0 s).
- Ficou de fora: lata/cartucho como prop de mão do rig (são desenhos); cena 3 (riscos/rótulo) e 20 (pip) sem mudança; a porta da frente da cena 19 aparece só como folha estreita à esquerda.
