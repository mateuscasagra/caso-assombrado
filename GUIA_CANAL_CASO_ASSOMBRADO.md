# Guia do canal Caso Assombrado

Manual completo para produzir episódios do canal **Caso Assombrado** (@CasoAssombrados): o que o canal é, o estilo visual e sonoro, os personagens, o pipeline em código e as regras que o dono do canal já aprovou ou reprovou.

Atualizado em 03/12/2026 (automação com agentes, limpeza para `lixo/`, piloto abolido; motor 2.5D em `vid-12/`). Primeira versão em 29/11/2026, depois do Ep. 3 "O Assobiador".

> **Para o Claude (ou qualquer pessoa) que for continuar o canal:** leia este guia inteiro antes de começar um episódio. O modelo atual é o **`vid-12/`** (motor 2.5D aprovado). Para um episódio novo, copie a pasta e reescreva `SHOTS`, o elenco (`cast.py`) e os cenários (`bgs.py`/`cenas*.py`). Todo o resto (animação, legenda, áudio, mixagem e render) já funciona e foi aprovado.

---

## 0. Automação do canal (decisão de 03/12/2026)

O dono quer o canal rodando sozinho, com agentes especializados, mesmo com o PC desligado. Fluxo aprovado:

1. **Mineração (antes de todo roteiro):** um agente para os resultados do canal (o que deu certo e errado), um para a **retenção de cada vídeo** (onde o público sai; é o dado mais importante, mostra gancho fraco) e um para a **concorrência americana** (temas que mais rendem). Base da concorrência: `pesquisa/canais_gringos_novos.md` (busca já feita; atualizar em cima dela).
2. **Roteirista:** escolhe o tema com os dados e escreve.
3. **Curadoria cega:** o texto vai para **3 agentes sem contexto do projeto**. Cada um dá **nota (0 a 10)**, **retenção estimada (%)**, o **ponto onde a retenção cai** e **um ajuste sugerido**. O roteirista aplica o que fizer sentido.
   - **Descarte:** média das notas **< 7** ou **2 dos 3 curadores abaixo de 6**. No máximo **2 rodadas** de revisão; se não passar, descarta e começa outro roteiro.
   - As estimativas ficam registradas junto com a retenção real depois da publicação, para calibrar os curadores.
4. **Produção:** narração primeiro (o resto depende do tempo da voz); depois **som** e **animação** em paralelo; **capa/título/descrição** em paralelo desde o roteiro aprovado. Depois montagem e render, controle de qualidade automático (checklist deste guia, regra 46, volumes) e fila de publicação.
5. **Sem piloto e sem revisão do dono** (o dono não vai mais revisar). O controle de qualidade automático substitui o piloto.

**Meta de monetização (decisão do dono, 04/12/2026): monetizar em 3 meses, até 04/03/2027** (1.000 inscritos e 4.000 h de longos). O dono acompanha num painel de métricas no PC dele. Para chegar lá: **10 inscritos por dia**, **4 longos por semana** com **2.500 views válidas** cada e **36% de retenção (% vista)**. Os números ficam em `automacao/config.json` (`meta`). A mineração das 02:00 grava a posição em `dados/META.md` (`automacao/meta.py`), e todos os agentes leem esse arquivo e atacam o gargalo do dia. Se o dono mandar um export do painel, salve em `dados/meta/painel_<data>.json` e rode `python automacao/meta.py --painel <arquivo>`.
- **Posição em 04/12/2026:** 5,4 inscritos/dia (54% da meta, todos vindos de Shorts); longos com **14 views válidas** cada (0,6% da meta) e 25% de % vista. Gargalo: **ninguém chega nos longos** (41 views no total, só 1 vinda da busca e nenhuma da página inicial). Os longos perdem 30–43% do público nos primeiros 8 s. Shorts: ~1.000 views cada e 6 inscritos a cada 1.000 views.
- **O que mudou por causa da meta:** (1) longo vem antes de Short na produção; (2) o longo é, de preferência, a versão completa de um Short que foi bem; (3) **Shorts são o motor de inscritos** (correção do dono, 04/12/2026: todos os inscritos vieram dos Shorts, e quem se inscreve passa a ver os longos no feed de inscrições e na página inicial). Por isso **nenhum Short vira trailer**: cada um é escolhido e escrito para viralizar e converter em inscrito (história completa, tema dos que deram mais inscritos por 1.000 views, fim com a pergunta + "segue o Caso Assombrado"). A ponte para os longos é só passiva: no Studio, o dono põe em todo Short o **último longo no ar** como "vídeo relacionado" (campo `relacionado` na fila); (4) longos de 9–10 min com abertura sem cartão de título e primeiro mistério antes de 30 s; (5) capa e título dos longos pensados para a página inicial.

**Metas e agenda (horário de Brasília):**
- **Vídeo longo:** 4 por semana, **segunda, quarta, sexta e sábado às 19:00** (decisão do dono de 04/12/2026, à noite; antes eram 3, seg/qua/sex). Mínimo **8 min, mirando 9–10 min**, com **36% de % vista**. Formato **padrão do YouTube: horizontal 16:9, 1920x1080**.
- **Short:** 1 por dia, todos os dias. Às **19:00**; nos dias de vídeo longo, às **11:00**. Vertical 1080x1920, feito do zero (seção 7).
- **Publicação automática:** upload agendado (privado com hora marcada), o YouTube publica sozinho. A rotina produz com pelo menos 1 dia de folga.
- **Alerta:** se a meta do dia não for batida (por exemplo, o limite do Claude acabou), o dono recebe **e-mail**. Quem checa é um vigia independente do Claude, porque sem limite o Claude não consegue avisar.
- **Observador do limite (pedido do dono, 05/12/2026):** quando o limite do Claude acaba no meio da rodada, o observador (GitHub Actions, a cada 30 min) percebe que a rodada parou de dar sinal e religa a rotina assim que o limite virar; ela continua de onde parou (`canal.py faltando` inclui as vagas de hoje pela metade). A rotina dá sinal de vida com `canal.py rodada inicio|passo|fim`. O Claude local, no PC do dono, só faz vídeo quando o dono pedir explicitamente.

**Infraestrutura (montada em 03/12/2026, ainda desligada):** tudo em `automacao/` (passo a passo em `automacao/LEIA-ME.md`). Roteiro do dia: `automacao/ORQUESTRADOR.md`. Agentes: `.claude/agents/` (o `curador` roda com `omitClaudeMd: true` para ser cego de verdade). Fila: `fila/<data>_<tipo>.json`. Episódios da automação: `eps/<data>_<tipo>/`. Render e upload no GitHub Actions (Windows, por causa das fontes do motor). Vigia às 21:00 por e-mail. **Modelo dos episódios (04/12/2026):** a pasta `modelo/` traz o motor 2.5D do vid-12 em `motor.py`, agora nos dois formatos (Short 1080x1920 e longo 1920x1080, em `config_ep.py`), e o episódio dividido por agente: `falas.py` (narrador), `sons.py` (sonoplasta), `visual.py` + `cast.py` + `cenas.py` (animador), `make_thumb.py` (capista), ligados pela chave `cena`. O `ep.py --plan` confere se toda deixa `w:palavra` existe na fala. Vem com o exemplo "O Outro" nos dois formatos (no 16:9, o cenário `sala16`). `canal.py preparar <id>` copia o modelo para `eps/<id>/`. As vozes do ElevenLabs ficam em `eps/<id>/voz_cache/` e vão para o git (o render não paga de novo). No 16:9, chamada final e texto da capa num terço e o personagem no outro: nada de texto em cima de rosto. **Já configurado:** GitHub (repositório e Secrets do YouTube; a mineração das 02:00 roda), Google Cloud. **Publicação (decisão do dono, 04/12/2026):** sem auditoria da API do YouTube. Os vídeos sobem como **privados** e o dono agenda/publica cada um à mão no YouTube Studio. Não proponha a auditoria de novo. **Etiqueta de IA (pedido do dono, 04/12/2026):** todo vídeo sobe **sempre** marcado como conteúdo alterado ou sintético (`containsSyntheticMedia = True` no `publicar.py`; o item da fila ganha `etiqueta_ia: true`). Nunca desligue. Para marcar vídeo antigo: `python automacao/publicar.py ia <id>` ou `ia todos`. **Teste A/B (04/12/2026):** todo longo sai com 3 capas (`capa_a` ameaça, `capa_b` momento do susto, `capa_c` dilema) e 3 títulos casando com cada uma (`titulos_ab` na fila); A sobe com o vídeo e o dono põe B e C no "Testar e comparar" ao agendar. Shorts: 1 capa e 1 título (o teste não existe para Shorts). **Pendente (dono):** ligar o GitHub à conta do Claude, configurar o ambiente da nuvem, conferir os Secrets de e-mail; depois, criar a rotina das 04:00 e definir `inicio_automacao`.
- **Cuidado ao limpar:** o motor importa `testes_voz/colab/roteiro_de_md.py` e lê a chave em `testes_voz/elevenlabs/`. Antes de mandar algo para o `lixo/`, procure com `grep` se algum `.py` usa aquele caminho.

**Limpeza (03/12/2026):** tudo o que era descartável foi para **`lixo/`**, no mesmo caminho relativo (ver `lixo/LEIA-ME.md`). Nada foi apagado. Foram para lá: caches de render (`build/` menos as vozes), prévias `_*.jpg`, pilotos, `_bench_orig/`, as amostras de `testes_voz/`, `minhavoz.mp4`. **Ficaram em `testes_voz/`** o `colab/roteiro_de_md.py` (o motor importa) e a chave `elevenlabs/.chave_elevenlabs.txt` (o motor lê; nunca vai pro git). **As vozes em cache (`build/vo_*`, `build/el_*`) ficaram**, porque as do ElevenLabs custam caracteres e são reaproveitadas. Daqui pra frente, coisa descartável vai para `lixo/`, nunca é apagada.

---

## 1. O canal

- **Nome:** Caso Assombrado
- **@:** @CasoAssombrados
- **Slogan:** "casos reais de terror do Brasil • animados"
- **Criado em:** 28/11/2026
- **Formato:** YouTube Shorts verticais 1080x1920 a 30 fps, normalmente com **até 2:30** (o Ep. 3 foi liberado até 3:00).
- **Conteúdo:** histórias de terror (casos reais brasileiros, lendas e creepypastas adaptadas) contadas como **animação de bonecos palito** sobre cenários escuros.
- **Referência de estilo:** o canal StickBait (animações de terror regional em inglês e espanhol). Ele deve ser seguido **fielmente**: bonecos de cabeça grande e redonda, contorno grosso e olhos expressivos, sobre fundos escuros e "realistas"; legendas palavra por palavra; cartão de título com moldura dourada; rótulo "CAPÍTULO" no canto superior esquerdo. Há frames de referência em `ref/` (`s0.png`, `s300.png`, `thumb.png`, `sb_*.webp`).
- **Público:** Gen Z brasileira e mais novos. Os temas precisam ser coisas que esse público **conhece**. O dono rejeitou casos pouco conhecidos (Operação Prato) e lendas de gerações mais velhas.

