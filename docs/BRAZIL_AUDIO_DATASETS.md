# Bases brasileiras de áudio e evidência geográfica

Revisão executada em 29/11/2026. Este documento separa metadados de ocorrência,
áudio acessível e direitos de redistribuição. Uma ocorrência no Pará não concede
por si só direitos sobre uma gravação.

## Fontes avaliadas

| Fonte | O que foi confirmado | Decisão para o Escuta |
|---|---|---|
| [Xeno-canto](https://xeno-canto.org/) | Portal de gravações com licença por item e API v3 que exige chave | Conector preparado; sem chave e sem download nesta execução |
| [iNaturalist](https://www.inaturalist.org/api) | API de observações com sons; licença do som é separada da observação e pode ser CC BY-NC ou sem licença | Consulta de metadados permitida; ingestão somente com licença compatível verificada por item |
| [FNJV/UNICAMP](https://www2.ib.unicamp.br/fnjv/) | Acervo brasileiro grande; metadados e amostras públicas, arquivos originais mediante solicitação à curadoria | Não baixar nem redistribuir sem autorização específica; nenhuma mídia integrada |
| [SAPOTECA/INPA](https://ppbio.inpa.gov.br/sapoteca/sobreasapoteca) | Mais de 500 áudios e 30 vídeos de anuros amazônicos, com amostras no site | Relevante para Amazônia, mas licença geral de redistribuição não confirmada; nenhum arquivo integrado |
| [AnuraSet](https://soundclim.github.io/anuraweb/) | 27 horas anotadas, 42 espécies e 93 mil amostras em Mata Atlântica/Cerrado | Dataset científico para avaliação; licença de redistribuição deve ser confirmada antes de uso em produto |
| [GBIF](https://techdocs.gbif.org/en/openapi/v1/occurrence) | API de taxonomia e ocorrências, incluindo `stateProvince`; não é uma base de áudio | Usado como evidência auxiliar de presença e resolução taxonômica |
| [WikiAves](https://www.wikiaves.com.br/) | Site brasileiro de observação e mídia com direitos por item | Nenhum scraping ou download executado; solicitar autorização quando necessário |

## Piloto geográfico do Pará

Foi feita uma consulta de leitura ao GBIF Occurrence API com `country=BR`,
`stateProvince=Pará` e espécie exata. Os números abaixo são contagens de
ocorrências retornadas pelo GBIF no momento da consulta, não quantidade de áudios
nem validação do classificador:

| Táxon consultado | Ocorrências GBIF no Pará | Áudio incorporado |
|---|---:|---:|
| *Turdus rufiventris* | 0 | 0 |
| *Ramphastos tucanus* | 5.690 | 0 |
| *Ara ararauna* | 1.259 | 0 |
| *Amazona farinosa* | 1.299 | 0 |
| *Cyphorhinus arada* | 292 | 0 |

As contagens orientam a curadoria de espécies amazônicas, mas não substituem a
revisão de taxonomia, localidade, incerteza espacial e direitos da mídia. O
catálogo do aplicativo continua com uma única gravação CC0 de *Turdus
rufiventris*, registrada em Curitiba, sem evidência de ocorrência no Pará. Não
foi feita associação automática de nenhuma espécie ao estado.

## Política de ingestão

1. Resolver o nome no GBIF e guardar a chave aceita.
2. Consultar ocorrências do Pará em uma página limitada, com URL, data e filtros
   registrados; não usar geografia para descartar uma hipótese sonora inesperada.
3. Obter metadados do áudio na fonte original, conferindo autor, licença, termos
   de API e autorização de redistribuição.
4. Exigir revisão humana da associação entre áudio e táxon.
5. Baixar somente itens aprovados, validar integridade, deduplicar por SHA-256 e
   registrar a transformação para WAV/PCM16/16 kHz.
6. Manter conjuntos de referência, calibração e teste separados por gravação de
   origem, localidade e gravador sempre que possível.

O código atual aplica a política de licença em `backend/app/sources.py` e recusa
CC BY-NC, CC BY-SA, CC BY-ND, direitos reservados e versões ambíguas. A ingestão
de FNJV, SAPOTECA e AnuraSet fica pendente de autorização/licença documentada.
