# Automação do Caso Assombrado

O canal produz e publica sozinho, com o PC desligado:

| Quando (Brasília) | Onde | O quê |
|---|---|---|
| 02:00 | GitHub Actions (`mineracao.yml`) | Puxa resultados, retenção e concorrência do YouTube para `dados/` |
| 04:00 | Rotina do Claude na nuvem | Segue o `automacao/ORQUESTRADOR.md`: mineração → roteiro → curadoria cega → voz, som, animação e capa → controle de qualidade → `pronto_render` |
| a cada push na fila | GitHub Actions (`render-publica.yml`, Windows) | Renderiza, sobe para o YouTube como privado com hora marcada e marca `agendado` |
| 11:00 / 19:00 | Você, no YouTube Studio | Agenda/publica os vídeos que subiram como privados |
| a cada 30 min | GitHub Actions (`observador.yml`) | Observador do limite: se há vaga por fazer e a rodada do Claude parou (o limite acabou no meio), religa a rotina; enquanto o limite estiver esgotado, tenta de novo a cada hora |
| 21:00 | GitHub Actions (`vigia.yml`) | Confere se hoje e amanhã estão garantidos; se não, manda e-mail |

## Peças

- `config.json`: agenda, metas, regra da curadoria, concorrentes. **`inicio_automacao`**: data a partir da qual o vigia cobra a meta (`null` = desligado).
- `canal.py`: agenda e fila (`fila/<data>_<tipo>.json`). `python automacao/canal.py status`.
- `curadoria.py`: aplica a regra de aprovação e descarte às notas dos 3 curadores.
- `render_fila.py` e `publicar.py`: render e upload agendado.
- `minerar_canal.py` e `minerar_concorrencia.py`: dados para os agentes de mineração.
- `cota_elevenlabs.py`: caracteres do ElevenLabs que ainda sobram no mês.
- `vigia.py`: o alerta.
- `.claude/agents/`: os 9 agentes (3 mineradores, roteirista, curador cego, narrador, sonoplasta, animador, capista).

## Configuração (uma vez só)

### 1. GitHub
1. Crie um repositório **vazio** em github.com (sem README).
2. Me passe o endereço: eu ligo a pasta do canal a ele e envio os arquivos. O `.gitignore` deixa de fora `lixo/`, as chaves, os caches e os `.mp4`.
3. Em **Settings → Secrets and variables → Actions → New repository secret**, crie:
   - `ELEVENLABS_API_KEY`: a chave do ElevenLabs.
   - `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`: vêm do passo 2.
   - E-mail de alerta (opcional; sem ele, o GitHub manda o aviso padrão de "workflow falhou"): `SMTP_HOST` = `smtp.gmail.com`, `SMTP_USER` = o Gmail que envia, `SMTP_PASS` = uma **senha de app** do Google (myaccount.google.com → Segurança → Senhas de app), `ALERTA_PARA` = o e-mail que recebe.

### 2. Google Cloud (acesso ao canal)
1. console.cloud.google.com → crie um projeto ("caso-assombrado").
2. **APIs e serviços → Biblioteca**: ative a **YouTube Data API v3** e a **YouTube Analytics API**.
3. **Tela de consentimento OAuth**: tipo Externo, preencha nome e e-mail e adicione a sua conta como usuário de teste. Depois clique em **Publicar app** (em produção). Sem isso, o acesso expira a cada 7 dias.
4. **Credenciais → Criar credenciais → ID do cliente OAuth → App para computador**. Baixe o JSON e salve como `automacao/segredos/client_secret.json`.
5. No PC, rode `python automacao/yt_autorizar.py`, entre com a conta **do canal** e autorize. Copie os 3 valores de `automacao/segredos/token.json` para os Secrets do passo 1.3.
6. **Publicação:** sem a auditoria da API (decisão de 04/12/2026), os vídeos sobem **privados** e você agenda cada um no YouTube Studio (o horário previsto está em `fila/<id>.json`, campo `publicar_em`). **Teste A/B nos longos:** a capa A e o título A sobem com o vídeo. Ao agendar, abra "Testar e comparar" e ponha as capas B e C (`eps/<id>/capa_b.jpg` e `capa_c.jpg`, no GitHub) e os títulos B e C (`titulos_ab` em `fila/<id>.json`). Shorts não têm teste A/B. **Vídeo relacionado (meta de 04/12/2026):** ao agendar **qualquer Short**, em "Vídeo relacionado" escolha o longo indicado em `relacionado` no `fila/<id>.json` (o último longo no ar). O Short continua sendo uma história própria, feita para trazer inscritos; o link só dá um caminho a mais até o longo. **Etiqueta de IA:** todo vídeo já sobe marcado como "conteúdo alterado ou sintético" (o `publicar.py` faz isso sempre). Ao agendar no Studio, não desmarque essa opção. Vídeos enviados antes dessa regra: `python automacao/publicar.py ia todos`. Se um dia quiser automatizar a publicação, as respostas do formulário de auditoria estão em `automacao/AUDITORIA_YOUTUBE.md`.
7. Para enviar capa personalizada, o canal precisa estar verificado por telefone (youtube.com/verify).