### Episódios feitos

| # | Pasta | Tema | Duração | Observação |
|---|---|---|---|---|
| Piloto | `piloto_varginha/` | O ET de Varginha (1996) | 2:29 | Bonecos parados (imagens estáticas). Pipeline antigo. |
| 2 | `ep2_charlie/` | Charlie Charlie (2015) | 2:13 | Primeiro com **animação de verdade** (rig de esqueleto). |
| 3 | `vid-3/` | O Assobiador (creepypasta r/nosleep, u/Grand_Theft_Motto) | 2:46 | **Pipeline mais atual e completo, use este como modelo.** Cenários 100% em código. |
| 4 | `vid-4/` | E se você fosse VIGIA NOTURNO com regras estranhas? (original) | 7:10 | **Primeiro vídeo longo**, horizontal 16:9, formato "E se...?". Versão 2 com feedback do dono: protagonista mulher ("novata"), faxineiro misterioso, mentira, final em casa com a mãe macabra. 89 cenas; render do zero ~55 min. Roteiro em `vid-4/roteiro_vigia.md`; capa em `make_thumb.py` (1280x720). |

| 5 | `vid-5/` | E se você chegasse em casa mais cedo... e ouvisse a SUA voz conversando com a sua mãe? (original, "O Outro") | 6:28 | **Renderizado** (`vid-5/caso_assombrado_o_outro.mp4`, capa `capa_o_outro.jpg`, descrição em `caso_assombrado_o_outro_DESCRICAO.txt`). Tema imitador/doppelgänger: ele aprende a ser você e ocupa os pedaços da vida onde você não está, até a mãe perguntar "Quem é você?". Ideia anterior (senha da família por causa de voz clonada) foi **recusada**: premissa forçada ("não é nada com nada"). Primeiro episódio com voz do ElevenLabs. |

| 6 | `vid-6/` | O Monitor (creepypasta "My job is watching a woman trapped in a room", r/nosleep, autor não encontrado) | 6:01 + 4 Shorts | Longo 16:9 em 1ª pessoa (Thomas, narrador Paulo Becker; Sr. Salomão = Victor Hugo, ElevenLabs). Piloto aprovado de primeira ("ficou perfeito"). **Primeiro com Shorts verticais feitos do zero** (`ep6s.py` + `bgs_v.py`). |

| 7 | `vid-7/` | O Chupa-Cabra (1997, o sítio do meu avô) — original | 0:48 | **Teste de Short curto** (pedido de 01/12/2026, depois da análise de crescimento): 9 cenas, gancho com "1997" e final em loop (termina em "...em mil novecentos e noventa e sete"). Vertical nativo, `ep7.py` montado do motor do `ep6s.py` (`build/_faz_ep7.py` + `build/_ep7_bloco.py`). Novos: bichos e criatura desenhados no mundo (`dict(desenho="galinha"/"cabra"/"cachorros"/"criatura"/"olhos_longe")` na lista de atores), sons `latidos` e `chiado`, chapéu `palha`, `bigode=cor`, prop `espingarda`, poses `mira_alto` e `empurra`, `VEL_VOZ=1.10` (atempo sem mudar o tom + corte do silêncio no fim de cada fala). Narrador Paulo Becker, avô Victor Hugo (ElevenLabs). |

| 8 | `vid-8/` | A Loira do Banheiro — com o **apresentador fixo Seu Tião** | piloto 0:40 | Pedido de 01/12/2026: criar um personagem que apresente as histórias, pra criar comunidade e não parecer IA. **Seu Tião:** caipira de chapéu de palha, capim na boca (`capim=True`), barba e bigode brancos, camisa xadrez, caneca esmaltada (`prop="caneca"`), sentado no banquinho (`senta_frente`/`senta_conta`) na frente da lareira de pedra (`bg/lareira`). Abre SEMPRE com "Ocê já ouviu falar na...?" e fecha o vídeo. Voz: Moutella (ElevenLabs), que também narra a história ("N"). Efeitos novos no `ep8.py`: fogo em camadas com faíscas e fumaça (`fogo`), luz do fogo tremendo (`luz_fogo`), sombra dançando na parede (`sombra_parede`), transição entrando no fogo, descarga com redemoinho (`descarga`), porta da cabine tremendo (`porta_cabine`), espelho com reflexo do rosto e névoa (`espelho`), lâmpada fluorescente piscando (`fluor`). Júlia = voz Aninha. |

| 9 | `vid-9/` | A Noite do Apagão (original): apagão, alerta da Defesa Civil, o vizinho Seu Gerson no portão, o filho fugitivo dentro da casa | 13:10 | Longo 16:9, 102 cenas, 12 capítulos com relógio. Piloto refeito 2× por causa do susto do cabide (regras 43 e 44). Render do zero ~2 h. Capa `capa_noite_do_apagao.jpg`, descrição em `caso_assombrado_noite_do_apagao_DESCRICAO.txt`. |

| 10 | `vid-10/` | O Pedido das 3 da Manhã (original): motoboy, pedido pra endereço que não existe, cliente "Sem nome" | 0:50 | 2º teste de Short curto. Motor do Ep. 9 em vertical (`ep10.py`, `cenas10.py`). Novos: app de entrega fictício "LEVA JÁ" no celular (`app`: novo pedido, pedido, GPS, chat com "digitando..."), capacete de moto vermelho (`hat="moto"`), moto de frente/de costas (`moto`), poste falhando, mato mexendo, rosto no retrovisor, `cta_short` ("VOCÊ VIRARIA?"). Mensagens do cliente com voz sussurrada (Will, `[whispers]`). Render ~12 min. |

| 11 | `vid-11/` | Piloto 2.5D (motoboy do Ep. 10) | 0:10 | Motor otimizado + 2.5D (ver "Mudança para animação de verdade"). Aprovado pelo dono em 03/12/2026 ("gostei"). |

| 12 | `vid-12/` | Short do Ep. 5 "O Outro": gancho + capítulo 1 (até "E você corre") + chamada | 1:28 | **1º Short inteiro no motor 2.5D** (03/12/2026), **aprovado pelo dono de primeira ("ficou excelente")**: daqui pra frente, Shorts e episódios novos saem no 2.5D. `ep12.py` (cópia do motor do vid-11) + `cenas12.py` (corredor e cozinha verticais em camadas). Vozes do cache do vid-5 (`build/el_*` copiados, mesmos `EL_VOZES`): só o final gastou ~90 caracteres. Final pedido pelo dono: pergunta "O QUE VOCÊ FARIA?" + "assista o vídeo completo no canal". Render do zero: **8 min 40 s** para 87,7 s. Capa `capa_o_outro_short.jpg` (`make_thumb_short.py`), descrição em `caso_assombrado_o_outro_short_DESCRICAO.txt`. |

**Recursos novos do Ep. 9 (`vid-9/`):**
- Cenários com acabamento de materiais em `cenas9.py` (quarto, corredor) e `cenas9b.py` (sala noite/dia com o telefone bege e a estante, cozinha + camada do balcão, portão + camada da grade, quarto da mãe, banheiro fechado/aberto, porta do banheiro, capela, hospital). Objeto na frente do ator vira **camada** (`dict(layer="po_grade")`).
- `breu` (casa sem luz): escuridão com luzes que **seguem o ator** (vela na mão `VM(i)`, tela do celular `CEL_LUZ(i)`), chama tremendo, `buracos` fixos (luar). A luz troca de lado sozinha quando o ator está virado (`flip` ou andando pra esquerda).
- `telefone` (bege, de disco): toca, fone fora do gancho, uma mão preta tira/devolve o fone, disco girando por dígito (`disco1/9/0`). `gaveta`, `fosforo` (falha/quebra/acende), `macaneta` (gira devagar e trava), `fresta` (luz embaixo da porta com os pés parados), `notas` (cantiga), `vulto_estante`, `viatura` (luz vermelha/azul), `carro_pm` (só aparece pela grade), `cobertor`, `tv` (jornal com tarja PLANTÃO), `lagrimas`.
- Cartões: `celular` (compartilhamento por proximidade + **foto renderizada de outro ângulo**, `FOTOS`, com `de_cima` e flash), `bateria`, `bilhete` (letra tremida, linhas na deixa), `pip` (janelinha da ligação com a mãe no hospital), `xicaras`, `tint` (memória em sépia), `bg_troca` (troca de cenário no meio da cena), relógio do capítulo pequeno embaixo do rótulo (`clock_y`, `clock_s`).
- Vozes ElevenLabs: narrador Paulo Becker, Gerson = Moutella (também lê o bilhete), mãe = Lucinda, você = Weverton, professor = Marcos, PM Ribeiro = Thiago, atendente = Christine, jornal = Tatiana, cantiga = Will (suspense) com `[whispers]`. Trilha triste (`triste=True`) no final.
- Poses: `agacha`, `agacha_fone`, `abraca_joelhos`, `senta_chao`, `chora` (abaixar com `lift=-0.19*h`). Props: `vela`, `manivela`, `fone`, `bala`, `bilhete`. Roupas: `colete` (PM), `scrub` (enfermagem).
- O cache da cena agora depende só dos PNGs que ela usa (não re-renderiza tudo quando um cenário muda).
- Durante render longo, peça pro app manter o PC acordado: o primeiro render do piloto ficou parado 3 h porque o PC suspendeu.

**Recursos novos do Ep. 6 (copie de `vid-6/` quando precisar):**
- `feed`: a câmera de um cômodo ao vivo **dentro do monitor** da cena (atores próprios, horário, REC). `camhd`: a mesma câmera em tela cheia, em cores (não o verde do `cctv`).
- Contraplano `sv_frente`: o personagem de frente, visto de trás dos monitores, com a luz da tela no rosto (camadas `svf_luz` + `svf_frente`).
- `deitada=90` (boneco deitado), `pinta=True` (braço pincelando), `cams=[(tempo, (zoom, centro))]` (cortes secos dentro da cena), `rotulos` (etiquetas amarelas em objetos), `porta_qr`, `quadros_sofa`, `palavras`/`revela` (palavras escondidas nas pinturas acendendo uma a uma), `luz_botao`/`luz_verde`, `led_fixo` (LED da câmera do teto).
- Prop `mao_boca`: mão aberta grande tapando a boca (a mão normal some no rosto grande). Poses novas: `senta_boca`, `inclina`, `digita`, `pinta`, `cabeca_baixa`. Personagens novos: `terno=cor` (gravata), `macacao=True`, `estampa=cor`, chapéu `capuz_mascara`.
- **Close-up e legenda:** no 16:9 a legenda fica em y=958. Em close de rosto, centralize a câmera **abaixo** do rosto (cy ≈ 0,53–0,58) para a cabeça subir e a legenda cair no peito.
- **Shorts do zero (`ep6s.py`):** usa o MESMO `SHOTS` do longo (mesmas falas, vozes do cache, sem gastar caracteres) e leva cada ator e câmera para cenários verticais desenhados em pé (`bgs_v.py`, mapa `MAPAS` por cenário). Alvos que são objetos (monitor, botões, câmera do teto) vão direto pro objeto vertical (`ALVOS`). Render: `EP6_SHORT=N python ep6s.py` (cache em `build_s/`, vozes em `build/`).

