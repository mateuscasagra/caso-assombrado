# Auditoria da API do YouTube (liberar a publicação pública)

Enquanto o projeto do Google Cloud não passa pela auditoria, todo vídeo enviado pela API fica **preso como privado**
(inclusive os agendados). Esta página traz as respostas prontas para o formulário, que é em inglês.

- **Formulário:** https://support.google.com/youtube/contact/yt_api_form
  ("YouTube API Services - Audit and Quota Extension Form")
- **Prazo:** de alguns dias a algumas semanas. A resposta chega no e-mail de contato. Às vezes pedem mais
  detalhes ou um vídeo da ferramenta; responda pelo próprio e-mail.
- **Cota:** a cota padrão (10.000 unidades/dia) dá e sobra. Um upload gasta 1.600, a capa 50 e a mineração
  menos de 100. **Não peça aumento de cota**: marque só a auditoria. Um pedido de cota só atrasa a análise.

## Antes de enviar (2 min)

1. **Tela de consentimento publicada:** console.cloud.google.com → Google Auth Platform → **Público-alvo**
   (Audience). Precisa estar **"Em produção"**. Se estiver em "Teste", clique em **Publicar app**. Sem isso, o token
   expira a cada 7 dias e a automação para. O Google pode avisar que o app "não foi verificado": tudo bem para uso
   próprio, porque só a sua conta autoriza.
2. **Site e política no ar** (conferido em 04/12/2026, os dois abrem):
   - https://mateuscasagra.github.io/caso-assombrado/
   - https://mateuscasagra.github.io/caso-assombrado/privacidade.html
3. **E-mail de contato da política:** a página mostra `mateus.zandoncasagrande@gmail.com`. Confira se é esse mesmo,
   porque o Google pode escrever para ele.

## Respostas

| Campo | Resposta |
|---|---|
| Request type | **Audit only** (sem quota extension) |
| Organization / Individual | Individual (pessoa física, dono do canal) |
| Contact name / email | Seu nome e o Gmail **da conta dona do canal** |
| Organization name | Caso Assombrado |
| Organization website | https://mateuscasagra.github.io/caso-assombrado/ |
| YouTube channel | https://www.youtube.com/@CasoAssombrados |
| Google Cloud project number | `140201901745` |
| Google Cloud project ID | `lateral-linker-516701-j1` |
| API client name | Caso Assombrado Automação |
| APIs used | YouTube Data API v3, YouTube Analytics API |
| OAuth scopes | `youtube.upload`, `youtube`, `yt-analytics.readonly` |
| Is the API client available to the public? | **No**, internal tool used only by the channel owner |
| Number of users | 1 |
| API client link | https://mateuscasagra.github.io/caso-assombrado/ |
| Privacy policy URL | https://mateuscasagra.github.io/caso-assombrado/privacidade.html |
| Does it display YouTube data to other users? | No |

### "Describe how your API client uses YouTube API Services"

> Caso Assombrado Automação is a private, internal tool used only by the owner of the YouTube channel
> "Caso Assombrado" (@CasoAssombrados), a Brazilian channel of original animated horror stories. It has exactly one
> user (the channel owner) and is not offered to anyone else.
>
> It does three things, always authenticated with OAuth as the channel owner:
>
> 1. **Upload and schedule the channel's own videos** (`videos.insert` with `status.privacyStatus=private` and
>    `status.publishAt`, then `thumbnails.set`). Videos are produced by the owner and scheduled to go public at fixed
>    times (11:00 and 19:00 Brasília time). Because the project is unaudited, these scheduled videos stay locked as
>    private, which is why we are requesting this audit.
> 2. **Read the channel's own analytics** (YouTube Analytics API `reports.query` for views, watch time, average view
>    duration, audience retention by elapsed time ratio and subscribers gained) plus `channels.list(mine=true)`,
>    `playlistItems.list` and `videos.list` for the channel's own uploads. This is used privately to understand where
>    viewers stop watching and to improve the next videos.
> 3. **Read public metadata of about 10 other channels in the same genre** (`channels.list(forHandle)`,
>    `playlistItems.list`, `videos.list`: title, duration, publish date and view count of their latest uploads)
>    to see which topics are performing. No data from viewers, commenters or other users is accessed.
>
> The tool runs as scheduled jobs (GitHub Actions) once or twice a day. It has no user interface and does not
> display YouTube data to anyone other than the channel owner. Data is refreshed daily and used only for the
> owner's own content planning; it is never sold, shared or used for advertising. Estimated usage: about 2 uploads
> and 2 thumbnails per day plus about 100 units of read calls, well below the default 10,000 units/day quota.

### Se pedirem documentos ou vídeo da ferramenta

Grave a tela por 1 a 2 minutos mostrando:
1. o terminal rodando `python automacao/minerar_canal.py` e o `dados/RESUMO_CANAL.md` que ele gera;
2. no YouTube Studio, um vídeo enviado pela ferramenta, privado com data de publicação marcada;
3. a tela de consentimento OAuth com os 3 escopos.

Suba em "não listado" no YouTube ou no Google Drive e mande o link.
