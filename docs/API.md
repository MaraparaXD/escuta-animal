# API v1

OpenAPI em `/openapi.json`; interface em `/docs`. Corpo e erros em português.
Crie sessão anônima uma vez; guarde `token` com segurança e envie
`Authorization: Bearer TOKEN` para rotas pessoais. Não existe conta com senha.

| Método e caminho | Contrato |
|---|---|
| `GET /health` | Conexão DB, presença dos modelos, limites, retenção e total de espécies validadas. Presença não garante warm-up concluído. |
| `POST /api/v1/sessions` | Sem corpo; 201 com token e session_id. Token só aparece na criação. |
| `POST /api/v1/recordings` | Multipart `file` e `consent=true`; 201 com id, duração e data. Valida e normaliza antes de persistir. |
| `GET /api/v1/recordings/{id}/audio` | WAV privado da sessão. |
| `DELETE /api/v1/recordings/{id}` | 204; remove arquivo e identificação associada. 409 se processando. |
| `POST /api/v1/identifications` | JSON `{"recording_id":"UUID"}`; 202 com job. Idempotente por gravação. |
| `GET /api/v1/identifications/{id}` | Job da sessão, estágio real, erro ou resultado. |
| `GET /api/v1/identifications` | Lista privada ordenada, `limit` 1–100 e `offset`. |
| `DELETE /api/v1/identifications/{id}` | 204; exclui também gravação e arquivo. 409 se processando. |
| `DELETE /api/v1/session` | Exclui todos os dados pessoais e revoga token; 409 se houver análise em andamento. |
| `GET /api/v1/species` | Público; filtros `q`, `group`, `region`, `has_audio`, `limit`, `offset`. |
| `GET /api/v1/species/{id}` | Táxon, atribuições e referências. IDs como `gbif:2490718`. |
| `GET /api/v1/references/{id}/audio` | Referência autorizada em WAV. |
| `GET /api/v1/sources` | Fontes, requisitos e estado de integração. |

## Identificação

Estados do job: `queued`, `processing`, `completed`, `failed`. `stage` vem do
processamento. Cliente consulta a cada 2,5 s; após cinco minutos permite reconsulta
pelo histórico. Falha de transporte não cria resultado fictício.

Resultado contém `outcome`, `groups`, `segments`, `confidence`, `model`,
`species_model`, `model_license`, `processing_version`, `duration`,
`latency_seconds` e `notice`. Segmentos têm início/fim em segundos, eventos
YAMNet, hipóteses Perch e candidatos por referência. `raw_score`, `raw_logit` e
`similarity` são valores brutos com significados diferentes; nenhum é probabilidade.

`confidence=null` e `outcome=partial|unknown` na versão atual. O cliente tipa
`probable` para uma futura versão cientificamente validada; o servidor não o emite.

## Erros e privacidade

400 sem consentimento; 401 sessão ausente/inválida; 404 inexistente ou de outra
sessão; 409 exclusão durante execução; 413 tamanho; 422 conteúdo/duração/formato;
429 limite por IP com Retry-After; 503 modelo ausente ou fila cheia.

Limite inclui corpos multipart transmitidos sem Content-Length. Áudio pessoal não
é servido estaticamente. Rotas e banco não recebem coordenadas. Configuração
`PRODUCTION=true` exige HTTPS; configure proxy confiável conforme implantação.