### Vídeos longos "E se...?" (decisão de 29/11/2026)

- **Formato:** o dono quer também vídeos **longos (mais de 3 min)** no formato "E se...?". É uma premissa que vai crescendo, narrada em "você", com o terror brasileiro do canal (lendas, lugares do dia a dia, histórias de regras).
- **Referências:**
  - "E se você fosse IMORTAL desde a PRÉ-HISTÓRIA?" (canal E Se Você…): ritmo e tom seco.
  - Short "Se o seu irmão perguntar o seu nome… MINTA" (Souzeira): gancho com a regra, detalhes concretos, pista plantada que volta no fim, final em aberto com pergunta.
- **Proporção: HORIZONTAL 16:9 (1920x1080, 30 fps)**, decidido pelo dono em 29/11/2026. Vídeo com mais de 3 min não entra no feed de Shorts, então os vídeos longos são horizontais. Os Shorts continuam verticais 1080x1920.
- **Pipeline 16:9 (`vid-4/`):** use como modelo para os próximos vídeos longos.
  - **Tela e mundo:** `ep4.py` renderiza em 1920x1080, sobre um mundo de câmera de 2304x1296.
  - **Legenda:** `CAP_Y = 958`, até 4 palavras / 26 letras por grupo.
  - **Capítulo e marca d'água:** rótulo de capítulo em y=130; marca d'água em y=52.
  - **Cenários:** `bgs.py` desenha em 16:9. As constantes (`MON_GRID`, `SEAT`, `PAPER`...) ficam no topo.
  - **Falas:** os `SHOTS` usam o texto do roteiro `.md` com `/` e `**`. O `ep4.py` quebra as falas igual ao Colab (`roteiro_de_md.pedacos`) e procura a voz em `voz/<VOZ_NIVEL>/` (o `.zip` do Colab descompactado).
  - **Sem a voz do Colab:** usa edge-tts só para conferir os quadros. O render final se recusa a rodar sem ela (use `--rascunho` para forçar).
  - **Efeitos novos:**
    - lanterna (`beam`): só um círculo de luz andando pela cena;
    - celular com mensagem (`phone`);
    - monitores de segurança vivos (`monitors`);
    - relógio "22:00" (`clock_card`);
    - flash vermelho (`red_flash`);
    - personagem sentado na cadeira (`cushion`).
  - **Objetos novos na mão:** `thermos` (garrafa térmica) e `radio` (rádio comunicador), em `rig.py`.
- **Ideias guardadas:**
  - Mula sem Cabeça, Pisadeira, sétimo filho (lobisomem).
  - Entregador de app com pedido para um endereço que não existe.
  - Reflexo atrasado, ônibus da madrugada, shopping trancado.

### Mudança para animação de verdade: 2.5D (decisão de 03/12/2026, piloto aguardando aprovação)

- **Motivo:** o dono teme a desmonetização por "conteúdo não autêntico" (regra do YouTube que pune vídeo repetitivo/com cara de modelo, vale para o canal inteiro). O nosso vídeo "parece uma junção de GIFs": o `render_frame` cola tudo numa imagem plana e a câmera só recorta e amplia (zoom/pan sem profundidade).
- **Referência:** canal E Se Você… (@esevoceanimado). Analisado quadro a quadro: **cenários 3D de verdade** (Atlântida, navio, baleia, submarino) com **bonecos 2D recortados dentro do 3D**, câmera andando dentro do cenário (paralaxe), profundidade de campo (fundo/primeiro plano desfocados), ângulos por cima do ombro e de costas, cortes a cada ~1–1,5 s. O boneco deles mexe pouco (piscar, boca, expressão); a fluidez vem da câmera e da profundidade.
- **Blender DESCARTADO pelo dono (03/12/2026):** na Iris Xe o Short de 50 s iria de ~12 min para ~25 min–1h40. Regra do dono: **o tempo de render não pode aumentar** ("já está lento, não temos margem"). Toda melhoria de animação tem que vir junto com otimização que pague o custo.
- **Caminho escolhido em seguida:** 2.5D no motor Python atual (cenário em camadas com paralaxe e desfoque por profundidade, boneco mais vivo, cortes mais curtos), pagando o custo com otimização do `cola_ator`.
- **Otimização feita em `vid-11/` (cópia do motor do Ep. 10, 03/12/2026), sem mudar nenhum pixel** (o vídeo final do Ep. 10 renderizado pelo `vid-11` tem o mesmo MD5 de quadros que o original):
  - `rig._gira_cola`: gira só o recorte com desenho de cabeça/tronco/cabelo (antes girava a imagem inteira, cheia de margem vazia);
  - `cola_ator` recorta o boneco antes do `luz_ator` (o gradiente usa `area=` para continuar igual);
  - `chars._blur_elipse`: brilho/sombra desfocados só em volta da elipse (`_glow`, `_gloss`);
  - fontes carregadas uma vez (`_tt` com `lru_cache`).
  - Resultado: ~40% mais rápido na amostra de 48 quadros de todas as cenas (≈1,0 → 0,6 s/quadro, medido alternando com o original). Com o PC carregado (Docker/Chrome), tudo fica até 2× mais lento, então compare sempre alternando com `_bench_orig/` (cópia do motor antigo).
  - O que ainda pesa: girar a cabeça em 2× de resolução (~25%), o `resize` do mundo para a tela (~15%), desfoques de efeitos.
- **Rust não resolve a lentidão:** perfil do `ep10.py` (03/12/2026): 1,31 s/quadro por processo, 82% em `cola_ator`, ~90% do tempo já em código C do PIL. No Blender quem desenha é o próprio Blender; a linguagem do script não pesa.
- **Hardware do dono:** Intel **Iris Xe integrada**, 8 núcleos lógicos (por isso o Blender saiu). Medir s/quadro no piloto antes de prometer prazo; feche Docker/Firefox antes de renderizar.
- **Rotação das partes do boneco agora é BILINEAR** (era BICUBIC): diferença invisível (máx. 24 níveis em ≤0,06% dos pixels), bem mais rápida.
- **Mais otimizações (03/12/2026):** moto de lado em cache (`_moto_lado_img`), `_min7` em numpy no lugar do `MinFilter(7)` do `luz_ator`.
- **Motor 2.5D (`vid-11/ep10.py`, seção antes do `render_frame`):**
  - Cena 2.5D = cena com `cam25=[(t, cx, cy, z, p), ...]` (keyframes; `t` aceita `"w:palavra"`, `"end"`, `"end-0.2"`; mesmo easing/tremor/punch da câmera antiga). Com `cam25`, ponha `cam=None`.
  - Cada camada tem profundidade `d` (1 = plano dos bonecos; >1 atrás, <1 na frente). Escala da camada = `OW·z/WW · d/(d−p)`, âncora = `REF + (câmera−REF)/d`: quanto mais perto, mais ela corre quando a câmera anda (paralaxe). `p` = quanto a câmera "entra" na cena (dolly).
  - Cenário 2.5D é registrado em `C25` (ex.: `calcada`): `fundo` (PNG sem vinheta, mais largo: `CA25_EXTRA=360` px), `chao` = perfil de profundidade por linha (o chão é desenhado em faixas `Image.MESH`, perto corre mais que longe), `sprites` = camadas soltas `(nome, d, desfoque)` com PNG + `.txt` de posição, `desfoque` do fundo.
  - Cenários 2.5D saem do `cenas10.py` (`calcada25()`: fundo sem poste + poste + placa/adesivo de primeiro plano), desenhados em código como sempre.
  - `foco` = número ou keyframes (`[(0, 0.15), ("w:pedido", 1.0)]`): 0 = tudo nítido, 1 = profundidade de campo cheia (fundo desfocado por distância, pré-calculado em meia resolução).
  - Câmera é presa para o fundo sempre cobrir a tela.
  - Boneco "vivo": `vivo=True` no ator (respiração/peso do corpo, cabeça balançando, pernas, polegar rolando o celular a cada ~2,6 s).
  - Piloto: `EP_PILOTO25=1 python ep10.py` → `caso_assombrado_entregador_short_PILOTO25.mp4` (10 s, motoboy na calçada, 2 cenas).
  - **Tempo medido (mesmas 2 cenas, render real com ffmpeg, 03/12/2026):** motor de antes de hoje 1,30 s/quadro → 2.5D 0,41 s/quadro (~3× mais rápido). O 2D otimizado faz 0,27–0,29; o 2.5D custa ~30% a mais que ele, mas fica muito abaixo do motor antigo.
  - **Aprovado pelo dono (03/12/2026)** e usado no Short do Ep. 5 (`vid-12/`). Recursos novos lá:
    - `d25` em qualquer ator ou camada (`dict(layer=..., d25=1.12)`): cada grupo de mesma profundidade vira um plano próprio, intercalado com as camadas soltas do cenário. Na cozinha: cadeira da mãe → mãe → mesa (1.12) → o Outro → a cadeira dele (1.0). O Outro no vão do fim do corredor fica em `d25=1.8`.
    - O perfil `chao` serve pra corredor em perspectiva também (teto perto, parede do fundo longe, chão vindo até a câmera); a porta da frente vira camada própria.
    - `passos=(t0, t1)`: anda sem mexer o x (junto com `mov`, indo pra longe da câmera). Corte seco dentro da cena: dois keyframes do `cam25` separados por 0,01 s.
    - De costas (`costas=True`), quem tem `mochila` mostra a mochila inteira (rig.py).
    - `cta_short` aceita `cta_txt=(linha1, linha2)` e `cta_y`, e some sozinho quando entra o `fim_short`.
    - Medido no render real: ~0,42 s/quadro por processo; 87,7 s de Short = 8 min 40 s com 3 processos.
  - Ainda falta: versões 2.5D de `rua_noite`, `terreno`, `retrovisor`; cortes mais curtos (~1–1,5 s).
- **Teste A/B do Ep. 5 (03/12/2026):** capas B ("ELE TEM A MINHA VOZ") e C ("QUAL É O VERDADEIRO?") em `vid-5/make_thumbs_ab.py`, títulos em `vid-5/caso_assombrado_o_outro_TESTE_AB.txt`. Para cada teste A/B: 3 ganchos diferentes (a ameaça, o momento do susto, o dilema), título casando com o texto da capa.
- **CC0 3D (Poly Haven etc.):** deixou de valer sem o Blender; continua "cenário desenhado em código".

---

## 2. Regras de ouro (feedback do dono)

Tudo o que está abaixo já foi pedido explicitamente. Siga sem esperar que peçam de novo.

