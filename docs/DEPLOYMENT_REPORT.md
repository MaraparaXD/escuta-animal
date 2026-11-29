# Relatório de execução — 29/11/2026

## GitHub

> Atualização: o push foi concluído posteriormente na branch `main`; o inventário
> abaixo registra o estado inicial e é superseded pela seção de atualização ao fim.

- Destino autorizado: `https://github.com/MaraparaXD/escuta-animal.git`.
- Branch local preparada: `main`.
- Commits locais:
  - `2040a7c` — `feat: publish initial escuta animal application`
  - `81e4b03` — `docs: record audit and production deployment guardrails`
  - `416351b` — `feat: document brazilian audio and para pilot`
- O remoto está configurado corretamente e a API pública confirmou o repositório
  vazio. O push não foi executado porque o GitHub CLI não está autenticado. Não
  houve tentativa de `--force`.

## VPS

- Host identificado no arquivo local de acesso: `162.35.53.176`.
- Usuário SSH: o valor foi lido do arquivo e não é repetido aqui.
- Host key já estava presente em `~/.ssh/known_hosts` e a verificação estrita foi
  mantida.
- A conexão foi estabelecida com a chave indicada no arquivo, usando sua
  passphrase somente no terminal e mantendo `StrictHostKeyChecking=yes`.
- Sistema: Ubuntu 26.04.1 LTS, kernel Linux 7.0.0-44-generic, 1 vCPU, 3,3 GiB
  de RAM, 1 GiB de swap e 77 GiB de disco (70 GiB livres no inventário).
- Docker, Docker Compose, PostgreSQL, Redis, Node.js e uv não estão instalados.
- Nginx 1.28.3 está ativo; portas públicas 80/443/22. Fail2ban, unattended
  upgrades, cron e rsyslog também estão ativos.
- O único site identificado é `tiago.lat`/`www.tiago.lat`, servido de
  `/var/www/portfolio` com certificado Let's Encrypt e Cloudflare na frente.
  Não existe registro DNS `api.tiago.lat` na consulta realizada.
- Nenhum comando de instalação, alteração de Nginx, migração ou restart foi
  executado. O portfólio e os serviços existentes permanecem intactos.

## Preparação de produção

`compose.production.yaml` exige PostgreSQL, S3, CORS e segredos explícitos,
remove a exposição pública de PostgreSQL/MinIO, vincula a API a localhost,
adiciona limites de CPU/memória e rotação de logs. A validação de configuração
com valores temporários passou. O proxy TLS e o domínio não foram inventados;
precisam ser descobertos na VPS ou fornecidos pelo operador.

## Dados e inteligência artificial

- Catálogo local: 1 espécie, 1 gravação CC0 indexada.
- Espécies com identificação independente validada: 0.
- Áudios integrados de FNJV, SAPOTECA, AnuraSet, Xeno-canto, iNaturalist ou
  WikiAves: 0; as restrições estão em `docs/BRAZIL_AUDIO_DATASETS.md`.
- GBIF foi consultado como evidência de ocorrência no Pará para quatro espécies
  amazônicas, sem importar automaticamente áudio ou declarar aprendizado.
- Modelos executados: YAMNet Google v1 e Perch v1/8, CPU. O produto retorna
  grupos e hipóteses de aves; probabilidades calibradas continuam indisponíveis.

## Validação

- 24 testes Python: aprovados.
- Ruff: aprovado.
- TypeScript e ESLint Expo: aprovados.
- Exportações Expo Android, iOS e web: aprovadas.
- Regressão multipart real do módulo de API com WAV/M4A e backend local:
  aprovada; a exceção antiga foi reproduzida e a correção passou.
- APK 1.0.1: assinatura, CRC, bundle, versionCode 2 e ABIs ARM32/ARM64
  verificados. Não houve aparelho Android físico conectado.

## Próximos desbloqueios

1. Escolher um subdomínio ou uma rota do domínio existente e criar o DNS no
   Cloudflare; `api.tiago.lat` ainda não existe.
2. Instalar Docker de forma explícita, após confirmar espaço e janela de
   manutenção, ou escolher uma implantação nativa equivalente para a VPS de 1
   vCPU.
3. Fazer backup do Nginx e do portfólio, criar `/opt/escuta-animal`, configurar
   segredos fora do Git, executar migrações e validar health/upload/inferência.
4. Manter procedimento de rollback para remover somente a configuração do
   Escuta e restaurar o arquivo do Nginx.
## Atualização — prévia pública concluída

As etapas abaixo foram executadas após o inventário inicial (sem alterar o
portfólio existente):

- O repositório foi publicado em `https://github.com/MaraparaXD/escuta-animal.git`
  na branch `main`; os commits posteriores incluem `8638d12` e `74c0b9d`.
- O projeto foi clonado em `/home/tiago/escuta-animal`; dependências Python e os
  modelos YAMNet/Perch foram instalados com uv.
- A API de prévia está disponível em `https://tiago.lat/escuta-api`, atrás do Nginx
  existente e TLS/Cloudflare. O serviço `escuta-animal.service` é reiniciável no
  gerenciador de usuário da VPS.
- `GET /escuta-api/health` respondeu 200 com `model_ready=true`. O smoke test
  externo (`scripts/smoke_api.py`) concluiu o fluxo completo com WAV sintético:
  estado `completed`, resultado `unknown`, latência final de aproximadamente 6,4 s.
- A configuração deliberadamente usa SQLite/arquivos locais e `PRODUCTION=false`
  para teste rápido; não deve ser tratada como produção definitiva. O bootstrap de
  referências foi limitado por HTTP 429 da Wikimedia.
- O APK 1.0.2 foi compilado apontando para a rota HTTPS pública. Assinatura APK v2,
  CRC, bundle, versionCode 3 e ABIs ARM32/ARM64 foram verificados; não houve teste
  em aparelho físico.

Rollback da prévia: parar `systemctl --user stop escuta-animal.service`, remover o
snippet `/etc/nginx/snippets/escuta-api.conf`, restaurar
`/home/tiago/tiago.lat.before-escuta` no site Nginx, testar e recarregar o Nginx,
e então remover `/home/tiago/escuta-animal` se necessário.
