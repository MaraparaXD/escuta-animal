# Fontes de dados, modelos e licenças

Pesquisa inicial em 26/10/2026; revisão das fontes brasileiras em 28/11/2026.
Números de classes dos modelos foram inspecionados nos
artefatos quando indicados. Não se inferiu quantidade de gravações a partir do
total de observações de uma plataforma. Campo não verificável fica declarado.

## Política executada

Ingestão automática admite apenas CC0 e CC BY com versão reconhecida, URL oficial
compatível e autoria presente. NC, ND, SA, direitos reservados, termos compostos ou
versões ambíguas são recusados. A revisão humana da associação som/táxon é
obrigatória. Uma gravação deve também respeitar os termos do serviço e os direitos
de terceiros. A permissão sobre um arquivo não equivale à permissão sobre uma API.

CC0/CC BY podem permitir cópias, armazenamento, transformação, redistribuição e
uso comercial sob as condições da licença escolhida. Mantemos fonte, autor,
licença, URL, hash e descrição da transformação. Não se presume autorização de
dados pessoais, vozes, locais sensíveis ou de toda uma base. A decisão de liberar
um corpus de treinamento requer revisão de cada item e das condições de aquisição.
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
[CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## Fontes de gravações e taxonomia

| Fonte | Cobertura e quantidade verificável | API, formato e autenticação | Limites, qualidade e decisão |
|---|---|---|---|
| [Xeno-canto](https://xeno-canto.org/explore/api) | Aves e outros grupos disponíveis no portal. Quantidade atual não verificada: página protegida bloqueou a consulta. | Conector v3 JSON configurável com chave de conta; arquivos no formato original. Não utiliza v2. | Licença por gravação, não presumida pela plataforma. Metadados incluem gravador, táxon e qualidade; a identificação exige revisão. Sem downloads executados; credenciais ausentes. Quota exata não verificada; uma página por comando, sem contornar 401/403/429. |
| [iNaturalist](https://api.inaturalist.org/v1/docs/) | Muitos grupos animais; total de sons não aferido. Observações não equivalem a sons. | `/v1/observations?sounds=true`, JSON; mídia externa. Leitura pública sem login; escrita/privados exigem autenticação. | Licenças de observação e som são independentes. Research grade ajuda, sem garantir a vocalização. Conector omite localização; códigos CC BY sem versão verificável falham fechados. A amostra consultada tinha todos os direitos reservados e foi rejeitada. [Práticas oficiais](https://www.inaturalist.org/pages/api+recommended+practices). |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) | Sons de vários grupos; quantidade útil não aferida. Uma referência brasileira CC0 verificada. | MediaWiki Action API, `imageinfo/extmetadata`, JSON; OGG/WAV/MP3 e outros. Leitura pública geralmente sem chave. | Cada item tem termos próprios. Autoria, licença e descrição são verificadas; uploader não garante taxonomia. Uma consulta de pesquisa funcionou; consultas posteriores receberam 403 e foram interrompidas. O seed usa metadados já revisados e hash. Sem SA no corpus inicial. |
| [Freesound](https://freesound.org/docs/api/overview.html) | Áudio geral e fauna; tags não estabelecem táxon. Total elegível não aferido. | API v2 JSON com token; download original exige OAuth2; previews disponíveis conforme API. | Licença do item não libera API comercial. [Termos](https://freesound.org/help/tos_api/) requerem negociação comercial; bloqueado por padrão até chave e permissão documentada. Quotas podem variar; respeitar 429. Sem ingestão executada. |
| [GBIF](https://techdocs.gbif.org/en/openapi/) | Taxonomia e ocorrências globais; não é um corpus sonoro. | REST JSON; species match e accepted key. Consulta taxonômica pública sem chave; downloads de ocorrências têm procedimento próprio. | Identificador aceito resolve sinônimos, rejeitando ambiguidade. Metadados de ocorrência e mídia têm licenças distintas; ocorrência não autoriza áudio vinculado. Rate limit dinâmico/429, sem taxa garantida. Usado efetivamente para `Turdus rufiventris`, GBIF 2490718. |

As contagens globais e quotas não verificadas não foram preenchidas por estimativa.
Os conectores não fazem scraping, não seguem paginação automaticamente e não
repetem requisições bloqueadas. O curador deve espaçar comandos e respeitar os
termos oficiais vigentes antes de ampliar a coleta.

## Modelos e ferramentas

| Projeto | Escopo, formatos e integração | Código / pesos, uso e decisão |
|---|---|---|
| [BirdNET Analyzer](https://github.com/BirdNET-Team/BirdNET-Analyzer) | Classificador de aves e ferramentas de processamento. A versão consultada anuncia 6.512 espécies. Execução local; distribuição de pesos varia por release. | README distingue código MIT de modelos CC BY-NC-SA 4.0. **Pesos excluídos do MVP comercial**. Acesso público não permite incorporá-los comercialmente sem licença adicional. Não importamos suas gravações nem pesos. |
| [Perch](https://github.com/google-research/perch) | O repositório de pesquisa alerta para partes desatualizadas e encaminha inferência para Hoplite. O v1/8 executado tem 10.932 rótulos de aves, entradas de 5 s/32 kHz, SavedModel. | Variante oficial [Kaggle](https://www.kaggle.com/models/google/bird-vocalization-classifier/tensorFlow2/bird-vocalization-classifier/8), Apache 2.0, adotada em CPU. O código de pesquisa não substitui a licença do artefato. Preservar avisos; licença de pesos não redistribui gravações de treinamento. |
| [Perch 2 e Perch-Hoplite](https://github.com/google-research/perch-hoplite) | Hoplite oferece busca e aprendizagem ativa, não é uma base de áudios. Perch 2 amplia grupos, com variante CPU. [Card oficial](https://www.kaggle.com/models/google/bird-vocalization-classifier) descreve logits não calibrados. | Código Hoplite e variantes oficiais indicadas Apache 2.0. Nesta entrega, usamos somente a taxonomia oficial fixada e o modelo v1/8; Perch 2 não foi integrado. Biblioteca completa não é dependência. Sem autenticação no acesso público testado; termos/quota do host devem ser respeitados. |
| [YAMNet](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet) | 521 eventos AudioSet; não são 521 espécies. Mono 16 kHz, embeddings 1024. [Tutorial oficial](https://www.tensorflow.org/hub/tutorials/yamnet). | [Pesos oficiais v1](https://www.kaggle.com/models/google/yamnet/tensorFlow2/yamnet/1) e código Apache 2.0. Integrado e executado em CPU. Download público funcionou sem chave; armazenamento e redistribuição do modelo devem preservar a licença. Dados AudioSet/YouTube têm direitos próprios e não foram baixados. |

## Outras soluções investigadas

[AVES](https://github.com/earthspecies/aves) é um encoder animal com transferência
para vários grupos; requer exame separado das variantes e pesos. Não foi aprovado
nem baixado neste MVP. [SurfPerch](https://www.kaggle.com/models/google/surfperch)
é candidato para ambientes subaquáticos. O [artigo Perch 2](https://arxiv.org/abs/2508.04665)
é uma rota de expansão multigrupo. Nenhuma dessas menções declara cobertura implementada.

## Referência efetivamente integrada

| Campo | Valor |
|---|---|
| Registro | Wikimedia 23284055 |
| Animal | Sabiá-laranjeira, *Turdus rufiventris* |
| Taxonomia aceita | [GBIF 2490718](https://www.gbif.org/species/2490718) |
| Autor | Icoeng |
| Fonte | [Turdus rufiventris brasilian.ogg](https://commons.wikimedia.org/wiki/File:Turdus_rufiventris_brasilian.ogg) |
| Licença | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Duração decodificada | 38,6859375 s |
| SHA256 original | `ade31a6e1c0d33d69bff73d6fea958302a03f487ffe9622cf439cb5ea8a09498` |
| Transformação | WAV PCM16, mono, 16 kHz e embedding YAMNet médio |
| Localidade pública no catálogo | Brasil; nenhuma coordenada precisa |

Manifesto revisado em `backend/app/data/curated.json`. Um único arquivo não é
conjunto de validação. Não foi usado para alegar acurácia ou confiança calibrada.

## Revisão brasileira de novembro de 2026

As fontes abaixo foram consultadas novamente antes de qualquer nova ingestão:

- A [FNJV/UNICAMP](https://www2.ib.unicamp.br/fnjv/) informa acesso público aos
  metadados e amostras, mas o pedido dos arquivos originais passa pela curadoria.
  A página de [solicitação de arquivos](https://www.ib.unicamp.br/museu_zoologia/solicitacao_arquivos__files_request)
  restringe uso comercial e não concede redistribuição automática. Nenhum áudio
  FNJV foi baixado ou incorporado.
- A [SAPOTECA/INPA](https://ppbio.inpa.gov.br/sapoteca/sobreasapoteca) descreve
  mais de 500 áudios e 30 vídeos de anuros amazônicos, com amostras no site e
  metadados de coleta. A página pede contato para informações sobre gravações;
  uma licença ampla para redistribuição ou treinamento não foi encontrada.
  Nenhum arquivo foi baixado.
- O [AnuraSet](https://soundclim.github.io/anuraweb/) publica 27 horas anotadas,
  42 espécies e 93 mil amostras pré-processadas em Mata Atlântica e Cerrado.
  A página do projeto é suficiente para avaliar relevância científica, mas a
  licença de redistribuição dos arquivos deve ser confirmada antes de ingestão.
  Sua cobertura não comprova Pará ou Amazônia.
- No [iNaturalist](https://help.inaturalist.org/en/support/solutions/articles/151000175695),
  a licença do som é separada da licença da observação; o padrão costuma ser
  CC BY-NC e também existem itens sem licença. Por isso, o conector continua
  recusando versões ambíguas e NC para este produto.
- O [GBIF Occurrence API](https://techdocs.gbif.org/en/openapi/v1/occurrence)
  é apropriado para ocorrência, taxonomia e `stateProvince`, mas a ocorrência
  não transfere automaticamente os direitos da mídia associada. Consultas de
  Pará devem ser usadas como evidência auxiliar, com fonte e identificador
  preservados, nunca como regra absoluta de exclusão sonora.

Até esta revisão, a contagem incorporada permanece: 1 espécie, 1 gravação,
0 espécies com ocorrência no Pará validada no catálogo e 0 espécies com
identificação independente validada. A próxima expansão deve obter autorização
por arquivo da FNJV/SAPOTECA ou usar itens com licença e termos claramente
compatíveis, além de registrar ocorrências GBIF/iNaturalist do Pará separadas da
fonte do áudio.

## Prioridades brasileiras

Prioridades do solicitante: araras, papagaios, tucanos, uirapurus, sabiás, corujas,
primatas/bugios, anfíbios amazônicos, grilos e cigarras. Somente o sabiá-laranjeira
tem referência inicial. Nenhum grupo amazônico foi declarado validado. A próxima
coleta deve verificar espécie aceita, identificação do gravador, independência
das gravações e direitos por arquivo; não assumir cobertura por notoriedade.
