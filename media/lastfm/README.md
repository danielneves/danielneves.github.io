# Arquivo Last.fm

Perfil monitorado: [danielnbl](https://www.last.fm/user/danielnbl)

## Como funciona

- O GitHub Actions consulta o feed público de faixas recentes uma vez por semana, às segundas-feiras às 09:00 (horário de Fortaleza).
- Cada audição é guardada em `plays.json`, com identificador para deduplicação.
- Os registros são agrupados por mês no fuso `America/Fortaleza`.
- Cada arquivo mensal contém o Top 3 de álbuns, agrupados por artista + álbum e ordenados pela quantidade de audições.
- `index.json` lista os meses disponíveis para o site e o artista mais ouvido nos últimos 60 dias.

## Arquivos

- `plays.json`: histórico incremental de audições capturadas.
- `YYYY-MM.json`: snapshot mensal e ranking dos três álbuns mais ouvidos.
- `index.json`: índice dos snapshots e destaque do artista mais ouvido nos últimos 60 dias.

## Política de snapshots estáticos

- `plays.json` é o banco local append-only: novas audições são acrescentadas e deduplicadas por timestamp/faixa.
- O Top 3 do mês vigente é recalculado uma vez por semana.
- Quando o mês termina, seu `YYYY-MM.json` passa a ser imutável. As execuções seguintes não reabrem nem recalculam meses fechados.
- O hero mostra o artista mais ouvido nos últimos 60 dias, consultando o gráfico oficial do Last.fm por intervalo de datas. Sem acesso à API, só exibe um artista quando o arquivo local cobre os 60 dias completos.
- A consulta histórica à API não é executada no workflow semanal. O backfill de 2026 só acontece quando alguém dispara manualmente o workflow e marca `backfill_2026`; arquivos mensais já existentes são sempre preservados.

Para a conta gratuita, a leitura de histórico via API foi restringida pelo Last.fm a partir de 1º de dezembro de 2026. A chave para consultar gráficos exige Last.fm Pro; os métodos gratuitos restantes são voltados a scrobbling/now playing. Um backup exportado de scrobbles permite preencher os meses sem depender desse acesso.

## Limitações e integridade dos dados

A fonte é o serviço comunitário [lfm.xiffy.nl](https://lfm.xiffy.nl/), não uma API oficial do Last.fm. A implementação consultada chama `user.getrecenttracks` sem solicitar um limite maior, portanto usa o limite padrão de 50 faixas por consulta. A rotina semanal respeita a preferência por baixa frequência, mas pode subcontar reproduções quando houver 50 ou mais faixas na janela de sete dias. O coletor emite um alerta se detectar esse risco. Audições perdidas enquanto o workflow ou a fonte estiver indisponível não podem ser recuperadas com garantia.

As imagens de capa recebidas no RSS são baixadas e guardadas em `media/assets/covers/lastfm/`; os JSONs mensais apontam para esses arquivos locais, sem hotlink para imagens externas.

O artista em destaque no hero usa o gráfico de artistas do Last.fm consultado para a janela móvel exata de 60 dias. Essa consulta requer a chave de API Pro já configurada no secret LASTFM_API_KEY. Se a consulta não estiver disponível, o coletor calcula um resultado provisório a partir do arquivo local, mas marca a cobertura como incompleta; nesse caso, o site informa que o histórico está em formação em vez de apresentar um ranking enganoso.

A descoberta é considerada nova quando a primeira audição daquele álbum aparece no histórico coletado. Isso significa **primeira descoberta registrada pelo nosso monitoramento**, não necessariamente a primeira audição de toda a vida do perfil.

O parser só contabiliza itens que tragam data, artista e álbum. Se o formato do feed mudar ou deixar de fornecer o álbum, esses itens serão ignorados em vez de gerar dados incorretos.

O monitoramento incremental por RSS não reconstrói meses anteriores à sua ativação. No estado atual, o histórico local disponível começa em 18/12/2026 e contém 49 audições capturadas até 19/12/2026; por isso, apenas dezembro de 2026 tem um Top 3 verificável neste arquivo.

Para recuperar os gráficos mensais históricos de 2026, o workflow suporta o método oficial `user.getWeeklyAlbumChart` do Last.fm, consultado por intervalo de datas. O método não exige uma sessão autenticada da conta, mas exige uma chave de API. **Desde 1º de dezembro de 2026, criar uma chave nova e consultar endpoints de leitura da API exigem uma conta Last.fm Pro**; a exceção gratuita anunciada cobre somente métodos de scrobble, atualização de faixa atual e autenticação básica, não a leitura dos gráficos. A chave deve pertencer a uma conta Pro e ser cadastrada no repositório como secret `LASTFM_API_KEY` em **Settings → Secrets and variables → Actions**. Com esse secret, execute manualmente o workflow e marque `backfill_2026` para buscar apenas os meses de 2026 ainda sem arquivo local. As execuções semanais não repetem o backfill. Sem uma chave válida associada ao Pro, o coletor continua usando apenas as audições capturadas pelo RSS.

O serviço RSS comunitário pode mudar ou ficar indisponível; os JSONs já salvos permanecem no histórico.


## Backup completo

Para calcular um Top 3 confiável de todos os meses de 2026, o melhor insumo é um export de scrobbles com artista, álbum, faixa e data/hora. Aceitamos CSV, JSON ou SQLite. O histórico atualmente arquivado por RSS é apenas uma janela recente de 50 faixas por consulta e não reconstrói o ano inteiro.


### Importar um backup completo

Quando você enviar o backup, ele pode ser CSV, JSON ou SQLite. O importador offline fica no repositório:

```bash
python scripts/import_lastfm_backup.py /caminho/para/backup.csv
```

O CSV precisa trazer, no mínimo, artista, álbum, faixa e timestamp (ou data/hora). O SQLite pode usar a tabela `scrobbles` com colunas `uts_timestamp`, `artist`, `album` e `track`, como no esquema do `lastfm-to-sqlite`. O importador filtra 2026, deduplica e incorpora as audições em `plays.json`, recalculando os snapshots mensais uma única vez. Depois disso, o workflow semanal só atualiza o mês vigente e o destaque do hero.

## Wrapped 2026

A página `media/wrapped-2026.html` consome `wrapped-2026.json`, gerado por
`scripts/build_wrapped.py` a partir dos scrobbles individuais do backup
(CSV com `uts`, `artist`, `album`, `track`) somados ao `plays.json` deste
repositório, com deduplicação por minuto + artista + faixa e agrupamento no
fuso `America/Fortaleza`.

Cobertura da edição atual: 2026 de 1º de janeiro a 21 de dezembro de 2026,
às 17h22, total de 9.524 reproduções. Dezembro está parcial, os dias 22 a 31
de dezembro não estão na base e a comparação com 2024 e 2025 usa o mesmo
período nos três anos. A base individual disponível começa em 31 de dezembro
de 2023 à noite, então os anos de 2006 a 2023 do perfil não entram nas
análises. Rankings de artistas, faixas e álbuns são calculados dos scrobbles
individuais, nunca da soma de Top 3 mensais.

Gêneros: classificação por artista a partir de gêneros e tags do MusicBrainz,
agrupados em categorias amplas em português. O agrupamento é interpretação
editorial e fica registrado, com fonte, método, mapeamento e cobertura,
dentro de `wrapped-2026.json`. Plays de artistas sem classificação confiável
ficam fora dos percentuais de gênero.

Para regenerar com um backup mais completo:

```bash
python3 scripts/build_wrapped.py /caminho/para/backup.csv --genres /caminho/para/genres.json
```
