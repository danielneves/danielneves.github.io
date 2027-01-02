# Como criar um Wrapped musical com Last.fm e IA

Este guia registra a arquitetura do **Last.fm Wrapped 2026 de Daniel Neves** e explica como adaptar o projeto usando a IA de sua preferência (ChatGPT, Claude, Gemini ou outra).

## 1. Resultado esperado

Uma retrospectiva musical web com:
- total de scrobbles e diversidade de artistas, faixas e álbuns;
- comparação anual em períodos equivalentes;
- Top 10 artistas, faixas e álbuns;
- rankings mensais e evolução de estilos;
- gêneros com fonte e cobertura explícitas;
- destaques e anomalias calculados a partir dos scrobbles;
- uma arte de resumo compartilhável.

## 2. Dados necessários

O ideal é um export completo do histórico de scrobbles, em CSV, JSON ou SQLite, com:
- timestamp ou data/hora;
- artista;
- álbum;
- faixa;
- MBID quando disponível.

O CSV usado pelo script deste projeto espera as colunas `uts`, `artist`, `album` e `track`. Um SQLite pode usar a tabela `scrobbles` com `uts_timestamp`, `artist`, `album` e `track`.

Não calcule rankings anuais somando Top 3 mensais: use scrobbles individuais. Converta timestamps para um fuso horário declarado antes de agrupar por dia/mês/ano. Deduplicate com uma regra documentada e verifique o resultado.

## 3. Pipeline deste projeto

- `scripts/build_wrapped.py`: gera `media/lastfm/wrapped-2026.json` a partir do backup de scrobbles e dos dados locais.
- `media/wrapped-2026.html`: consome o JSON e monta as 13 telas do Wrapped.
- `media/lastfm/README.md`: documenta coleta, cobertura e limitações.
- Capas ficam no repositório e são referenciadas pelo JSON.

Para regenerar os dados com um backup:
```bash
python3 scripts/build_wrapped.py /caminho/para/backup.csv --genres /caminho/para/genres.json
```

## 4. Gêneros e metadados

A classificação de gêneros desta implementação usa gêneros e tags do MusicBrainz por artista e os agrupa em categorias amplas em português. Isso é uma interpretação editorial, não uma taxonomia oficial do Last.fm ou do MusicBrainz. Artistas sem classificação confiável devem permanecer sem classificação; não atribua gênero pelo nome ou por suposição.

Guarde a fonte, o método, o mapeamento e a porcentagem de plays classificados. Para imagens, prefira capas locais e registre a origem.

## 5. Construção da página e da arte

1. Audite os dados antes de desenhar a interface.
2. Gere um JSON com totais, rankings, séries mensais, comparação anual, outliers e cobertura.
3. Monte a página com HTML/CSS/JavaScript e visualizações que ajudem a interpretar os dados.
4. Gere uma arte PNG vertical com Canvas ou SVG, usando os mesmos valores validados.
5. Inclua uma nota metodológica visível: período, fuso, origem, lacunas e regras de cálculo.

## 6. Prompt para sua IA

> Quero criar um Last.fm Wrapped pessoal. Analise meu export de scrobbles e construa uma retrospectiva web responsiva em português, além de uma arte vertical 1080×1920 para compartilhar. Primeiro audite os dados: valide timestamps, fuso horário, duplicatas e cobertura. Calcule rankings a partir de scrobbles individuais, nunca somando rankings mensais. Inclua total de plays, artistas/faixas/álbuns únicos, Top 10, evolução mensal, comparação de períodos equivalentes, gêneros apenas quando houver fonte confiável e anomalias estatísticas. Não invente dados. Mostre claramente períodos incompletos e cobertura de metadados. Crie gráficos interativos apenas quando melhorarem a exploração, mantenha a experiência mobile-first e documente pipeline, scripts, dependências e publicação. Antes de modificar arquivos existentes, faça backup e apresente o plano.

## 7. Qualidade e publicação

- Teste em telas pequenas e grandes.
- Confira rankings contra uma amostra do export.
- Valide o JavaScript e os cálculos.
- Verifique carregamento de capas, navegação e compartilhamento.
- Publique em GitHub Pages ou hospedagem equivalente.
- Versione scripts, dados derivados e documentação; não publique o backup pessoal bruto.

## 8. Referência desta implementação

- Página: [Last.fm Wrapped 2026](https://danielneves.com/media/wrapped-2026.html)
- Dados derivados: `media/lastfm/wrapped-2026.json`
- Gerador: `scripts/build_wrapped.py`
- Documentação de dados: `media/lastfm/README.md`

**Limitação da edição de Daniel:** a base usada nesta versão cobre 1º de janeiro a 21 de dezembro de 2026, às 17h22, no fuso America/Fortaleza. Dezembro é parcial e os anos de 2006 a 2023 não entram na análise. Não trate esses dados como um ano completo.