1. **Animação de verdade, não slideshow.** Os personagens andam, piscam, falam (a boca mexe com a voz), mudam de pose e pulam. Os objetos são animados: cadeados fecham, persiana sobe, porta treme com as batidas.
2. **Cenários desenhados em código** (`bgs.py`). **Não usar Figma nem imagens de IA**, decisão de 29/11/2026. O arquivo de branding no Figma foi apagado.
3. **Os efeitos sonoros nunca podem ser mais altos que a voz.** Eles ficam com teto rígido de **6,5 dB abaixo da fala média** e são abaixados (~14 dB) enquanto alguém fala. Esta é a regra nº 1 de áudio do canal.
4. **Música de fundo bem baixinha**, só para criar clima: ~20 dB abaixo da voz quando há fala e ~14 a 17 dB abaixo nas pausas. Nos momentos de silêncio dramático, a música é cortada.
5. **Narradora tensa, não animada.** O tom é de quem está contando algo que viveu e ainda tem medo.
6. **Voz sempre em português do Brasil nativo.** A `pt-BR-ThalitaMultilingualNeural` foi **reprovada**: em alguns trechos ela fala em inglês ou com sotaque americano. Use a Francisca.
7. **Diálogo com pausas e entonação.** Uma fala dita de uma vez soa artificial. Quebre em pedaços com velocidade e tom diferentes e coloque `("PAUSE", s)` entre eles. Exemplo aprovado: *"O que aconteceu?!"* (rápido e agudo) … pausa … *"Ah..."* (lento e grave) … pausa … *"É só o Holden..."* (lento e baixo).
8. **Objetos presos na mão.** Os braços do boneco palito **não alcançam acima da cabeça**. Se a ação exige alcançar algo alto, coloque o personagem em cima de um móvel (sofá ou cadeira) em vez de esticar o braço, senão o objeto fica "flutuando".
9. **Mostrar a ação em vez de efeito abstrato.** Batida na porta = câmera virada para a porta, porta tremendo, poeira e onomatopeia ("TUM", "toc"). Não use apenas um texto na tela.
10. **Não repetir falas desnecessárias.** Exemplo: em vez de "polícia, polícia...", use uma fala só: *"Aqui é a polícia! Abram a porta!"*.
11. **Gritos sintetizados soam falsos.** O grito atual é sintetizado com filtro de formantes e ainda é aceitável. Se reclamarem de novo, use uma amostra real CC0 (freesound.org) em vez de sintetizar.
12. **Cortar o que não for essencial** para caber no tempo. Ritmo **acelerado**: narração rápida, cortes secos e zooms de impacto ("punch").
13. **Legendas abaixo dos personagens e acima da interface do Shorts** (y ≈ 1450–1480 de 1920). Elas nunca podem cobrir rostos.
14. ~~**Piloto primeiro.**~~ **Abolido em 03/12/2026:** o dono não vai mais revisar; o controle de qualidade automático (seção 0) substitui o piloto.
15. **O dono é impaciente com render.** Dê estimativas reais (o Ep. 3 levou ~30 min para renderizar do zero), use cache para tudo e avise o progresso.
16. **Ao terminar, entregar sempre o pacote de publicação:** capa, título (1 principal + 2 opções) e descrição completa (ver seção 10).
17. **Direitos autorais:** em creepypasta de terceiros, é preciso **pedir permissão ao autor** e dar o crédito na descrição antes de publicar.
18. **Nada de chiado de fundo** (feedback de 29/11/2026, piloto do Ep. 4). Ambientes feitos de ruído, como ar-condicionado ou vento, foram reprovados. No lugar, use **música de suspense** (`music_suspense` no `ep4.py`). Ruído só em efeito curto e com motivo na história (rádio chiando por 1 s, corte de câmera).
19. **O vídeo precisa ter cenas de tensão.** Exemplos do Ep. 4:
    - silêncio antes do susto;
    - zoom lento no rosto;
    - coração batendo;
    - imagem de câmera de segurança;
    - faróis acendendo um por um;
    - olhos no escuro;
    - "TOC" na tela;
    - tela "SEM SINAL";
    - um pulso vermelho na tela.

    Marque a tensão de cada cena (`tensao` de 0 a 1). A trilha cresce junto.
20. **Sem pausa no meio da frase.** O dono reprovou "Começa... hoje" e "Te chama só de... novato". Só existe pausa antes da palavra de impacto quando o roteiro já tem pausa escrita ali: reticências, vírgula, dois-pontos ou `/`. Nos outros casos, a frase sai inteira e a ênfase vai na frase toda (`roteiro_de_md.pedacos`).
21. **Concordância de gênero.** Confira o gênero da protagonista em TODAS as falas, inclusive as dos outros personagens: no Ep. 4 o dono reprovou "novato" para uma mulher. Prefira construções neutras na narração em "você" ("fica só você", e não "fica sozinho").
22. **Profundidade: nada de "não aconteceu nada".** Os trechos calmos ganham ação e personagem: ronda, encontro com alguém misterioso, pista que volta no fim. Feedback de 29/11/2026: o dono aprovou e pediu o faxineiro que "não existe há onze anos", e um final em que o perigo chega em casa (a mãe feliz demais e macabra ao fundo, o aviso na porta) em vez de alguém explicar por papel.
23. **Marca d'água no canto inferior direito** (`@CasoAssombrados`, y = OH - 34) no 16:9. O canto superior direito fica livre para o horário das câmeras de segurança.
24. **Personagem misterioso tem cor como os outros, mas destoa** (feedback de 30/11/2026). O faxineiro cinza ("drained") foi reprovado. Ele precisa de traços que contem a história: cara de aflito, barba por fazer (`barba=cor`), olheiras (`olheiras=True`), cabelo bagunçado (`hair="messy"`) e uniforme surrado. Deixe o "sem cor" só para quem perdeu a luz na história.
25. **Não explicar demais.** Na volta para casa não precisa de motivo para a mãe estar lá. O estranho é mostrado, não explicado: ela sorri sem piscar.
26. **Troca de plano na revelação.** Para o susto final, mude o ponto de vista. No Ep. 4, a câmera fica atrás do faxineiro (`costas=True`, boneco grande em primeiro plano), a protagonista na porta e a ameaça pequena no fundo (`escuro=0.35`, `mood="grin"`, `noblink=True`).
27. **Conferir a ordem das coisas no tempo.** O faxineiro aparecia antes da porta abrir; ator que só entra depois de um evento usa `de="w:palavra"`. O sorriso macabro (`grin`) tinha os dentes fora da boca e foi refeito: dentes recortados dentro da meia-lua da boca.
28. **Capa conta a história** (feedback de 30/11/2026). A capa do Ep. 4 com o estacionamento e "NÃO OLHE PRA CÂMERA 7" foi reprovada. A aprovada tem três coisas:
    - a protagonista **no lugar da história** (dentro do shopping);
    - **a ameaça já revelada** (a mãe possuída, com o sorriso macabro, iluminada pela lanterna e com brilho vermelho atrás);
    - a frase mais assustadora ligada à virada: "ELA NÃO É / SUA MÃE" (branco + vermelho), com o selo da regra ("REGRA Nº 1: NÃO RESPONDA").

    O texto não pode cobrir rosto.

    **Capa do Short do Chupa-Cabra (01/12/2026):** a primeira ("ELE NÃO ATIROU / SÓ DISSE: ENTRA") foi reprovada por ter frase fraca. O dono pediu a vítima no chão (a cabra), o avô e o neto apavorados e **a criatura escondida**: corpo atrás da cumeeira, só a cabeça, o olho vermelho e os espinhos aparecendo, Também reprovou "NÃO SOBROU / UMA GOTA", a seta "OLHA EM CIMA" e o selo "SÍTIO, 1997" (não precisa de data/lugar). A frase aprovada é direta, em 1ª pessoa, e conta a premissa: "ALGO ESTÁ ATACANDO / OS ANIMAIS / DO MEU AVÔ" (última linha em vermelho) (`vid-7/make_thumb.py`).
29. **Cenário cheio, nada cru** (feedback de 01/12/2026, piloto do Ep. 5). A primeira cozinha foi reprovada: vazia, sem balcão, pia ou geladeira, e o corredor sem nada. Todo cômodo precisa de objetos da vida real:
    - **cozinha:** armários, pia com torneira, escorredor, fogão com panela, geladeira com ímãs e desenho, janela com cortina e vasinho, relógio, calendário, luminária, louça na mesa;
    - **corredor:** porta com almofadas, aparador com abajur e porta-retrato, quadros (foto de família), planta, cabideiro, tapete, rodapé.
30. **Móveis completos e iguais entre si.** Cadeira sempre com encosto, assento e pernas, e todas da mesma casa no mesmo modelo (`_cadeira()` no `bgs.py`). Quem está sentado atrás de mesa ou cadeira usa uma camada por cima: `dict(layer="cp_mesa")` na lista de atores, na ordem de profundidade. Para esconder as pernas abaixo do assento, use `corte_y`.
31. **Personagem misterioso aparece de corpo, não como sombra.** O Outro é igual ao Léo (pele, cabelo), de moletom cinza, sentado **de costas** para a câmera: o rosto não aparece, mas ele está lá. A cabeça mexe quando ele fala (`bob=[("O", 4.0)]`).
32. **Boneco de costas:**
    - o antebraço dobrado para a frente fica escondido (só o braço aparece);
    - a nuca mostra pele abaixo do cabelo;
    - o moletom mostra o capuz caído nas costas.

    A mãe de costas com o cabelo comprido ficou estranha (cabelo cobrindo a cabeça, braços para trás). Prefira mostrar a mãe **de frente**, atrás da mesa.
33. **Dentes sempre dentro da boca** (feedback de 01/12/2026). No sorriso aberto (`happy`) e na gargalhada (`laugh`), os dentes ficavam acima da boca. Foi corrigido no `chars.py`: dentes e língua são recortados pela máscara da boca, como no `grin`. Toda boca nova deve seguir o mesmo esquema.
34. **Vultos e silhuetas também são palito.** O vulto na porta da cozinha estava grosso demais. Faça cabeça redonda, tronco estreito, e braços e pernas como linhas finas (`width≈11`).
35. **Cor de pele por episódio.** No Ep. 5 o dono pediu o Léo, a mãe e o Outro **brancos** (`skin=(242, 210, 182)` e `(238, 202, 172)`). Pergunte ou siga o pedido de cada história, sem fixar um tom para o canal.
36. **Mão na boca:** use a pose `cobre_boca`. A pose `hands_face` põe a mão sobre o olho.
38. **Sons de bicho de verdade, e em camadas** (feedback de 01/12/2026, Short do Chupa-Cabra). O latido sintetizado foi reprovado ("não é possível que não tenha um áudio de cachorro"). Use gravação real e misture reações: latido, choro/ganido, rosnado, arranhão, pancada. Fontes:
    - **Wikimedia Commons** (baixar só com OK do dono, numa pasta própria `sfx_commons/`, converter pra `sfx/*.wav`; crédito na descrição quando for CC BY / CC BY-SA). Já baixados no `vid-7/sfx/`: latidos (Amada44, Nicholas Gemini), uivo (domínio público), rosnado (Madsen), arranhão (Gravity Sound).
    - **ElevenLabs Sound Effects** (`vid-7/gerar_sfx.py`): a chave atual **não tem** a permissão `sound_generation`. Só o dono pode liberar no site (Developers → API Keys).
