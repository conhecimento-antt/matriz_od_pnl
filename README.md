# Dashboards OD 2035 — Pessoas e Cargas (Brasil)

Dois dashboards interativos, em arquivo HTML único e autocontido (sem backend), para explorar as matrizes de Origem-Destino (OD) do cenário referencial 2035 do planejamento nacional de transportes e logística do Brasil.

- **`dashboard_od_utp_2035.html`** — fluxo de **pessoas** entre Unidades Territoriais de Planejamento (UTP)
- **`dashboard_od_cargas_2035_v2.html`** — fluxo de **cargas** entre zonas de planejamento logístico

Cada painel traz: mapa interativo (Leaflet, tiles escuros), diagrama de Sankey por modal/categoria, ranking de conexões, busca por cidade (ignorando acentos/pontuação) e tooltips com breakdown quantitativo completo.

## Fontes de dados

### Matrizes OD

Os arquivos de origem (`od-pessoas-2035-referencial.zip` e `od-cargas-2035-referencial.zip`) foram fornecidos diretamente para este projeto e não foram baixados por mim de uma URL específica — portanto a proveniência abaixo é inferida a partir do conteúdo, nomenclatura e estrutura dos arquivos (dicionários de dados, colunas, cenário "referencial 2035"), não confirmada contra uma URL de download original. Se for publicar este projeto, recomendo confirmar e linkar a fonte exata que você utilizou.

Pelo conteúdo, os dados são consistentes com os estudos do **Plano Nacional de Logística (PNL) 2035**, produzido pela:

> **EPL — Empresa de Planejamento e Logística S.A.**
> Portal oficial: https://portal.epl.gov.br/plano-nacional-de-logistica-2035
> Versão final aprovada pelo Comitê Estratégico de Governança do Ministério da Infraestrutura em 15/10/2021.

Estrutura dos dados originais:

| Arquivo | Conteúdo | Granularidade | Linhas |
|---|---|---|---|
| `matriz_pessoas.csv` | Viagens/ano por modal (automóvel, ônibus, hidroviário, ferroviário, aéreo) | 1.531 UTPs (agrupam municípios) | 76.009 pares OD |
| `matriz_cargas.csv` | Toneladas/ano por categoria (CGC, CGNC, GL, GSA, GSM, OGSM) | 5.589 zonas (≈ nível de município, + 19 zonas internacionais) | 31.236.921 linhas (matriz densa 5.589×5.589); **2.571.162** com valor não-zero |
| `municipios.csv` / `utp.csv` / `zonas.csv` | Metadados territoriais (código IBGE, nome, agrupamento) | — | — |

**Categorias de carga** (nomenclatura confirmada na metodologia pública do PNL 2035):
CGC = Carga Geral Conteinerizável · CGNC = Carga Geral Não Conteinerizável · GL = Granel Líquido · GSA = Granel Sólido Agrícola · GSM = Granel Sólido Mineral · OGSM = Outros Granéis Sólidos Minerais.

### Coordenadas geográficas dos municípios

Latitude/longitude e UF de cada município (usadas para posicionar os pontos no mapa) vêm do pacote npm **[`municipios-brasil`](https://github.com/gusnips/municipios-brasil)** (autor: Gustavo Salomé, licença MIT), que por sua vez declara ter como base os dados do **IBGE**.

### Zonas internacionais (só no painel de cargas)

As 19 zonas internacionais da matriz de cargas (países vizinhos + continentes, sem código IBGE) foram posicionadas com coordenadas aproximadas de capital/centroide, definidas manualmente para este projeto — não fazem parte da fonte original de coordenadas.

### Mapa-base

Tiles escuros: **CARTO Dark Matter** (`basemaps.cartocdn.com`), dados cartográficos © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, © [CARTO](https://carto.com/attributions).

## Stack técnica

- **[D3.js](https://d3js.org/)** v7 — visualizações (mapa overlay, Sankey, escalas)
- **[D3-Sankey](https://github.com/d3/d3-sankey)** — layout do diagrama de Sankey
- **[Leaflet](https://leafletjs.com/)** — mapa base com zoom/pan
- Fontes: [Space Grotesk](https://fonts.google.com/specimen/Space+Grotesk), [Inter](https://fonts.google.com/specimen/Inter), [IBM Plex Mono](https://fonts.google.com/specimen/IBM+Plex+Mono) (Google Fonts)
- Todas as libs são carregadas via CDN (cdnjs/Google Fonts) — os dashboards precisam de conexão com a internet para os tiles e as fontes, mas os **dados da matriz OD estão 100% embutidos no HTML**, sem chamadas a servidor.

## Notas de arquitetura

### Painel de pessoas
Dados pré-agregados por UTP e embutidos como JSON no próprio HTML (~2 MB). Cálculo de ranking/conexões feito no navegador sobre a base completa (76 mil linhas).

### Painel de cargas (v2)
A base de cargas é ~34x maior (2,57 milhões de linhas não-zero). Para caber num arquivo único sem perder profundidade de dado:

1. A matriz completa é serializada como array compacto de inteiros (`valor × 10`, já que a precisão original é de uma casa decimal)
2. Comprimida com **gzip** (65,7 MB → 14,5 MB) e embutida como **base64** (~19,3 MB) no HTML
3. No navegador, é descomprimida de forma assíncrona via `DecompressionStream('gzip')` (API nativa, sem biblioteca externa), e os índices de busca são construídos em JavaScript
4. A interface aparece imediatamente (com um indicador de progresso), e fica totalmente interativa após a descompressão (tipicamente 1–4 segundos)

Isso elimina qualquer corte de "top-N pré-computado" — ranking, filtro por categoria e tooltips refletem a base completa em qualquer profundidade.

## Limitações conhecidas

- **Mapa e Sankey mostram sempre as maiores conexões** (top 15 no mapa, top 8 no Sankey), por clareza visual — não é limitação de dado, é recorte deliberado. O painel de **ranking em texto** pode ser expandido (15 → 50 → 150 → todas) e reflete a base completa.
- Zonas internacionais no painel de cargas são representadas por um único ponto (capital/centroide aproximado), o que é uma simplificação grosseira para regiões como "Ásia" ou "África" inteiras.
- Os valores são os do **cenário referencial 2035** dos respectivos planos (projeção, não dado observado).
- Pontos no mapa não escalam de tamanho com o zoom do Leaflet.

## Como usar

Sem instalação — basta abrir o arquivo `.html` diretamente no navegador (Chrome/Edge/Firefox/Safari recentes; a descompressão do painel de cargas depende de suporte a `DecompressionStream`, disponível nos navegadores modernos).

## Licença

Este repositório não define uma licença própria para os dados — os dados de origem (PNL/EPL) são informação pública governamental; consulte o [Portal EPL](https://portal.epl.gov.br/) para os termos de uso oficiais. O código dos dashboards pode ser reutilizado livremente; as bibliotecas de terceiros (D3, D3-Sankey, Leaflet, municipios-brasil) mantêm suas próprias licenças (todas permissivas: BSD/ISC/MIT).
