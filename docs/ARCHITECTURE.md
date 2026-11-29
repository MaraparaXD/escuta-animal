# Arquitetura

Decisões registradas em 26/10/2026. O repositório estava vazio.

```mermaid
flowchart TD
  Expo[Expo · Android / iOS / web] -->|consentimento + Bearer| API[FastAPI /api/v1]
  API --> DB[(PostgreSQL + pgvector)]
  API --> Store[MinIO · bucket privado de áudios]
  API --> Queue[Fila limitada · executor CPU]
  Queue --> FFmpeg[Decodificação e segmentação]
  FFmpeg --> YAMNet[YAMNet · eventos e embeddings]
  YAMNet --> Perch[Perch v1 · hipóteses de aves]
  YAMNet --> Vector[Busca de referências · cosseno]
  Vector --> DB
  Perch --> Decision[Abstenção / identificação parcial]
  Decision --> DB
  CLI[CLI de curadoria] --> Sources[Wikimedia / iNaturalist / XC / Freesound / GBIF]
  CLI --> DB
  CLI --> Store
```

## Organização

`apps/mobile`: React Native, Expo SDK 58, TypeScript, navegação nativa, expo-audio,
DocumentPicker e SecureStore. Interface adapta tema e largura; o navegador é uma
prévia, não uma validação das permissões nativas.

`backend/app`: configuração, banco, armazenamento, áudio, modelos, fontes, CLI,
avaliação e API. `backend/migrations`: Alembic com esquema explícito; extensão
vector e índice HNSW de dimensão 1024. `backend/tests`: testes isolados.

`infra/minio`: build da distribuição oficial, com referência de código AGPL.
`artifacts`: evidências pequenas de execução, sem áudios pessoais nem tokens.

## Estados e concorrência

Upload valida e normaliza antes de persistir. A identificação cria um job `queued`,
um executor de uma thread muda para `processing` e grava os estágios reais. O
resultado termina em `completed` ou `failed`. Há no máximo oito jobs pendentes;
fila cheia retorna 503. Repetir identificação da mesma gravação retorna o job existente.

Escolha deliberada do MVP: **uma instância, um processo Uvicorn, um executor**.
Não há Redis nem garantia de entrega distribuída. Reiniciar marca jobs interrompidos
como falhos. Antes de escalar horizontalmente, mover o executor para um worker
durável, com leases, cancelamento e recuperação. Bibliotecas de ML são carregadas
preguiçosamente; o primeiro job é mais lento e pode competir por CPU na inicialização.

## Persistência e busca

Sessão anônima com segredo aleatório de 256 bits, apenas hash SHA256 no banco.
Gravações e análises são filtradas pela sessão; IDs não autorizam acesso sozinhos.
Não há compartilhamento de dados entre sessões nem recuperação de sessão perdida.

Referências guardam fonte/ID, URLs, autor, licença, táxon GBIF, datas, formato,
duração, hash, revisão, versão e embedding. A taxonomia resolve sinônimos para o
identificador aceito; correspondências ambíguas são recusadas. Busca PostgreSQL
usa distância de cosseno em pgvector; a opção SQLite faz busca exaustiva para uma
base pequena. Semelhança não é probabilidade.

No Compose, áudio em `escuta-audio`, cópias dos modelos em `escuta-models`, relatórios
em `escuta-artifacts`; pesos locais no volume são o cache de inferência. Buckets
permanecem privados. Na alternativa sem Docker, os diretórios são locais.

## Escopo verificável

Reconhecimento amplo usa classes explícitas do YAMNet. Aves passam também pelo
Perch v1/8, que produz hipóteses taxonômicas. Nenhuma espécie possui validação
independente suficiente nesta entrega; o estado `probable` fica reservado. A
ausência de pesos retorna 503, nunca resultados de demonstração.

Deduplicação exata usa fonte/ID e hash do original. Duplicatas de transcodificação
ou segmentos quase iguais exigem revisão; fingerprints acústicos ainda não foram
implementados. Não há catálogo estático anunciando espécies como suportadas.