### 3. Rotina do Claude na nuvem
A rotina diária das 04:00 roda o `automacao/ORQUESTRADOR.md` num ambiente de nuvem do Claude e dá push no `main`. Antes de eu criá-la:
1. **Ligue o GitHub à sua conta do Claude:** https://claude.ai/connect-github (dê acesso ao repositório `caso-assombrado`). Sem isso a nuvem não consegue clonar o repositório.
2. **Ambiente da nuvem** (claude.ai/code): na tela de nova sessão, clique no primeiro botão da linha embaixo da caixa de mensagem (o seletor de ambiente) → **New environment**. Nome: `caso-assombrado`.
   - **Network access:** **Full**. (No Limited, o narrador não alcança a edge-tts nem o ElevenLabs.)
   - **Environment variables:** `ELEVENLABS_API_KEY=<a chave do ElevenLabs>` (a mesma do Secret do GitHub).
   - **Setup script:** `apt-get update && apt-get install -y ffmpeg && pip install numpy==2.4.3 pillow==12.1.1 edge-tts==7.3.1 requests`
     (o script roda como root; o orquestrador também confere as ferramentas no começo de cada rodada)
   - **Add environment**. Para editar depois: no mesmo seletor, passe o mouse sobre o ambiente e clique na engrenagem.
3. Me avise: eu crio a rotina (04:00 de Brasília = `0 7 * * *` em UTC) e rodo uma vez na hora para conferir.

Na nuvem não há as fontes do Windows: os quadros de conferência (`--frames`) usam a Poppins no lugar delas. O vídeo final é renderizado no GitHub Actions (Windows), com as fontes certas.

### 3a. Observador do limite (religar a rotina quando o limite do Claude virar)
A sessão do Claude não consegue ler quanto resta do próprio limite, e quando ele acaba o Claude para de rodar. Por isso o observador roda fora do Claude, no GitHub Actions (`observador.yml` + `automacao/observador.py`), a cada 30 min. A rotina dá sinal de vida a cada etapa (`canal.py rodada ...` → `automacao/estado_rodada.json`). Se há vaga por fazer e não chega sinal há 2 h, o observador religa a rotina pela API. Enquanto o limite estiver esgotado, a tentativa é recusada sem custo e ele tenta de novo a cada hora. Quando o limite vira, a rotina volta e continua de onde parou.
Para ligar (uma vez só):
1. Em https://claude.ai/code/routines abra a rotina **"Caso Assombrado: produção do dia (04:00)"** → editar → **Add another trigger → API** → **Generate token**. Copie o token (só aparece uma vez).
2. No GitHub: **Settings → Secrets and variables → Actions → New repository secret**: `CLAUDE_ROTINA_TOKEN` = o token.
3. **Rotina a cada 2 h (o relógio confiável):** o agendamento do GitHub atrasa horas ou pula execuções (em 05/12 o observador ficou 3 h sem rodar e a retomada não aconteceu). Por isso a rotina do Claude roda a cada 2 h: em https://claude.ai/code/routines, editar a rotina → horário → **Custom** → `0 */2 * * *`. Ela começa com `canal.py trabalho` e termina na hora se não houver o que fazer ou se outra rodada estiver viva (custa quase nada); se o limite estiver esgotado, a execução é recusada sem custo e a próxima pega. O observador do GitHub continua como reforço (roda na hora a cada mudança na fila).
4. Para testar: **Actions → observador do limite do Claude → Run workflow**. Para desligar: `"observador": {"ligado": false}` no `config.json`.

### 3b. O modelo dos episódios (`modelo/`)
Cada vídeo nasce de uma cópia do `modelo/` (`python automacao/canal.py preparar <id>`), dividida por agente: `falas.py` (narrador), `sons.py` (sonoplasta), `visual.py` + `cast.py` + `cenas.py` (animador), `make_thumb.py` (capista). O `ep.py` junta tudo e o `motor.py` é o motor 2.5D aprovado do vid-12, agora nos dois formatos (Short 1080x1920 e longo 1920x1080, escolhido no `config_ep.py`). O modelo vem com um exemplo ("O Outro") que roda nos dois formatos; para testar: `cd modelo && python cenas.py && python ep.py --frames`.
As vozes do ElevenLabs ficam em `eps/<id>/voz_cache/` e vão para o git, para o render no Actions não pagar a voz de novo.

### 4. Ligar
Defina `"inicio_automacao": "AAAA-MM-DD"` no `config.json` (o primeiro dia que precisa estar no ar). Para testar o e-mail: **Actions → vigia da meta → Run workflow**, marcando "Mandar um e-mail de teste".

## Custos e limites conhecidos
- **Render:** um Short de 88 s leva ~9 min no PC do dono. No Actions (2–4 núcleos), conte com o dobro ou mais. A meta da semana dá algo como 10–12 h de render.
  - **Repositório público:** minutos grátis e sem limite (o código e os roteiros ficam visíveis).
  - **Repositório privado:** 2.000 minutos grátis por mês, e minuto de Windows conta em dobro. O que passar disso é pago.
- **ElevenLabs:** o plano Starter tem 40 mil caracteres por mês. A meta pede cerca de 150 mil (um longo de 8 min tem ~7 mil). O narrador usa ElevenLabs enquanto houver cota e passa para o edge-tts (grátis) quando ela acaba.
- **Limite do Claude:** se acabar no meio do dia, o trabalho já feito fica salvo no git, o observador religa a rotina quando o limite virar (seção 3a) e o vigia das 21:00 avisa se mesmo assim faltar vídeo.

## Meta de monetização
A meta (10 inscritos/dia, 4 longos/semana, 2.500 views válidas e 36% de retenção por longo, prazo 04/03/2027) está em `config.json` → `meta`. A posição sai todo dia em `dados/META.md`. Para usar o export do seu painel de métricas: salve o JSON em `dados/meta/painel_<data>.json`, faça commit e push; a rotina roda `python automacao/meta.py --painel <arquivo>`.
