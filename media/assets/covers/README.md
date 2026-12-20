# Capas locais do arquivo de mídia

As imagens são copiadas para este repositório por `scripts/sync_media_covers.py` e servidas localmente em `media/assets/covers/`. A interface não usa URLs de terceiros para capas estáticas.

| Arquivo | Item | Origem |
|---|---|---|
| `ocarina-of-time.png` | The Legend of Zelda: Ocarina of Time | [SteamGridDB](https://www.steamgriddb.com/grid/768027) |
| `grand-theft-auto-vi-ps5.jpg` | Grand Theft Auto VI (PS5) | [BestPrice](https://www.bestprice.gr/cat/8273/ps5-games/f/1_2808_1448_84436/rockstar-games-2026.html) |
| `metaphor-refantazio-switch2.jpg` | Metaphor: ReFantazio (Switch 2) | [Hobby Genki](https://hobby-genki.com/en/atlus/90748-nintendo-switch-2-metaphor-refantazio-famitsu-dx-pack-multi-language.html) |
| `hades-ii-switch2.jpg` | Hades II (Switch 2) | [8-Bits](https://8-bits.cl/products/hades-ii-nintendo-switch-2) |
| `crime-no-copan.jpg` | Crime no Copan — Victor Bonini | [Livraria Loyola](https://www.livrarialoyola.com.br/produto/crime-no-copan-448397) |

Novas capas devem ser adicionadas aqui e versionadas no Git. Não aponte a interface diretamente para CDNs externos: o fluxo de sincronização salva os arquivos no repositório.

## Diretriz permanente para capas de jogos

Todas as capas de jogos devem usar **arte de pôster / key art independente em formato vertical**, preferencialmente proporção 2:3 ou 3:4. Nunca usar embalagem de varejo, caixa, lombada, moldura da plataforma, banner de loja ou mockup do produto. Recortar somente a área artística quando necessário, preservando personagem e título. Guardar cada arte localmente neste repositório e registrar sua origem no manifesto. Esta regra vale para todos os jogos atuais e futuros.