39. **Toda voz de personagem pelo ElevenLabs.** O avô saiu com a edge-tts grátis porque a troca do `EL_VOZES` falhou sem erro e caiu na reserva. Depois de mudar vozes, confira se nenhum `build/vo_*.json` novo apareceu. Vozes: narrador Paulo Becker; **idoso = Moutella** (`X3j2R63Qu4Gdv6dsU2hB`, adicionada em 01/12/2026); **criança = Weverton com o tom subido** (~3 semitons no pós, `vk == "C"` no `ep7.py`).
40. **Criatura com detalhe, não "desenho de criança"** (01/12/2026). O Chupa-Cabra em silhueta simples foi reprovado. Ele foi refeito em `vid-7/criatura.py` com pele, pelagem eriçada, fileira de espinhos, cabeça alongada, olho vermelho de fenda, mandíbula aberta com dentes compridos, garras, rabo longo, luz de contorno, rosnado e poses `agachado` e `em_pe`. Em lendas com criatura (folclore), ela **aparece**. A regra antiga de "só silhueta" fica para creepypasta.
41. **Final chamando o espectador** (01/12/2026). Fim em loop seco foi reprovado. O final deve deixar os personagens em perigo e perguntar pra quem assiste. No Chupa-Cabra: eles correm pra dentro → a coisa arranha a porta com força (marcas, porta tremendo) → os dois escondidos atrás do sofá → o neto pergunta "O que a gente vai fazer, vô?" → cartão "O QUE VOCÊ FARIA?" + "CURTE E COMENTA" (`cta_chupa`).
42. **Acabamento: nada de objeto de uma cor só** (feedback de 01/12/2026, piloto do "A Noite do Apagão"). O dono reprovou o cenário "cru, poucos detalhes, parece desenho mal feito". Padrão novo: `vid-9/materiais.py` + `vid-9/cenas9.py`. Todo objeto leva **textura** (madeira com veio, reboco, tecido, papel de parede, metal, papel), **gradiente de luz**, **sombra nas bordas**, **sombra projetada** e **poças de luz** (lâmpada fraca do teto, luminária no objeto principal, luar). Cenário cheio de objetos da vida real e versão escura própria pra depois do apagão (`quarto_escuro`). Objeto em cima da mesa precisa de **tampo em perspectiva** (o resumo parecia um paralelepípedo), e o personagem **olha pro que está fazendo** (`olhar="baixo"`). Notificação na tela = igual à de verdade (título centralizado, texto inteiro de uma vez, botão OK). Se a narração diz que algo "parece uma pessoa", o desenho tem que parecer (sobretudo + chapéu + cachecol) e a cena tem que abrir tensão, não só informar.
43. **Susto falso: o público descobre JUNTO com o personagem** (feedback de 02/12/2026, cena do cabide do "A Noite do Apagão"). Na primeira versão a lanterna passou pelo cabide antes do susto e o público viu que era um cabide antes do personagem se perguntar o que era, o que matou a tensão. A ordem certa:
    1. a lanterna fica **no chão, um pouco à frente** do personagem, sem mostrar a coisa;
    2. a coisa fica **num canto** (cabideiro no canto do fim do corredor, não no meio da parede) e, no escuro, **parece uma pessoa**: silhueta preta recortada contra uma luz de fundo (luar na janela). Ela vai aparecendo aos poucos (`amb=dict(mask="corredor_luar", amin=70, de=0.5, fade=4.0)` no `ep9.py`; a máscara `bg/corredor_luar.png` sai do `cenas9.py`, com o objeto recortado em preto). Nada que entregue o objeto no escuro (ganchos, cor do cachecol);
    3. o personagem **se assusta** (sting + flinch + coração);
    4. ele **joga a luz** na direção dela;
    5. só então a luz revela (corte para o close no objeto iluminado) e a narração diz o que era.

    Confira com quadros (`cue` em cada palavra-chave) que o `beam` nunca encosta na coisa antes do susto. **Nenhuma cena anterior pode mostrar o lugar onde a coisa está.** No piloto, a cena de "a casa vira outra casa no escuro" mostrava o canto do cabide antes do susto e foi cortada.
44. **Narração só com informação útil** (feedback de 02/12/2026). Frase bonita que não conta nada ("a casa que você conhece de olho fechado vira outra casa no escuro", "um passo de cada vez") deve sair. Vá direto: aonde ele vai, para quê e o que ele vê. Texto aprovado: "Você vai pro corredor com a lanterna ligada, procurar as velas na cozinha. E então... você vê um homem alto e forte te encarando no canto do corredor."
45. **Prioridade atual: Shorts curtos de até 50 s** (decisão de 02/12/2026). O teste do Chupa-Cabra (0:48) foi bem aceito, e o dono acha que histórias menores são o ideal no momento. Os 4 Shorts do "A Noite do Apagão" ficaram em espera. Antes de produzir, escolher a história junto com o dono.
46. **PADRÃO FIXO DE ACABAMENTO — vale pra TODO episódio, sem o dono precisar pedir** (feedback repetido em 01/12 e 02/12/2026; no Short do entregador: "parece desenho pintado por criança", "não quero ter que ficar sempre pedindo"). Antes de mostrar qualquer cena, confira:
    - **Cor e textura:** nada de área de cor chapada. Cada superfície tem variação de cor (manchas de tom, sujeira, desgaste, rachaduras, cartazes, pichação), gradiente de luz e sombra de contato. Use várias cores de luz na mesma cena (poste laranja de sódio, luar azul, letreiro verde, tela fria) e uma grade de cor final (sombras azuladas, luzes quentes, brilho/bloom nas lâmpadas, neblina baixa).
    - **Ambientação:** cenário de natureza tem **camadas de profundidade** (silhueta de árvores lá no fundo mais clara e azulada, árvores do meio com a borda iluminada pela lua, mato da frente escuro), **vários tipos e tons de vegetação** (árvore grande de copa, eucalipto, arbusto, capim alto), lua com halo e manchas de luz no chão. Cidade tem calçada com piso, meio-fio, bueiro, poças refletindo a luz, fachadas com detalhes.
    - **Enquadramento com sentido:** o personagem está num lugar natural pra ação (motoboy esperando = encostado na moto parada junto da calçada, NÃO parado no meio da rua). Ângulo que conte onde ele está.
    - **Animação viva:** nada parado. Veículo andando tem roda girando, chão/luzes passando, balanço; luz falhando; vegetação balançando; câmera com movimento.
    - **Animar o que JÁ está no cenário**, nunca desenhar um objeto novo por cima na hora (feedback de 02/12/2026: o mato "mexendo" era capim novo surgindo). Ex.: `mato_vivo` no `vid-10/ep10.py` ondula os pixels da vegetação do próprio cenário (base presa, pontas balançando), só onde é verde, sem entortar troncos, céu ou neblina; desenhe-o antes dos objetos da frente.
    - **A ameaça é uma pessoa/criatura inteira e crível**, já presente na cena quando é revelada (nunca uma cabeça flutuando aparecendo do nada). Ex.: no retrovisor, a cena dá FOCO no espelho (fundo desfocado) e a pessoa já está lá, de corpo, com cara de louca, olhando pra você.
37. **Não usar a palavra "matar"** (nem "matou", "matava", "morto"...) em narração, legenda, título ou descrição (feedback de 01/12/2026: "o YouTube não gosta"). Troque por "atacar", "pegar", "levar", "não sobrar nada", "não deixar uma gota de sangue". Vale também para palavras pesadas parecidas (assassinar, suicídio).
47. **Parte 2 só se o público pedir** (decisão de 04/12/2026). Nenhum vídeo promete continuação ("Parte 2 amanhã", "Parte 1", "segue pra ver a parte 2"): termina com a pergunta pra quem assiste e o "segue o Caso Assombrado". A continuação só é feita quando o vídeo **engajou**, e quem decide é o `minerador-canal`, com números: no ar há 48 h ou mais **e** views pelo menos 2x a mediana dos Shorts do canal com a mesma idade (ou % vista, likes/views ou comentários/views claramente acima da mediana). Aí o briefing traz "Continuação pedida: <vídeo>", e o roteirista pode usar a próxima vaga do mesmo formato para a Parte 2, que no título faz referência à primeira.

48. **Feedback do dono em 05/12/2026 (Short "Sua mãe subiu": animação aprovada como muito boa, refazer só o final, em que a mulher aparecia só com os pés, e 1 erro de concordância; longo Chupa-Cabra e Short "Seu motorista chegou" reprovados):** (a) a **animação estava medonha**: a mesma falha do Short do dia, com **erros de concordância** no texto da tela (releia todo rótulo, cartão, tela de celular e legenda em português correto; o `curador-animacao` confere); (b) a **dublagem saiu em edge-tts (voz de TTS)**: **ElevenLabs é obrigatório** quando há chave (a cota estava sobrando, ~31 mil caracteres; a checagem de cota falhava por TLS na nuvem e o narrador caía no edge por engano; agora `cota_elevenlabs.py` usa `/root/.ccr/ca-bundle.crt`). Edge só se a API disser que não há cota. (c) O **roteiro estava bom**: a refação mantém o roteiro e a curadoria e refaz narração (ElevenLabs) e animação. (d) Todo episódio passa pelo `curador-animacao` antes de `pronto_render`. (e) **Esclarecimento do dono (05/12/2026, Short "Seu motorista chegou", nota 8, animação bonita e no estilo):** "erros de concordância" são **imagem que não combina com a história**, não só português: o carro parecia andar (rua passando no para-brisa) e depois a protagonista diz que nunca saíram; ao abrir a porta desciam várias travas, que apareciam até no vidro; no fim, o carro saindo tinha o tamanho da pessoa na calçada. O `curador-animacao` confere a coerência cena a cena com as folhas de `automacao/folhas_animacao.py` (4 momentos + par de 0,5 s para ver movimento + texto falado) e qualquer erro de coerência é REFAZER. O animador evita na origem: estado da cena (parado/andando, aberto/fechado, hora) igual ao que a história diz em todas as cenas, objeto só onde existe e funcionando como no mundo real, escala coerente entre objetos e planos.
49. **Feedback do dono em 05/12/2026, à noite (longo Chupa-Cabra reprovado de novo; animação "muito longe de estar boa"):** erros apontados, todos **graves** e que nenhuma curadoria pode deixar passar: (a) **00:47** a criatura na janela aparece com a cortina e o caixilho **atrás** dela, parecendo já estar dentro do quarto (de fora, ela fica atrás do vidro, da cortina e da moldura); (b) **03:04** a criatura fica invisível e **surge quando o narrador fala** (tem de estar na cena desde o primeiro quadro, escondida na sombra); (c) **03:29** na fuga, a criatura vai sendo **revelada da esquerda para a direita** ("horrível"; corpo entra inteiro, andando ou pulando); (d) **05:43** a criatura no telhado aparece **enorme, ao lado** do avô e do neto, sem parecer estar no alto; (e) **08:12** em vez de efeito sonoro de arranhado, a **narração falou "tec tec tec"** e o ElevenLabs leu "tecnologia, tecnologia" (nunca onomatopeia na fala; o som vai no `sons.py`); (f) **08:59** a criatura "do outro lado do sofá" aparece **ao lado** do avô e do neto, e só com **cabeça e braços** ("a cena mais feia do vídeo"). **Mudança no processo:** a curadoria da animação passa a ser um **painel de 3 `curador-animacao` independentes**, como o do roteiro, cada um com nota e ajustes em JSON; **mediana abaixo de 7 não vai para o YouTube** (`automacao/curadoria_animacao.py`, até 3 rodadas; o `render_fila.py` recusa item sem animação aprovada). Os curadores olham **todas** as folhas de `automacao/folhas_animacao.py` (um quadro a cada ~2,5 s por cena, pares de movimento e o texto falado) e procuram cada item do catálogo de erros do agente. Onomatopeia em `falas.py` reprova automaticamente.

