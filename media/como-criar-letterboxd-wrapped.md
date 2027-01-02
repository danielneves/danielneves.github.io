# Como criar um Wrapped de filmes com IA

Este guia documenta como foi construído o **Letterboxd Wrapped 2026 de Daniel Neves** e como adaptar a ideia para outra pessoa, usando a IA de sua preferência (ChatGPT, Claude, Gemini ou outra).

## 1. Resultado esperado

Uma retrospectiva navegável, responsiva e em português, com identidade visual própria inspirada na linguagem de dados do Letterboxd, sem copiar sua interface. Deve incluir:
- resumo do ano e estatísticas;
- filmes mais bem avaliados;
- distribuição mensal e ritmo semanal;
- hábitos, reassistidas e recortes por ano de lançamento;
- comparação histórica, quando houver dados consistentes;
- uma arte vertical de resumo para compartilhar.

## 2. Dados necessários

Exporte o diário do Letterboxd em CSV (Settings → Import & Export → Export Your Data). Para cada sessão, preserve pelo menos:
- Date: data em que assistiu;
- Name: título;
- Year: ano de lançamento;
- Rating: nota, quando houver;
- Rewatch: se foi reassistido.

Não confunda sessões com filmes distintos: cada linha do diário é uma sessão; para contar títulos distintos, deduplique por título + ano de lançamento dentro do período. Calcule média apenas com registros avaliados. Conte reassistidas usando o campo Rewatch.

Para comparação histórica, use exports equivalentes de cada ano. Se usar outra base, registre a origem e as limitações. Não complete lacunas com estimativas.

## 3. Preparação e validação

1. Guarde o CSV original sem alterações.
2. Normalize datas e notas; confira registros sem avaliação.
3. Filtre pelo ano da data de visualização, não pelo ano de lançamento.
4. Calcule totais, títulos distintos, média, reassistidas, dias ativos, meses de pico e semanas ativas.
5. Confira manualmente alguns registros e os totais contra o Letterboxd.
6. Registre a cobertura temporal e os campos ausentes.

## 4. Construção

Neste projeto, os dados de 2026 estão em `media/letterboxd-2026.json`; os dados e capas são consumidos por `media/wrapped-letterboxd-2026.html`. A página é HTML, CSS e JavaScript, sem framework obrigatório. O resumo compartilhável é desenhado no navegador com Canvas em PNG vertical 1080 × 1920.

Para reproduzir:
1. Converta o export em JSON estruturado, mantendo cada sessão e os campos acima.
2. Gere um resumo anual e, se possível, um arquivo de posters com URLs locais.
3. Construa a página com seções narrativas curtas, gráficos legíveis e layout mobile-first.
4. Para comparações históricas, inclua uma tabela de metodologia e não misture fontes sem explicação.
5. Gere a arte PNG com Canvas, usando os mesmos dados validados da página.

## 5. Prompt para sua IA

Copie e adapte:

> Quero criar um Wrapped pessoal do Letterboxd. Analise os arquivos anexados e construa uma retrospectiva web em português, com HTML/CSS/JavaScript responsivo e uma arte PNG vertical 1080×1920. Primeiro audite os dados e apresente os cálculos; não invente valores nem preencha lacunas. Diferencie sessões de filmes distintos, calcule média apenas das notas existentes e use o campo Rewatch para reassistidas. Inclua resumo anual, Top 10/5 de filmes mais bem avaliados, evolução mensal, distribuição semanal interativa, hábitos e comparação histórica se houver dados. Use gráficos interativos apenas quando facilitarem explorar os dados. Crie uma experiência mobile-first, acessível, com boa hierarquia visual, e inclua uma nota metodológica com cobertura, fontes e limitações. Antes de alterar arquivos existentes, faça backup e peça aprovação do plano.

## 6. Qualidade e publicação

- Teste em iPhone e desktop; verifique cards, navegação, gráficos e downloads.
- Confira se não há textos cortados, elementos sobrepostos ou erros no console.
- Valide a sintaxe JavaScript e teste a geração do PNG.
- Publique em GitHub Pages ou hospedagem equivalente.
- Mantenha os dados-fonte e a metodologia versionados junto do projeto.

## 7. Referência desta implementação

- Página: [Letterboxd Wrapped 2026](https://danielneves.com/media/wrapped-letterboxd-2026.html)
- Dados: `media/letterboxd-2026.json`
- Capas: `media/movie-posters.json`
- Arte: gerada no navegador a partir do Canvas e dos dados do diário.

**Importante:** os dados pessoais de Daniel não fazem parte deste guia. Use seus próprios exports e substitua identidade, textos e métricas antes de publicar.
