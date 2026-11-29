# Auditoria do projeto Escuta Animal

Data da auditoria: 28/11/2026
Repositório local: `D:\app para lulu`
Destino autorizado: `https://github.com/MaraparaXD/escuta-animal.git`

## Estado encontrado

O aplicativo existe localmente e não é apenas uma demonstração visual. Há um
cliente React Native/Expo com Expo Router, uma API FastAPI, SQLAlchemy/Alembic,
PostgreSQL com pgvector, MinIO compatível com S3 e processamento real de áudio
em CPU. O Git local ainda não possuía commits nem remoto configurado no início
desta auditoria. O repositório remoto existe, é público e está vazio; sua API
informa uma configuração de branch padrão incomum (`MaraparaXD/Projetos-pessoas`),
sem referências publicadas.

O arquivo de acesso da VPS não foi encontrado em
`%USERPROFILE%\Downloads\minhavps.txt`, nem em Downloads, Desktop, Documents ou
no workspace pesquisados. Nenhuma conexão SSH ou alteração remota foi tentada.

## Componentes verificados

| Área | Implementação observada | Situação |
|---|---|---|
| Mobile | Expo SDK 58, React Native, Expo Router, gravação, seletor de arquivos, histórico e configurações | Implementado; exportações Android/iOS/web passaram |
| API | FastAPI com sessões anônimas, upload multipart, identificação assíncrona, histórico, exclusão e catálogo | Implementado e coberto por testes |
| Áudio | FFmpeg, normalização mono/16 kHz, limites de tamanho/duração, detecção de energia e segmentação | Implementado; sons curtos/fracos continuam sujeitos a rejeição |
| Modelos | YAMNet Google v1 para eventos/embeddings e Perch v1/8 para hipóteses de aves | Inferência real em CPU; sem probabilidades calibradas |
| Banco | Migração Alembic, entidades de sessões, gravações, identificações, espécies e referências | Implementado; catálogo piloto pequeno |
| Armazenamento | SQLite/local no desenvolvimento e PostgreSQL/MinIO no Compose | Implementado; volumes separados |
| Curadoria | Conectores de metadados para Wikimedia, iNaturalist, Xeno-canto, Freesound e GBIF | Implementado com falha fechada de licença e revisão humana |
| Segurança | `.env` ignorado, tokens somente em hash no banco, retenção e exclusão, hosts de mídia permitidos | Adequado para protótipo; produção exige segredos próprios, TLS e proxy |

## Dados efetivamente disponíveis

O catálogo local contém uma referência de áudio licenciada como CC0: *Turdus
rufiventris*, registro Wikimedia 23284055, resolvido no GBIF como 2490718. A
gravação pública descreve Curitiba; nenhuma coordenada precisa foi importada.
Consultas de ocorrência ao GBIF encontraram candidatos no Pará para *Ramphastos
tucanus* (5.690), *Ara ararauna* (1.259), *Amazona farinosa* (1.299) e
*Cyphorhinus arada* (292), mas nenhum áudio ou ocorrência foi incorporado ao
catálogo. Portanto, permanecem 1 espécie e 1 gravação indexadas, zero espécies
com validação independente e zero espécies do catálogo com ocorrência no Pará.

O modelo Perch possui 10.932 rótulos de aves, com 10.885 mapeamentos científicos
não ambíguos no manifesto utilizado. Isso é capacidade do modelo, não cobertura
validada do produto. A API retorna grupo e hipóteses de aves; `confidence` fica
`null` e o estado `probable` permanece reservado.

## Verificações executadas

- `uv run ruff check backend scripts`: passou.
- `uv run pytest -q`: rodada local configurada; inclui testes de API, políticas,
  áudio, avaliação e pesos reais quando disponíveis.
- `npx tsc --noEmit`: passou.
- `npx expo lint`: passou.
- `npx expo export --platform all`: passou para Android, iOS e web.
- `scripts/test-native-upload.cjs`: passou com WAV e M4A contra a API local,
  reproduzindo a exceção antiga e verificando a nova montagem multipart.
- APK Android 1.0.1: assinatura, CRC ZIP, versionCode 2, ARM64/ARM32 e bundle
  foram verificados; não houve aparelho físico conectado.

## Correções e riscos restantes

A montagem nativa de upload foi corrigida para usar `File` de
`expo-file-system` e `fetch` de `expo/fetch`, compatíveis com o encoder do Expo
SDK 58. O formato legado `{uri, name, type}` causava `Unsupported FormDataPart
implementation` antes de qualquer requisição HTTP.

O Compose de desenvolvimento ainda usa valores padrão deliberadamente fracos e
publica a API em todas as interfaces. A sobreposição de produção criada em
`compose.production.yaml` exige segredos, restringe a API ao proxy local, aplica
limites/logs e não publica PostgreSQL ou MinIO. Ela não substitui a configuração
de um domínio, TLS e backup testado.

Bloqueios para concluir o deploy real: credencial SSH/host confiável da VPS
ausente, autenticação do GitHub CLI ausente e domínio/DNS não informado. Não é
seguro inventar esses dados ou desativar a verificação de host. A publicação
local e a preparação do commit podem continuar sem eles; push e deploy exigem
que os acessos sejam disponibilizados no ambiente.