---

## 3. Roteiro e narrativa

**Estrutura** (Ep. 3, aprovada):

1. **Gancho (0–5 s):** a frase mais assustadora/curiosa da história, já com efeito visual. Exemplo: *"Toda noite, às três e três da manhã, alguma coisa passa assobiando pela minha rua."* + cartão com o relógio "3:03".
2. **Cartão de título** (~1,9 s) com moldura dourada.
3. **Apresentação:** a regra, o mistério e os personagens (com etiquetas amarelas de nome: "EU", "NOLA", "PAI", "MÃE").
4. **Capítulos** ("CAPÍTULO UM — A SORTE", etc.), 3 ou 4 no total, cada um com flash, boom e rótulo no canto superior esquerdo.
5. **Clímax** com silêncio antes do susto (corte da música e do som ambiente).
6. **Desfecho** curto e arrepiante.
7. **CTA:** uma pergunta para os comentários + "segue o Caso Assombrado" (cartão vermelho "SIGA @CasoAssombrados" e a pergunta em amarelo, com os personagens acenando).

**Texto:**

- Frases curtas, em português falado ("pra", "tá", "a gente").
- Reticências criam pausas na voz.
- Números por extenso para o TTS ("três e três").
- Nomes estrangeiros podem ficar (Holden, Carson). Se o TTS pronunciar mal, escreva foneticamente.
- Em creepypasta, narre em primeira pessoa com a voz da protagonista.

---

## 4. Estilo visual

### Cores e fontes

| Uso | Valor |
|---|---|
| Amarelo (palavra falada, títulos, etiquetas) | `(255, 204, 32)` |
| Branco (legenda da narração) | `(255, 255, 255)` |
| Vermelho (selo, CTA, palavra de impacto) | `(235, 40, 40)` / selo `(220, 30, 38)` com borda branca |
| Dourado (moldura do título) | `(214, 170, 80)` |
| Legenda de personagem (diálogo) | azul-claro `(190, 225, 255)`, entre aspas “ ” |
| Legenda de voz sobrenatural (imitação) | rosa `(255, 150, 150)` |

**Fonte:** Poppins (`brand/fonts/`: Black, ExtraBold, Bold, SemiBold). Os símbolos (♪ ♫) usam `C:/Windows/Fonts/seguisym.ttf`.

### Elementos de tela

- **Legenda:** Poppins Bold 68, grupos de até 3 palavras ou 20 caracteres (quebra em pontuação, pausa > 0,3 s ou troca de quem fala). A palavra falada no momento fica amarela, as outras brancas. Leva contorno escuro e sombra, entra com um leve "pop" (escala 1,1 → 1,0) e fica centralizada em `CAP_Y = 1480`.
- **Marca d'água:** "@CasoAssombrados" em SemiBold 26, no canto superior direito (y=150), com 55% de opacidade.
- **Cartão de título:** fundo da primeira cena desfocado e escuro, moldura dourada dupla com losangos nos cantos e título em Black 132 vermelho brilhante (com artigo "O" dourado acima e subtítulo em Bold 40). Elementos temáticos giram em volta (no Ep. 3, notas musicais).
- **Capítulo:** canto superior esquerdo (y≈250), "CAPÍTULO UM" em Bold 30 amarelo com um traço ao lado e o nome em ExtraBold 58 branco. Aparece em 0,3 s, fica ~2,4 s e some.
- **Etiqueta de personagem:** nome em ExtraBold 42 amarelo sobre a cabeça.
- **Etiqueta de lugar:** texto amarelo com uma linha apontando (ex.: "CASA DOS CARSON").
- **Slam:** palavras gigantes batendo uma a uma ("NUNCA. TENTE. OLHAR.", a última em vermelho) com tremor e boom.
- **Cartão de relógio** (ex.: "3:03", "2:59") nas falas sobre horário.
- **Vinheta escura** em todos os quadros e um **flash branco curto** (0,06 s) no começo de cada cena.
- **Fade para preto** no fim.

### Câmera

- Cada cena tem `cam=(zoom_ini, zoom_fim, (cx_ini, cy_ini), (cx_fim, cy_fim))` sobre um "mundo" de 1296x2304 (maior que a tela, para dar espaço para zoom e pan).
- **Punch:** zoom rápido de +7% numa palavra-chave (`punch=["w:palavra"]`).
- **Tremor:** `fx=dict(shake=("w:palavra", "end"))`.
- Um balanço leve e contínuo ("câmera na mão") em todas as cenas.

---

## 5. Personagens (bonecos palito)

**Arquivos:** `chars.py` (rosto, cabelo, expressões), `rig.py` (esqueleto animado, poses, props) e `cast.py` (elenco do episódio).

### Como criar um personagem

```python
from chars import P
EU = P(skin=(150,100,70), hair="curly", hair_col=(30,20,16), top_col=(120,86,170),
       bottom_col=(70,60,110), shoe=(230,230,236), hoodie=True)
```

- **Parâmetros:** `skin`, `hair` (`short`, `long`, `curly`, `pony`, `bun`, `bald`, `helmet`), `hair_col`, `top_col`, `bottom_col`, `shoe`, `head` (escala da cabeça), `glasses`, `earrings`, `hat`, `hoodie`, `headband` (cor), `headphones`/`hp_col`, `uniform`/`collar`/`emblem`.
- **Alturas típicas (px no mundo):** adulto 700–780, adolescente 590–600, criança 470.
- **Diversidade:** o elenco varia o tom de pele e o cabelo (família negra no Ep. 3, vizinhos variados).

### Expressões (`mood`)

`calm`, `talk`, `worried`, `sad`, `determined`, `smirk` (cético, sobrancelha levantada), `scared`, `terrified` (pupilas pequenas e gotas de suor). Olhos: `open`/`closed`, com piscar automático. O parâmetro `look` vai de -1 a 1 (para onde o personagem olha).

### Poses (`rig.py` → `POSES`)

`stand`, `hands_face`, `hands_up`, `flinch`, `point_r`, `point_l`, `phone`, `phone_up`, `cross`, `shrug`, `reach`, `write`, `laugh`, `wave`, `chin`, `run`, `rule` (dedo levantado), `sit`, `key`, `hug`, `bat`, `reach_up`, `hold_hand`.

Cada pose é um conjunto de ângulos: `lean` e `tilt` do corpo, mais `la`, `ra`, `ll`, `rl` (ombro/cotovelo de cada braço e perna). Para uma pose nova, adicione uma linha em `POSES`.

### Props

`key` (chave na mão direita), `bat` (taco), `phone` (celular com tela acesa). Use `prop_from` e `prop_until` para o objeto aparecer ou sumir num tempo.

### Atores numa cena

```python
ACT(EU, x=0.12, y=GROUND, h=600, keys=[(0, "run"), ("w:abracei", "hug")],
    walk=(0.3, "w:abracei", 0.1, 0.41),   # (t_ini, t_fim, x_ini, x_fim)
    look=0.8, mood="terrified", eyes_at="w:fechei")
```

**Opções:** `keys` (troca de pose no tempo, com interpolação), `walk`, `jump=(t, altura)`, `wave=True`, `jiggle=True` (mão mexendo, ex.: destrancar), `talk_voice="N"` (a boca mexe quando essa voz fala), `mood2=(t, mood)` (troca de expressão), `eyes_at` (fecha os olhos num tempo), `drained=True` (pálido e sem brilho nos olhos), `flip`. `GROUND = 0.772` é a linha do chão. Os atalhos `FAMILY()` e `HUDDLE()` montam grupos prontos.

**A criatura/assombração nunca aparece de frente** nos episódios de creepypasta: só sombra, silhueta atrás da lona, notas brilhando e sons. O medo vem do que não se vê.

---

## 6. Cenários (desenhados em código)

**Arquivo:** `bgs.py`. Gera PNGs de 1296x2304 em `bg/`. Para recriar todos: `python bgs.py`.

- **Classe `Canvas`:** gradiente vertical (`Canvas([(y, cor), ...])`), `draw(fn, blur)` para desenhar com o ImageDraw, `glow(cx, cy, raio, cor, força)` para luzes, `tint(mul, add)` para dar cor à cena e `grain(amt, seed)` para granulação de filme.
- **Paleta:** noite azul-escura e fria; luzes quentes (amarelo/laranja) em janelas e abajures; tudo bem escuro; contorno `LINE=(16,12,12)`.
- **Cenários do Ep. 3:** `rua` (rua de subúrbio à noite, ponto de fuga `STREET_VP`), `sala` (sofá vermelho, relógio de parede `CLOCK`, janela com cadeado), `janela` (persiana de lona `CANVAS` + cadeados `LOCKS`), `quarto` (TV acesa `TV`), `hospital` (UTI com monitor `MONITOR`), `porta` (porta da frente, com a folha num sprite separado `porta_folha.png` para tremer).
- As constantes de posição (`CLOCK`, `CANVAS`, `TV`, `DOOR`, etc.) ficam no topo do `bgs.py` e servem para o `ep3.py` desenhar as animações por cima no lugar certo.
- **Escurecer por cena:** `dark=0.0–0.85` no shot.

---

## 7. Vozes (edge-tts, grátis)

**Instalação:** `pip install edge-tts`. A versão usada foi a 7.3.1. O timing palavra por palavra (WordBoundary) é o que sincroniza a legenda, os cues e a boca.

**Ep. 3 (atual):**

