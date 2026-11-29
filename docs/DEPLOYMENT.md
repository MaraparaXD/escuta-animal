# Execução, implantação e privacidade

## Desenvolvimento

Os comandos completos estão no README. A configuração sem Docker usa SQLite e
arquivos em `data/objects`; é uma alternativa de desenvolvimento. A configuração
Compose usa PostgreSQL/pgvector e S3 MinIO. Não há requisito de GPU.

As dependências Python estão em `uv.lock`; npm em `apps/mobile/package-lock.json`.
A imagem instala o lock com Python 3.11 e executa como usuário 10001. Modelos
são obtidos por comando explícito e verificados por SHA256. Não fazem parte do Git.

A primeira compilação requer espaço para TensorFlow, imagens e build Go do MinIO;
reserve vários GB. Para execução, comece com 2 CPUs e 4 GB de RAM disponíveis e
meça a carga real; isso é ponto de partida operacional, não benchmark garantido.
O primeiro carregamento pode levar dezenas de segundos. Não use `--workers 2`:
o executor desta versão foi desenhado para uma única instância.

O Compose monta `backend` como somente leitura para desenvolvimento. Para uma
imagem de produção independente do checkout, remova esse bind mount e reconstrua
a imagem com a versão revisada do código.

## MinIO

Em 26/10/2026, Docker Hub recusou o pull de `minio/minio` e Quay respondeu 401.
O projeto oficial [foi arquivado](https://github.com/minio/minio). Para manter a
stack solicitada sem depender de imagem de terceiro, `infra/minio/Dockerfile`
compila o tag oficial `RELEASE.2025-10-15T17-29-55Z` usando seu go.mod.

O código de MinIO é AGPLv3, separado da licença do cliente S3 e do aplicativo.
A imagem preserva o aviso e informa o código correspondente. Qualquer distribuição
deve cumprir as obrigações da versão e incluir fonte/build aplicáveis. A opção
é para desenvolvimento local; serviço S3 gerenciado ou uma alternativa mantida
deve ser avaliada antes de produção. Não alegamos manutenção futura do upstream.

## Volumes e armazenamento

`postgres-data`: metadados e índices; `minio-data`: objetos privados;
`model-data`: cache de inferência e artefatos locais. Não remova volumes para
atualizar containers. `docker compose stop` preserva os dados.

`escuta models-download` publica cópias de pesos/manifestos no bucket `escuta-models`
quando S3 está configurado. `escuta coverage` grava o relatório no bucket
`escuta-artifacts`. Os áudios ficam em `escuta-audio`. O cache local de modelos
pode ser reconstruído com os downloads versionados; não depende de download
automático durante uma identificação.

As senhas de exemplo destinam-se a desenvolvimento. Um operador deve definir
segredos próprios antes da publicação e manter `.env` fora do Git. A porta
PostgreSQL padrão no host é 5433, substituível por POSTGRES_PORT.

## Produção

Configure HTTPS em proxy reverso e `PRODUCTION=true`; informe ao Uvicorn somente
IPs de proxies confiáveis via `--forwarded-allow-ips`. Não confie em cabeçalhos
de origem enviados livremente. Execute healthcheck por HTTPS no proxy quando
a verificação HTTP local for rejeitada pelo modo produção. Restrinja CORS às
origens da interface. PostgreSQL e MinIO não devem ficar expostos publicamente.

Rate limit por IP é local ao processo; configure também limites no proxy. A
validação do corpo do app limita uploads em streaming. Para serviço público,
aplique quotas por usuário, limites de memória/CPU de containers, monitoramento,
timeouts e processamento em worker isolado. FFmpeg em subprocesso reduz o alcance
da entrada, mas não substitui isolamento de processo/host nem atualizações.

Execute `alembic -c backend/alembic.ini upgrade head` antes da API. O Compose já
executa esse passo. Backups precisam de criptografia e restauração testada; incluir
procedimento de exclusão nos backups, pois eles não são apagados pelo endpoint.
Não há integração de backup automática nesta entrega.

## Dados pessoais e LGPD

Gravação só começa por ação do usuário; o sistema operacional solicita microfone.
Não há coleta de localização. O aplicativo pede confirmação de envio para cada
arquivo e avisa que podem existir vozes. O botão não é uma definição jurídica
completa de base legal: o controlador precisa formalizar aviso, finalidade e
contato para os titulares antes do lançamento.

Áudio pessoal não entra no treinamento. Segredo de sessão no SecureStore nativo;
na web, sessionStorage. Banco guarda hash, sem token recuperável. Nenhum token
deve aparecer em logs. Perder a chave impede reabrir a sessão; retenção continua.

Excluir identificação remove arquivo e registro. Excluir sessão apaga os dados
pessoais e revoga o token. Durante processamento, exclusão recebe 409 para não
deixar um worker recriar dados removidos. A interface permite tentar após o fim.

Retenção configurável em dias: padrão sete, aplicada ao iniciar e a cada hora,
com tolerância de até uma hora enquanto o servidor roda. Jobs ativos são
preservados até terminar. Sem servidor em execução a purga não roda; use tarefa
externa com `escuta purge` se houver política estrita. Retenção de backups é uma
responsabilidade separada do operador.

## Publicar os aplicativos

O projeto exporta bundles Android/iOS, mas builds de distribuição exigem contas,
assinatura e configuração de EAS ou toolchains nativas. Defina a URL HTTPS da API
em `EXPO_PUBLIC_API_URL`, configure ícones finais, identificadores e políticas das
lojas. Um APK de teste assinado foi gerado e verificado conforme
[instruções Android](ANDROID_APK.md). Não foram produzidos IPA nem publicação em lojas.

## Dependências a acompanhar

O npm audit aponta avisos altos em node-forge e zod na cadeia Expo CLI, propagados
em cinco registros. `npm audit fix` sem breaking changes não resolveu. A atualização
sugerida para Expo 44 não é compatível com este SDK. Acompanhe correções oficiais
antes de usar assinatura/OTA em produção; os detalhes estão no relatório de entrega.
