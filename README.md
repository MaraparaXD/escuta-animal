# Escuta

Aplicativo React Native/Expo em português para gravar ou enviar sons da natureza,
com API FastAPI e **inferência real em CPU**. Inclui YAMNet, Perch, histórico privado,
catálogo, ingestão rastreável e infraestrutura PostgreSQL/pgvector + MinIO.

**Estado científico:** identifica grupos e apresenta hipóteses de aves. Não confirma
espécies nem exibe probabilidades sem validação independente. Uma referência CC0 de
*Turdus rufiventris* foi importada. Isso não demonstra cobertura global.

## Iniciar no Windows sem Docker

Pré-requisitos: Node.js 24, npm e [uv](https://docs.astral.sh/uv/getting-started/installation/).
O uv instala Python 3.11; o FFmpeg necessário vem com imageio-ffmpeg.
Na raiz do projeto, PowerShell:

```powershell
Copy-Item .env.example .env
uv sync --python 3.11
uv run escuta init-db
uv run escuta models-download
uv run escuta bootstrap-demo
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

O primeiro download inclui aproximadamente 103 MB de modelos comprimidos e a
taxonomia do Hoplite. TensorFlow e dependências ocupam mais espaço. Não há chave
necessária para os artefatos públicos testados. Se o provedor exigir autenticação
no futuro, obtenha acesso oficial; não contorne bloqueios.

API: <http://localhost:8000/docs>. Estado: <http://localhost:8000/health>.
SQLite e arquivos locais servem ao desenvolvimento sem serviços externos.

Em outro terminal:

```powershell
Set-Location apps/mobile
Copy-Item .env.example .env
npm ci
npx expo start
```

Leia o QR code com Expo Go compatível com SDK 58 ou use um development build.
Android e iPhone devem estar na mesma rede do computador. Em **Configurações**,
salve `http://IP-DO-COMPUTADOR:8000` (consulte `ipconfig`). `localhost` no celular
aponta para o próprio celular. Libere a porta 8000 somente na rede privada quando
o Windows solicitar. Para prévia no navegador: `npm run web`.

O microfone funciona em aparelho ou em contexto seguro do navegador (HTTPS ou
localhost). A análise exige conexão; não existe identificação offline neste MVP.

## Iniciar com PostgreSQL, pgvector e MinIO

Docker Desktop deve estar em execução, com containers Linux. Não execute a API
local na porta 8000 ao mesmo tempo.

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose exec api escuta models-download
docker compose exec api escuta bootstrap-demo
docker compose exec api escuta coverage
docker compose ps
```

A compilação inicial pode demorar vários minutos. O MinIO é compilado de uma
versão fixada do código oficial porque os registros de imagens upstream estavam
indisponíveis na verificação. Consulte [implantação](docs/DEPLOYMENT.md).

API em `:8000`; PostgreSQL em `127.0.0.1:5433`; MinIO em `127.0.0.1:9000` e console
em `:9001`. A porta 5433 evita conflito com instalações existentes. As credenciais
de desenvolvimento estão em `.env.example`; substitua-as antes de publicar.
Migrações e criação de buckets privados acontecem na inicialização da API.

O aplicativo é iniciado pelo terminal Expo descrito acima em ambas as opções.
`docker compose stop` interrompe os serviços sem remover os volumes.

## Verificar

```powershell
uv run ruff check backend scripts
uv run pytest -q
uv run escuta coverage
uv run python scripts/smoke_api.py
Set-Location apps/mobile
npx tsc --noEmit
npx expo lint
npx expo install --check
npx expo export --platform all
```

Os testes não alteram os dados de desenvolvimento. Os dois testes de pesos reais
pulam se os modelos não foram baixados. `smoke_api.py` exige API rodando e usa
ruído sintetizado como controle desconhecido; `--audio caminho.wav` testa áudio
real. O script remove sua sessão e os áudios pessoais ao concluir.

24 testes passaram na implementação inicial, incluindo inferência YAMNet/Perch
em CPU. As exportações JavaScript para Android, iOS e web passaram. Não são
binários de loja nem prova de gravação em aparelho. Os fluxos de arquivo,
consentimento, resultado, histórico e exclusão foram exercitados em navegador.

## Curadoria e avaliação

Consulte a [auditoria do projeto](docs/PROJECT_AUDIT.md) e a avaliação específica
das [bases brasileiras e do Pará](docs/BRAZIL_AUDIO_DATASETS.md) antes de ampliar
o catálogo. Ocorrência geográfica serve como evidência auxiliar; não autoriza
áudio nem confirma uma identificação.

```powershell
uv run escuta query wikimedia "Turdus rufiventris" --limit 5 --output data/candidates.json
# Revise manualmente táxon, autor, licença e termos; remova itens não aprovados.
uv run escuta import-file data/candidates.json --reviewed
uv run escuta download ID-DA-REFERENCIA
uv run escuta validate caminho.wav
uv run escuta index ID-DA-REFERENCIA
uv run escuta coverage
uv run escuta evaluate data/validation/manifest.json
uv run escuta purge
```

O conector Wikimedia recebeu HTTP 403 em consultas posteriores à pesquisa;
interrompa a consulta e respeite o bloqueio. A referência inicial usa um manifesto
curado com fonte e hash previamente verificados. Xeno-canto requer chave v3;
Freesound requer chave e autorização comercial documentada. Nenhum download em
massa é executado. Não importe gravações pessoais pelo fluxo de referências.

## Documentação

- [Arquitetura e decisões](docs/ARCHITECTURE.md)
- [Fontes e licenças](docs/DATA_SOURCES_AND_LICENSES.md)
- [Pipeline de ML](docs/ML_PIPELINE.md)
- [Avaliação e cobertura real](docs/MODEL_EVALUATION.md)
- [Contratos da API](docs/API.md)
- [Implantação e privacidade](docs/DEPLOYMENT.md)
- [Pendências e próximos passos](docs/ROADMAP.md)
- [Relatório da entrega](docs/IMPLEMENTATION_REPORT.md)

Código inicial sem licença de distribuição definida pelo proprietário. Licenças
de modelos, gravações, fontes e infraestrutura são independentes; consulte
[avisos de terceiros](docs/THIRD_PARTY_NOTICES.md).

## APK Android

Instruções de instalação, conexão ao servidor e reprodução da compilação local:
[APK Android de teste](docs/ANDROID_APK.md). O APK inclui o aplicativo; a inferência
continua no servidor. A chave de teste permanece fora do Git em `data/android-signing`.