| Código | Papel | Voz | Velocidade | Tom |
|---|---|---|---|---|
| `N` | Narradora (menina de 13 anos, 1ª pessoa) | `pt-BR-FranciscaNeural` | +8% | +4Hz |
| `P` | Pai | `pt-BR-AntonioNeural` | -4% | -12Hz |
| `H` | Menino (Holden) | `pt-BR-AntonioNeural` | +10% | +30Hz |
| `M` | Mãe | `pt-BR-FranciscaNeural` | +10% | -10Hz |
| `X` | Voz sobrenatural imitando alguém | `pt-BR-FranciscaNeural` | -4% | -16Hz + efeito `mimic` (tremolo e desafinação) |

- **Narrador masculino** (casos reais, Ep. 2 e piloto): `pt-BR-AntonioNeural` +2% a +4%, -4Hz.
- **Narradora tensa:** além de velocidade e tom, a função `tense_voice()` tira o brilho da voz (filtro passa-baixa misturado) e acrescenta um eco curto de cômodo.
- **Segmentos:** `("N", "texto")`, `("P", "texto", "+12%", "-6Hz")` (velocidade e tom próprios só daquele trecho) e `("PAUSE", 0.9)`.
- **Clonagem de voz** (ElevenLabs a partir de US$ 5–6/mês) foi discutida e **adiada**.

### Narração mais real (pedido de 29/11/2026, em teste)

- **Pedido do dono:** narração "mais real", como a do canal "E Se Você…" (vídeo de referência: youtube.com/watch?v=kmxHjjhye0g).
- **O que faz essa referência soar real:**
  - **Ritmo:** ~150 palavras/min. O Ep. 3 estava a ~192, apressado demais. O Ep. 2 já estava a ~155.
  - **Tom:** seco e contido.
  - **Frases:** longas e curtas alternadas, com a frase de impacto curta e dita de forma neutra.
  - **Texto:** detalhes concretos e humor discreto, sem drama na voz.
- **Testes de 20 s (Ep. 2):** `lixo/testes_voz/charlie_20s/`.
  - **A:** como foi ao ar.
  - **B:** Antonio no ritmo novo, com frases quebradas e pausas de 0,25 a 0,7 s.
- **Voz local Chatterbox:** multilíngue, licença MIT, roda no Google Colab grátis com GPU T4.
  - **Arquivos:** `lixo/testes_voz/colab/` (o `gerar.py` e o `roteiro_de_md.py` ficaram em `testes_voz/colab/`). O notebook `narracao_chatterbox.ipynb` embute o `gerar.py`. Se mudar o `gerar.py`, rode o `montar_notebook.py` de novo.
  - **O que o notebook entrega:** um áudio por trecho (`cb_<chave>.wav`), os tempos por palavra (`cb_<chave>.json`, por alinhamento forçado MMS, mesmo formato do cache da edge-tts) e a narração completa.
  - **Tempo:** no PC (sem GPU), estimativa de 1h a 2h30 para 15 min de narração. No Colab, ~10 a 20 min.
  - **Roteiro de um episódio:** `python roteiro_de_ep.py ../../vid-N/epN.py roteiro_X.json --vozes N=voz_base_dono.wav P=...` converte o `SHOTS` no `.json` do Colab. O do Ep. 3 é o `roteiro_assobiador.json`: N com a voz do dono, P e H com o Antonio, M e X com a Francisca.
  - **Status: REPROVADO pelo dono em 29/11/2026** ("não ficou bom a voz"), mesmo depois de regravar a voz base com energia. **Voltamos para as vozes edge-tts do canal.** Os arquivos do Colab ficam em `lixo/testes_voz/` só como histórico.
  - **Ênfase com edge-tts (Ep. 4, em uso):** o roteiro marca a palavra de impacto com **negrito**. O `ep4.py` quebra a fala ali, põe uma pausa curta antes e gera a palavra com velocidade 10 pontos menor e tom 6 Hz mais grave (`ENFASE`). Negrito no meio da frase deixa a frase toda um pouco mais lenta (`ENFASE_LEVE`).
  - **Vozes do Ep. 4:** narradora Francisca tensa, um pouco mais calma (+2%, +2Hz + `tense_voice`); seu Gérson com Antonio (-6%, -12Hz).
- **Ênfase (feedback de 29/11/2026):** a primeira narração com a voz do dono saiu **sem ênfase**. O dono quer entonação como a do Short "Se o seu irmão perguntar o seu nome… MINTA" (canal Souzeira): peso em algumas palavras para deixar a situação mais pesada.
  - **Causa:** o Chatterbox copia o jeito de falar da voz base, e a gravação base foi lida de forma calma e corrida. Ele também não tem controle de ênfase palavra por palavra.
  - **Alavancas:**
    1. Gravar a voz base já no estilo pesado, com ênfase.
    2. Separar a palavra de impacto num trecho próprio, com `exaggeration` maior e `vel` um pouco menor.
    3. Usar `exaggeration` entre 0,6 e 0,7 e `cfg_weight` em 0,3.
    4. O próprio dono narrar o episódio inteiro (controle total). O alinhamento de palavras do `gerar.py` serve para gravação real também.
  - Nos roteiros, marque a ênfase com **negrito** e o respiro com `/`.
- **Voz base:** não clonar a voz de outros criadores.

### ElevenLabs (assinado em 30/11/2026, plano Starter, 40.000 caracteres/mês, renova dia 30)

- **Integração:** `testes_voz/elevenlabs/teste_elevenlabs.py` chama a API direto, sem Dreamina.
  - Comandos: `saldo`, `vozes`, `adicionar`, `gerar <voice_id> <modelo> "<texto>" <sufixo>`.
  - A chave fica em `.chave_elevenlabs.txt` nessa pasta. Nunca imprimir a chave nem colocá-la em outro lugar; a pasta tem `.gitignore`.
- **Modelo:** `eleven_v4` (o padrão do site). Aceita marcações de emoção em inglês entre colchetes, como `[nervous]` e `[whispers]`.
- **Vozes brasileiras da biblioteca**, já na conta: Dara de Alcantara (`ZPsRjgkcEZrCBONpMnfV`, jovem, tímida), Paulo Becker (`liAlPCvGDJ0qsfPupueo`, grave, narração) e Lax Whisper (`EeTjZnu1OfgjhGKT6ywY`, sussurrada). No plano grátis a API não usa vozes da biblioteca; só o Starter libera.
- **Custo:** ~5.500 caracteres por episódio longo como o Vigia, então o plano dá ~7 longos ou ~30 Shorts por mês.
- **Dreamina:** testado e não compensou. As vozes boas lá exigem VIP; sem assinatura, só o Seed TTS, com vozes em inglês.
- **Elenco de vozes escolhido pelo dono (Ep. 5):** narração Paulo Becker (`liAlPCvGDJ0qsfPupueo`), mãe Angel (`qiPEUVsraZ9jPQZFYhfc`), Léo e o Outro Weverton (`YbP0Eq5RE5uOoCEl7F3T`; o Outro com stability 0.8 / style 0.1, calmo demais de propósito), Dona Lurdes Lucinda (`fs3nd19KF2GO2hLTzkBm`).
- **Integrado no `vid-5/ep5.py`** (`USAR_EL`, `EL_VOZES`, `tts_el`). Usa `/with-timestamps`: o tempo de cada palavra vem do alinhamento por caractere da API (as legendas batem sem Whisper). Cache em `build/el_<hash>.mp3/json/wav`; mudar texto, voz ou ajuste gera de novo (e gasta caracteres). Na narração do ElevenLabs **não** se aplica o `tense_voice`.
- **Risada:** `[laughs]` sozinho é recusado (erro 400, texto vazio). Use `[laughs] Hahaha!`; o "hahaha" é tirado da legenda automaticamente.
- **Piloto do Ep. 5:** 86 s com ~1.100 caracteres. A primeira versão levou ~24 min porque a sombra do Outro era desfocada no mundo inteiro a cada quadro. Sem a sombra, caiu para ~10 min.
- **Episódio completo do Ep. 5:** 6:28 em 67 cenas, ~4.400 caracteres no total. O render levou ~1h20. Com o PC carregado (Docker Desktop + Firefox, só 0,7 GB de RAM livre), fica umas 3× mais lento: peça ao dono para fechar esses programas antes.
- **`timeout` no Windows:** o `timeout 560` nem sempre mata o Python na hora. O processo pode seguir rodando e cair depois. Antes de começar outro bloco, confira se não há `python`/`ffmpeg` do render rodando.


### Shorts feitos DO ZERO, não cortados do longo (feedback de 01/12/2026, Ep. 6)
- **Regra nova:** cada episódio tem o **vídeo no tamanho de vídeo (16:9)** e os **Shorts no tamanho de Short (vertical 9:16)**. Os Shorts **não reaproveitam a animação do longo**: a adaptação do Ep. 4 (re-render do longo em vertical) "ficou cortando, perdeu muita informação". Cada Short é montado do zero na vertical: cenários desenhados em 9:16, atores posicionados para a tela em pé, cartões (celular, anúncio, pinturas) do tamanho certo.
- O conteúdo é o **mesmo** do vídeo (história idêntica), dividido em **vários Shorts** que contam a história inteira. **No fim de cada Short:** chamada para ver o vídeo completo no canal.

### Shorts a partir de um vídeo longo (pedido do dono em 01/12/2026, feito no Ep. 4 — SUBSTITUÍDO pela regra acima)
- **Formato:** vertical **nativo** 1080x1920, renderizado de novo, **sem recortar** o 16:9 (recortar cortaria a legenda e deixaria tudo pequeno). Legenda em `CAP_Y=1480`, fonte 70.
- **Como rodar:** `EP4_SHORT=N python ep4.py`. Tem que ser por variável de ambiente, porque os processos de render no Windows reimportam o script. Para render em blocos: `timeout 560 sh build/render_shorts.sh`, que renderiza todos os shorts que faltam e continua do cache.
- **Cortes:** ficam em `SHORTS` no `ep4.py`. Cada short precisa de uma **cena de tensão**. A câmera centraliza nos personagens, segue o facho da lanterna nas cenas de lanterna e mantém a câmera original nos close-ups. Quando duas pessoas não cabem no quadro, `VCX = {cena: x}` foca em quem fala.
- **Faixa no topo:** "PARTE N" + "E SE VOCÊ FOSSE VIGIA NOTURNO?". Os capítulos são tirados.
- **Final:** do 1 ao penúltimo, cartão "ASSISTA O VÍDEO COMPLETO NO CANAL" com narração. O **último short não chama**.
- **Ep. 4:** 6 shorts (1:53, 1:12, 0:47, 0:58, 1:22, 0:43) em `vid-4/shorts/`, com títulos e descrições em `SHORTS_TITULOS_DESCRICOES.txt`. Render de ~1h.

---

## 8. Som

Tudo é **sintetizado em código** (numpy) dentro do `ep3.py`, a partir da linha `# === ÁUDIO ===`. Não há arquivos de som externos.

### Efeitos disponíveis (`sfx=[...]` em cada cena)

