VEREDITO: APROVADO
NOTA GERAL: 7.2
RESUMO: Os erros de coerência da rodada 1 foram corrigidos (sofá na frente dos corpos, cena 6 no terreiro, cano fora do rosto, lampião apagado, mãos na boca, porta pulando, fogo em chamas, "Atirava?" igual na voz e no cartão), e as cenas escuras agora leem a ameaça. Restam polimentos (avô de costas ainda uma bola azulada, cena 15 com avô sobre fundo do quarto, cena 19 sem a porta aberta legível); nenhum é bloqueante por si só.

Verificado: `--plan` sem ATENÇÃO (22 cenas, 658,0 s), `cenas.py`, `--frames`, `folhas_animacao.py --voz-falsa` (22 folhas, todas abertas). Obs.: os tempos das folhas usam voz falsa (duração menor), por isso diferem dos segundos reais.

CENAS:
- cena 0 · nota 7.5 · OK. Silhueta com olhos vermelhos na janela em 1 s; "CAPÍTULO 1 / A JANELA" e 1997 legíveis.
- cena 1 · nota 7.0 · OK. Cortes variados, vidro vazio e embaçado no fim.
- cena 2 · nota 7.0 · OK. Cana viva, galinhas no chão.
- cena 3 · nota 6.0 · OK com ressalva. Rótulo "ALTURA DA CAMA" ainda aponta faixa estreita; os três riscos e pelos pouco legíveis.
- cena 4 · nota 6.5 · OK. Espingarda no colo do avô agora visível; terreiro escuro mas legível (casa, silhueta, facho, névoa).
- cena 5 · nota 7.0 · OK. Corpo inteiro com espinhos e olho vermelho legíveis desde 163 s; Caio visível.
- cena 6 · nota 7.0 · OK. Caio no terreiro com a porta da cozinha laranja ao fundo; só corta para a cozinha quando o avô aparece e puxa. Coerente com a fala.
- cena 7 · nota 6.0 · OK com ressalva. Terra amassada ainda parece "costela"; pegada pequena.
- cena 8 · nota 6.5 · OK. Cocho, dois personagens, cachorros e arma legíveis; close da pegada com lanterna.
- cena 9 · nota 6.5 · OK. Cocho, cachorros e baba na nuca legíveis.
- cena 10 · nota 7.5 · OK. Criatura de corpo inteiro, de cabeça para baixo, olhos vermelhos a um palmo do rosto do Caio; resolvido.
- cena 11 · nota 6.5 · OK. Tranca de madeira visível, riscos na porta; avô de costas ainda é uma bola azul-acinzentada com poucos fios.
- cena 12 · nota 7.0 · OK. Só cabeças acima do sofá (escondidos atrás); cano sobe pela direita, fora do rosto.
- cena 13 · nota 7.0 · OK. Porta pulando e parafuso em 358 s aparecem; vários planos, relógio com pêndulo 03:12.
- cena 14 · nota 7.0 · OK. Fogão com chamas e brasas, lata de querosene com fio de líquido, garra na chaminé, criatura no telhado.
- cena 15 · nota 6.0 · OK com ressalva. Quarto vazio com janela aberta e rastro em 418 s (bom). Em 412–415 s o avô aparece em close sobre o fundo do quarto, o que ainda sugere que ele está no quarto.
- cena 16 · nota 6.5 · OK. Breu azul depois de "apagou", Caio tapa a boca, close da recarga com os cartuchos, criatura no quarto fungando; cena escura mas legível.
- cena 17 · nota 7.5 · OK. Revelação em ordem (mãos, cabeça, boca com dentes); cano fora do rosto.
- cena 18 · nota 6.5 · OK. Criatura grande atrás do avô, preto no tiro; cano aponta para o peito dela, não para a testa; avô de costas ainda é bola.
- cena 19 · nota 6.0 · OK com ressalva. Terreiro de manhã com espingarda, chapéu e rastro de três dedos; a porta da frente aberta e balançando não é legível (só sala de manhã em 512 s); dois sulcos pouco visíveis.
- cena 20 · nota 6.5 · OK. Caio adulto e filho coerentes, cadeira para o guarda-roupa; texto do pip ("FILHO • acampamento") minúsculo.
- cena 21 · nota 7.0 · OK. Cartão "VOCÊ ATIRAVA?" alinhado com a voz ("Atirava?"); rosto inteiro no quadro; texto correto.

Nenhum erro de português encontrado nos textos de tela (rótulos, cartão final, relógios 01:40, 00:30, 03:00, 03:12, 03:31).

CORREÇÕES RESTANTES (nenhuma bloqueante; da mais relevante à menos):
1. cena 15, 412–415 s: avô em close sobre o fundo do quarto da primeira noite → trocar o fundo desse close por sala/cozinha ou mostrar o avô de costas olhando para o corredor (visual.py cena 15, `d_cenario` do trecho "quarto da primeira noite"). Hoje isso se lê como o avô dentro do quarto.
2. cenas 11 e 18: avô de costas continua uma bola azul-acinzentada → cabelo grisalho com mechas e dobra da nuca em tom quente (rig.py `head_back_part`), um pouco mais escuro que o fundo.
3. cena 19, 512 s: a "porta da frente aberta, balançando" não aparece → mostrar o vão da porta com luz do dia e a folha balançando (`d_porta_frente`), com o Caio atrás do sofá; reforçar os dois sulcos (calcanhar arrastado) ao lado do chapéu.
4. cena 18: cano aponta para o peito da criatura, não para a "testa" → subir o ângulo do `prop` da espingarda para a cabeça dela.
5. cena 3: rótulo "ALTURA DA CAMA" e riscos → mostrar três riscos largos na madeira com pelos cinzentos e lascas.
6. cena 20: pip do filho com texto minúsculo → aumentar a legenda do pip ou removê-la.
7. cena 7: terra amassada em forma de "costela" e pegada de três dedos pequena → silhueta de corpo deitado com textura de terra úmida; pegada maior.

LIMITAÇÕES ACEITÁVEIS:
- Lata de querosene e caixa de cartucho como desenhos do cenário e não como prop do rig, desde que o gesto seja legível (cena 14 está).
- `d_cenario` sem paralaxe nas trocas de local.
- "ALTURA DA CAMA" como `d_rotulo` e rótulo de capítulo do motor.
- Criatura de perfil e cachorros herdados do vid-7; criatura escura/de silhueta nas cenas de breu (16).
