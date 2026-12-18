# ia-hybrid-scraper — exemplos de uso

Coleção de **inputs prontos** e **saídas reais de exemplo** para o Actor
[**Internet Archive Hybrid Scraper (Catalog + OCR + Wayback Diff)**](https://console.apify.com/actors/AcWl2dC5coYVBgpEX)
no Apify Console.

O Actor consulta o **Internet Archive** e o **Wayback Machine** em quatro modos,
sem navegador headless e sem proxy pago por padrão. Cada execução grava um item
por resultado no dataset do run.

- Actor no Apify Console: <https://console.apify.com/actors/AcWl2dC5coYVBgpEX>
- Este repositório contém **apenas documentação, inputs e amostras de saída** — o código-fonte não é publicado aqui.

## Modos

| `mode` | O que faz | Principais parâmetros |
| --- | --- | --- |
| `archive_search` | Busca itens no catálogo do Internet Archive (`advancedsearch.php`): identifier, título, criadores, ano, mediatype, descrição, links de detalhe/download. | `query` (sintaxe advancedsearch, ex.: `collection:prelinger AND mediatype:movies`), `maxItems`, `includeFiles`, `sort` |
| `archive_ocr_search` | Busca em texto completo/OCR dentro de livros e textos escaneados e retorna os trechos (snippets) onde a expressão aparece. | `query` (texto livre, ex.: `moon landing`), `maxItems` |
| `wayback_cdx` | Retorna linhas cruas do índice CDX do Wayback para uma URL: timestamp, URL original, status HTTP, mimetype, digest, tamanho e link de replay. | `url`, `maxItems`, `matchType` (`exact`/`prefix`/`host`/`domain`), `fromDate`, `toDate`, `collapse`, `statusFilter` |
| `wayback_diff_markdown` | Captura snapshots consecutivos de uma página no Wayback, converte cada um para Markdown e gera um **diff unificado por par de snapshots**. | `url`, `maxSnapshots` (2–10), `fromDate`, `toDate`, `statusFilter` |

Observações:

- `query` é obrigatório nos modos `archive_*` e ignorado nos modos `wayback_*`.
- `url` é obrigatório nos modos `wayback_*` e ignorado nos modos `archive_*`.
- `proxyConfiguration` é opcional e vem desativado por padrão (`{"useApifyProxy": false}`); nenhum proxy é necessário para o Internet Archive ou o Wayback Machine.

## Como rodar

### No Apify Console

1. Abra o Actor no Console: <https://console.apify.com/actors/AcWl2dC5coYVBgpEX>.
2. Clique em **Try for free** / **Start** para abrir o formulário de input.
3. Copie o conteúdo de um dos arquivos em [`inputs/`](inputs/) e cole no editor **JSON** do formulário.
4. Clique em **Start** e acompanhe os resultados na aba **Output** (dataset).

### Localmente com a CLI do Apify

```bash
apify pull sena.mp4/ia-hybrid-scraper   # ou clone o projeto privado autorizado
mkdir -p storage/key_value_stores/default
cp inputs/archive_search.json storage/key_value_stores/default/INPUT.json
apify run
```

Para trocar de modo, copie outro arquivo de `inputs/` sobre `INPUT.json` e rode `apify run` novamente.

## Arquivos de input

| Arquivo | Modo | Resumo |
| --- | --- | --- |
| `inputs/archive_search.json` | `archive_search` | Filmes da coleção Prelinger (`collection:prelinger AND mediatype:movies`), 10 itens. |
| `inputs/archive_ocr_search.json` | `archive_ocr_search` | Busca `moon landing` em OCR/texto completo, 10 itens. |
| `inputs/wayback_cdx.json` | `wayback_cdx` | Capturas de `https://example.com` agrupadas por dia (`collapse: "timestamp:8"`), 15 linhas. |
| `inputs/wayback_diff_markdown.json` | `wayback_diff_markdown` | Diff em Markdown entre até 3 snapshots de `https://example.com`. |

Todos os inputs usam apenas campos definidos no `input_schema.json` do Actor.

## Saídas de exemplo (`sample-outputs/`)

Cada arquivo contém uma lista JSON (dataset do Apify) com 1–2 itens **reais**,
extraídos de execuções reais do Actor contra o Internet Archive e o Wayback
Machine, formatados com `indent=2` e sem o campo de billing `charged`
(metadado de execução). Nenhum dado foi inventado ou editado.

| Arquivo | Itens | Conteúdo |
| --- | --- | --- |
| `sample-outputs/archive_search.sample.json` | 1 | Item de catálogo do acervo Prelinger: `identifier`, `title`, `creator`, `date`, `year`, `subject`, `mediatype`, `collection`, `language`, `description`, `size_bytes`, `is_lending_restricted`, `license_url`, `download_url`, `details_url`, `files`, `source`, `mode`. |
| `sample-outputs/archive_ocr_search.sample.json` | 1 | Hit de OCR para "moon landing": `identifier`, `page_num`, `filename` e a lista `snippets` com os trechos encontrados. |
| `sample-outputs/wayback_cdx.sample.json` | 2 | Duas linhas do índice CDX de `example.com`: `timestamp`, `url`, `mimetype`, `status_code`, `digest`, `length`, `wayback_url`, `mode`. |
| `sample-outputs/wayback_diff_markdown.sample.json` | 2 | Dois pares de snapshots consecutivos com `from_timestamp`, `to_timestamp`, URLs de replay antes/depois, `digest_before`/`digest_after`, `changed`, `lines_added`, `lines_removed`, `diff` unificado, `diff_truncated`, `markdown_chars_before`/`markdown_chars_after`. |

> Os dados são reais do Internet Archive/Wayback e foram capturados em execuções
> reais do Actor (não são fixtures sintéticas). Conteúdo de terceiros pode mudar
> ou ser removido na origem; para dados atuais, rode o Actor novamente.

## Casos de uso

- **IA / RAG / bases de conhecimento:** ingerir metadados de acervo público (textos, filmes, áudio) e trechos de OCR como fontes citáveis para pipelines de retrieval-augmented generation.
- **Busca em OCR de livros:** localizar passagens em milhões de páginas escaneadas sem baixar os arquivos completos, usando os `snippets` como candidatos antes do download.
- **MCP / agentes:** expor o Actor como tool via Apify MCP Server para que agentes busquem no catálogo, em OCR ou no Wayback sob demanda.
- **n8n / automações:** disparar o Actor por schedule ou webhook e consumir o dataset para enriquecer planilhas, CRM, Notion ou bases vetoriais.
- **Auditoria de mudanças de páginas:** monitorar páginas institucionais ou normativas e receber apenas o diff em Markdown entre snapshots, com contagem de linhas adicionadas/removidas.
- **Pipelines de enriquecimento:** combinar `archive_search` (catálogo) com `archive_ocr_search` (conteúdo) e `wayback_cdx`/`wayback_diff_markdown` (histórico) para dossiês e séries temporais de conteúdo público.

## Estrutura do repositório

```text
.
├── README.md
├── inputs/
│   ├── archive_search.json
│   ├── archive_ocr_search.json
│   ├── wayback_cdx.json
│   └── wayback_diff_markdown.json
└── sample-outputs/
    ├── archive_search.sample.json
    ├── archive_ocr_search.sample.json
    ├── wayback_cdx.sample.json
    └── wayback_diff_markdown.sample.json
```