`whoosh`, `boom`, `hit`, `sting`, `creak` (rangido), `heartbeat`, `wind`, `crickets`, `click` (cadeado), `jingle` (chaves), `steps`, `tick` (relógio), `chime` (sorte/brilho), `beeps` + `vent` (UTI), `knock3` (3 batidas fortes), `knocks` (batidas por toda parte), `doortap`, `taps` (toc toc na janela), `rattle` (persiana), `scream`, `hum` (zumbido), `birds` (amanhecer). No Ep. 3 também há o assobio (`whistle_far`, `whistle_pass`, `whistle_near`, `whistle_loop`, `whistle_title`), uma melodia própria com distância e posição.

**Sintaxe:** `"nome@tempo"` ou `"nome@inicio~fim"` (corta o som no fim). O tempo pode ser um número, `"w:palavra+0.2"`, `"end-0.5"` ou `"pause+0.05"`. Volumes base na tabela `GAIN`.

**Automático:** whoosh baixo em todo corte e boom em todo capítulo.

### Mixagem (`build_audio`)

1. Narração em trilha própria (com `tense_voice` ou `mimic` conforme a voz).
2. Efeitos e assobio **abaixados enquanto alguém fala** (efeitos -14 dB, assobio -10 dB).
3. **Teto rígido:** nenhum trecho de 0,1 s dos efeitos passa de **-6,5 dB da mediana da fala**.
4. **Música:** trilha base normalizada 14 dB abaixo da fala e mais -6 dB enquanto há fala (≈ -20 dB). Com `music_off=True` na cena, a música some (silêncio dramático).
5. Checagem de NaN (`assert not np.isnan(...)`) antes de gravar.
6. ffmpeg mistura as 3 trilhas e aplica `loudnorm=I=-14:TP=-1.5:LRA=9` (padrão do YouTube) em AAC 192k.
7. O script imprime "efeito mais alto X dB vs fala média". Esse valor **precisa ser ≤ -6 dB**.

### Música (`music()`)

Trilha tensa original e sintetizada:

- cordas em lá menor (Am–F–Dm–E, 4 s por acorde);
- uma nota aguda (mi) sustentada com vibrato;
- piano esparso e grave;
- um grave suave em 55/110 Hz (o 110 Hz é audível no celular).

Não use grave abaixo de ~50 Hz como elemento principal: some no celular.

### Trilha de suspense (`music_suspense`, Ep. 4 em diante)

Pedida pelo dono no lugar do chiado de fundo. Sem nenhum ruído. Ela tem:
- um grave contínuo em ré (73/110/147 Hz);
- um pulso lento, que nem um coração, a cada 1,2 s;
- cordas tremulando em segunda menor (lá/si bemol);
- um agudo dissonante (ré/ré sustenido);
- piano grave esparso.

Cada camada cresce com a `tensao` da cena. O nível fica **~12 dB abaixo da fala nas pausas e ~18 dB abaixo enquanto alguém fala** (no Ep. 4 a mediana ficou em -18 dB). A trilha é cortada (`music_off`) nos silêncios antes dos sustos.

**Novos efeitos sonoros (Ep. 4):** `horn` (buzina), `vibe` (celular), `escada` (escada rolante), `vidro` (batidas na porta de vidro), `passos` (passos pesados subindo), `lock` (trava), `plim` (notificação), `static` (rádio, só por instantes).

---

## 9. Pipeline técnico

### Requisitos

- Windows, Python 3.11, `pip install numpy pillow edge-tts`.
- ffmpeg no PATH (usado o build 9.1 do gyan.dev).
- Internet para o edge-tts.

### Estrutura de um episódio (copiar `vid-3/`)

```
vid-N/
  epN.py      # roteiro (SHOTS) + render + áudio. Uso: python ep3.py [--plan | --frames | --shot N]
  rig.py      # esqueleto animado, poses, props
  chars.py    # rostos, cabelos, expressões
  cast.py     # elenco do episódio
  bgs.py      # cenários em código -> bg/*.png
  make_thumb.py   # capa 1080x1920
  bg/         # PNGs gerados pelo bgs.py
  build/      # cache: vozes (vo_*.wav/json), cenas (shot_NN_hash.mp4), trilhas
  roteiro historia.txt
  caso_assombrado_<nome>.mp4
  caso_assombrado_<nome>_DESCRICAO.txt
  capa_<nome>.jpg
```

### Comandos

- `python bgs.py`: gera os cenários.
- `python ep3.py --plan`: gera as vozes e mostra a duração de cada cena (rápido, não renderiza).
- `python ep3.py --shot 18`: salva 3 quadros da cena 18 em `build/frames/`, para conferir antes do render.
- `python ep3.py --frames`: 2 quadros de cada cena.
- `python ep3.py`: render completo (cenas em paralelo, 3 processos) + concat + áudio + mix final.
- `python make_thumb.py`: gera a capa.

### Como uma cena é definida (exemplo real)

```python
dict(bg="janela", segs=[("N", "A persiana subiu.")],
     cam=(1.0, 1.15, (0.5, 0.5), (0.5, 0.5)), dark=0.2,
     blind_up="w:subiu-0.25", fx=dict(shake=("w:subiu", "end")),
     sfx=["whistle_loop@0~end", "rattle@w:subiu-0.25", "boom@w:subiu+0.15"])
```

**Outras chaves de cena:** `actors`, `punch`, `notes` (partículas por um caminho), `tag`/`tags`, `clock_card`/`clock_text`, `slam`, `chapter=("CAPÍTULO UM","A SORTE")`, `title=True`, `cta=True`, `crack=True` (visão pela fresta da porta), `music_off`, `nocap` (sem legenda), `end_fade`, `red_pulse`, `door=dict(knocks=[...], amp, word)`, `feet` (sombra de pés sob a porta), `dawn`, `wallclock`, `tv`, `monitor`, `locks`, `blind_up`/`blind_open`/`blind_down`, `shadow`, `luck`, `sparkle`, `clippings`, `tums`. Cada uma corresponde a uma função de desenho no `ep3.py`. Para um episódio novo, crie as funções temáticas novas seguindo o mesmo padrão.

**Ritmo** (Ep. 3, aprovado): `LEAD, TAIL, GAPSEG = 0.04, 0.1, 0.08` (respiro mínimo entre falas), cenas de 2 a 7 s e uma ideia por cena.

### Cache e render

- **Vozes:** cache pelo md5 (voz + velocidade + tom + texto) em `build/vo_*.wav`.
- **Cenas:** `build/shot_NN_<hash>.mp4`. O hash junta o shot, as palavras e o código-fonte antes de `# === ÁUDIO ===` (mais o `rig.py`, `chars.py` e `cast.py`) com a data do PNG do cenário. Mudar só o áudio **não** re-renderiza o vídeo.
- **Tempo medido:** Ep. 3 (34 cenas, 2:46) ≈ 30 min do zero num PC de 8 núcleos. Mexer em algumas cenas leva só alguns minutos.
- **Memória:** tarefas longas em segundo plano já foram mortas por falta de RAM. Prefira rodar o render em primeiro plano, em blocos (`timeout 580 python ep3.py`, repetindo: o cache continua de onde parou). Se travar, reduza o `ProcessPoolExecutor(3)` para 2.
- **Prioridade:** os processos do ffmpeg rodam com prioridade baixa (`BELOW_NORMAL`). O dono costuma ter **várias sessões do Claude em paralelo**: cada vídeo tem sua pasta, e nunca se mexe nos arquivos ou processos de outra pasta.

---

## 10. Publicação

### Capa (`make_thumb.py`, 1080x1920)

Mesmo padrão nas 3 capas:

- **Topo:** selo vermelho inclinado (-6°) com borda branca. Exemplos: "3:03 DA MANHÃ", "CASO REAL · 2015".
- **Abaixo:** linha 1 em **branco**, Poppins Black ~128 ("NUNCA OLHE"); linha 2 em **amarelo com brilho laranja** ("O ASSOBIADOR").
- **Meio:** o elemento assustador (sombra/silhueta, sem mostrar a criatura de frente) com brilho frio atrás.
- **Embaixo:** 2 personagens **apavorados** (`terrified`, boca aberta) nas laterais.
- Topo escurecido em degradê para o texto ler bem, vinheta e "@CasoAssombrados" pequeno no rodapé.
- A capa personalizada de um Short é escolhida pelo **app do YouTube no celular**.

### Título

1 principal + 2 opções, em PT-BR, com gancho de curiosidade, CAPS nas palavras-chave, **no máximo 1 emoji** e `#shorts` no fim. Exemplo: *"Toda noite às 3:03, algo passa ASSOBIANDO na rua dela 😨 #shorts"*.

### Descrição (salva em `<video>_DESCRICAO.txt` e entregue em bloco copiável)

1. 2–3 linhas de gancho da história, sem spoiler do final.
2. Pergunta para os comentários (👇) + "Segue o @CasoAssombrados pra mais histórias de terror animadas."
3. Capítulos com os tempos reais do vídeo final (`00:00 ...`).
4. Crédito: 📖 título original + autor + link (no caso de creepypasta).
5. Hashtags: `#terror #creepypasta #historiasdeterror #animacao #shorts` + as do tema.

**Lembretes ao entregar:**

- Marcar "não é conteúdo para crianças".
- Na creepypasta, a frase "adaptada e narrada com autorização do autor" **só fica depois que o autor autorizar**. Pendente para o Ep. 3: falta a autorização de u/Grand_Theft_Motto, pedida por mensagem no Reddit.

---

## 11. Branding

- `make_brand2.py` gera `brand/logo_800x800.png` e `brand/banner_2560x1440.png`.
- Os fundos antigos em `brand/ai/` e `ep2_charlie/bg/` vieram do Figma AI e foram mantidos, mas **não se geram mais imagens por IA**.
- Fontes: `brand/fonts/` (Poppins).

---

## 12. Checklist de um episódio novo

1. Escolher um tema que a Gen Z conhece. Se for creepypasta de terceiro, anotar autor e link e pedir permissão.
2. `cp -r vid-12 vid-N` (sem a pasta `build/`, mas copiando as vozes `el_*` se forem reaproveitadas) e renomear `ep12.py` → `epN.py` (atualizar `OUT`, o título e o nome no `shot_key`).
3. Reescrever `cast.py` (elenco) e `bgs.py` (cenários novos, mantendo a `Canvas`), depois rodar `python bgs.py` e conferir os PNGs.
4. Escrever `SHOTS`: gancho → título → apresentação → capítulos → clímax com silêncio → desfecho → CTA. Ritmo rápido, falas curtas, pausas nos diálogos.
5. `python epN.py --plan` para conferir a duração (Short: meta ≤ 2:30, máximo 3:00; vídeo longo: mínimo 8 min, 16:9).
6. ~~Piloto de ~40 s~~ (abolido em 03/12/2026). O roteiro já passou pela curadoria cega (seção 0).
7. Conferir quadros com `--shot N`: legenda sem cobrir rostos, objetos na mão, personagens no chão.
8. Render completo e conferir o "efeito mais alto ≤ -6 dB".
9. Capa (`make_thumb.py`), título e descrição com os capítulos dos tempos reais.
10. Atualizar este guia com qualquer feedback novo do dono.
