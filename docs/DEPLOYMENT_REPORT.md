# Relatório de execução — 29/11/2026

## GitHub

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
- A chave indicada pelo arquivo e as duas chaves pessoais alternativas foram
  recusadas pelo servidor (`Permission denied (publickey)`). Nenhum comando de
  inventário remoto chegou a executar.
- Sistema operacional, Docker, portas, proxy, certificados e serviços existentes
  permanecem não verificados. Nenhum serviço foi interrompido ou alterado.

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

1. Concluir `gh auth login` no dispositivo e executar `git push -u origin main`.
2. Corrigir a autorização SSH da VPS ou fornecer uma chave autorizada pelo
   provedor; não enviar senha ou chave privada pelo chat.
3. Inventariar a VPS, descobrir domínio/proxy/TLS e só então aplicar a stack
   isolada com backup e rollback documentados.
