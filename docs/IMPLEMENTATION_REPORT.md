# Relatório de implementação — 26/10/2026

## Entrega executável

Foi criado o Escuta, monorepo com aplicativo Expo SDK 58/TypeScript/Expo Router,
API FastAPI/Pydantic/SQLAlchemy, migração Alembic, PostgreSQL/pgvector, armazenamento
S3 MinIO, configuração local alternativa e CI. Os comandos estão no README.

O aplicativo implementa solicitação de microfone, gravação com duração/nível,
parada/cancelamento, seleção de arquivo, reprodução prévia, consentimento por
envio, resultado por trecho, histórico, exclusão, catálogo, filtros e configurações.
Tema acompanha o sistema; navegação usa pilha e abas do Expo Router.

A API normaliza arquivos com FFmpeg, limita tamanho/duração/recursos, processa jobs
com estados reais e guarda histórico por sessão anônima. Implementa exclusão de
registro e arquivo, retenção periódica, rate limit e proteção de áudios privados.

## Modelos e fontes

YAMNet Google v1: eventos gerais e embeddings de 1024 dimensões; Perch v1/8:
hipóteses de aves. Ambos são modelos reais, executados em CPU, sob Apache 2.0.
Hashes e fontes estão em `backend/app/ml.py` e nos manifestos baixados.

Referência integrada: *Turdus rufiventris*, sabiá-laranjeira, gravação de Icoeng
no Wikimedia Commons sob CC0. Taxonomia aceita GBIF 2490718. Um arquivo de
38,6859375 s foi validado, normalizado, indexado e persistido com atribuições.

Conectores implementados: Wikimedia, iNaturalist, Xeno-canto e Freesound; GBIF
para taxonomia. Os dois últimos fluxos de áudio dependem de chave/permissão.
Uma gravação consultada no iNaturalist tinha direitos reservados e foi recusada.
Consultas Wikimedia posteriores receberam 403, respeitado pelo fluxo. O seed
reproduzível usa uma revisão anterior bem-sucedida, licença pública e hash fixo.

## Verificações

| Verificação | Evidência |
|---|---|
| Testes Python | 24 passaram, incluindo 2 testes de pesos reais; XML em artifacts/tests.xml |
| Exclusão com integridade referencial | Testada com chaves estrangeiras ativas no SQLite; fluxo HTTP PostgreSQL também passou após correção da ordem de flush |
| Lint Python | Ruff passou |
| Mobile | TypeScript, Expo lint e compatibilidade de dependências verificados |
| Bundles e APK | Exportação Android, iOS e web executada; APK Android 1.0.0 de teste posteriormente gerado e assinado, sem publicação em loja |
| Navegador | Arquivo, consentimento, processamento real, resultado, histórico, exclusão e catálogo exercitados com Playwright |
| Infraestrutura | PostgreSQL 16, pgvector 0.8.7, índice HNSW e leitura de objeto S3 verificados; artifacts/postgres-s3.json |
| Docker | API, PostgreSQL e MinIO iniciados; inferência HTTP real com referência e controle desconhecido |
| Referência real | Oito segmentos com Aves e Turdus rufiventris como hipótese principal; artifacts/reference-smoke.json |

Latência observada no fluxo local aquecido: aproximadamente 2,4 s para 38,7 s de
áudio. Na primeira execução do container, sob carga de compilação, 31,4 s; controle
de ruído aquecido: aproximadamente 0,13 s. São medições da implementação, sem
generalização de custo ou garantia de capacidade.

O MinIO foi compilado do tag oficial fixado porque as imagens upstream testadas
não puderam ser obtidas. Os buckets privados separam áudio, modelos e relatórios.
Uma porta PostgreSQL existente foi preservada; este projeto usa 5433 no host.

## Cobertura e limites

Há **uma espécie com referência curada e zero espécies com validação independente**.
O Perch tem 10.932 rótulos, dos quais 10.885 receberam nomes científicos não
ambíguos no mapeamento usado; isso não é cobertura comprovada do produto.

O sistema entrega identificação parcial de grupos e hipóteses de aves. `probable`
está reservado e `confidence` permanece null. Semelhança vetorial e logits não são
apresentados como probabilidade. Não existe confirmação inventada de espécie.

Não foram testados microfones físicos Android/iPhone, VoiceOver/TalkBack nem
interrupções nativas. A implementação de gravação está presente, mas a aceitação
em aparelho segue pendente. Também faltam validação independente multigrupo,
calibração, especialistas amazônicos, separação de fontes, deduplicação acústica,
worker durável e preparação jurídica/operacional para publicação.

A auditoria npm encontrou cinco registros de severidade alta propagados por
`node-forge` e `zod` na cadeia Expo CLI. O ajuste sem breaking changes foi tentado;
não resolveu. Não foi aplicado downgrade incompatível de Expo sugerido pelo
auditor. Revisar os avisos GHSA-86w9-cpqp-85rv e GHSA-mrhx-c7xc-m3w5 com o
upstream antes de disponibilizar a cadeia de assinatura/atualização publicamente.

## Próximas prioridades

Validar captura em aparelhos; reunir gravações autorizadas e independentes para
espécies brasileiras; publicar métricas e calibrar; ampliar especialistas; separar
worker e endurecer implantação. O roadmap detalha os critérios de saída.
