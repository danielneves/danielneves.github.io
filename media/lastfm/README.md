# Arquivo Last.fm

Perfil monitorado: [danielnbl](https://www.last.fm/user/danielnbl)

## Como funciona

- O GitHub Actions consulta o feed público de faixas recentes uma vez por semana, às segundas-feiras às 09:00 (horário de Fortaleza).
- Cada audição é guardada em `plays.json`, com identificador para deduplicação.
- Os registros são agrupados por mês no fuso `America/Fortaleza`.
- Cada arquivo mensal contém o Top 3 de álbuns, agrupados por artista + álbum e ordenados pela quantidade de audições.
- `index.json` lista os meses disponíveis para o site e o artista mais ouvido nos últimos 15 dias de audições registradas.

## Arquivos

- `plays.json`: histórico incremental de audições capturadas.
- `YYYY-MM.json`: snapshot mensal e ranking dos três álbuns mais ouvidos.
- `index.json`: índice dos snapshots e destaque do artista mais ouvido nos últimos 15 dias de audições registradas.

## Limitações e integridade dos dados

A fonte é o serviço comunitário [lfm.xiffy.nl](https://lfm.xiffy.nl/), não uma API oficial do Last.fm. A implementação consultada chama `user.getrecenttracks` sem solicitar um limite maior, portanto usa o limite padrão de 50 faixas por consulta. A rotina semanal respeita a preferência por baixa frequência, mas pode subcontar reproduções quando houver 50 ou mais faixas na janela de sete dias. O coletor emite um alerta se detectar esse risco. Audições perdidas enquanto o workflow ou a fonte estiver indisponível não podem ser recuperadas com garantia.

As imagens de capa recebidas no RSS são baixadas e guardadas em `media/assets/covers/lastfm/`; os JSONs mensais apontam para esses arquivos locais, sem hotlink para imagens externas.

O artista em destaque no hero é calculado a partir das reproduções guardadas na janela móvel dos últimos 15 dias. Como a coleta é semanal, o destaque representa a janela observada na última execução e pode ficar desatualizado até a próxima coleta. Ele considera somente as audições capturadas pelo monitoramento.

A descoberta é considerada nova quando a primeira audição daquele álbum aparece no histórico coletado. Isso significa **primeira descoberta registrada pelo nosso monitoramento**, não necessariamente a primeira audição de toda a vida do perfil.

O parser só contabiliza itens que tragam data, artista e álbum. Se o formato do feed mudar ou deixar de fornecer o álbum, esses itens serão ignorados em vez de gerar dados incorretos.

O monitoramento incremental por RSS não reconstrói meses anteriores à sua ativação. No estado atual, o histórico local disponível começa em 18/12/2026 e contém 49 audições capturadas até 19/12/2026; por isso, apenas dezembro de 2026 tem um Top 3 verificável neste arquivo.

Para recuperar os gráficos mensais históricos de 2026, o workflow suporta o método oficial `user.getWeeklyAlbumChart` do Last.fm, consultado por intervalo de datas. O método não exige uma sessão autenticada da conta, mas exige uma chave de API. **Desde 1º de dezembro de 2026, criar uma chave nova e consultar endpoints de leitura da API exigem uma conta Last.fm Pro**; a exceção gratuita anunciada cobre somente métodos de scrobble, atualização de faixa atual e autenticação básica, não a leitura dos gráficos. A chave deve pertencer a uma conta Pro e ser cadastrada no repositório como secret `LASTFM_API_KEY` em **Settings → Secrets and variables → Actions**. Com esse secret, uma execução manual ou a próxima execução semanal tentará buscar os Top 3 dos meses de 2026 e guardar as capas localmente. Sem uma chave válida associada ao Pro, o coletor continua usando apenas as audições capturadas pelo RSS.

O serviço RSS comunitário pode mudar ou ficar indisponível; os JSONs já salvos permanecem no histórico.
