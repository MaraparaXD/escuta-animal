# Roadmap e critérios de saída

## Implementado

- Monorepo, locks, Expo/TypeScript, FastAPI, SQLAlchemy e migração Alembic.
- PostgreSQL, pgvector/HNSW, armazenamento local e MinIO compilado de fonte oficial.
- Upload, conversão FFmpeg, limites, detector energético e segmentos.
- YAMNet real, embeddings reais e Perch v1/8 em CPU para hipóteses de aves.
- Abstenção, identificação parcial e ausência explícita de confiança calibrada.
- Uma referência CC0 brasileira, táxon GBIF e metadados/atribuições completos.
- Conectores independentes, política de licença, revisão e CLI limitada.
- Aplicativo com gravação, arquivo, consentimento, processamento, resultados,
  reprodução, histórico, exclusão, catálogo, filtros e configurações.
- Sessões anônimas privadas, retenção, limites de corpo/fila/requisições e HTTPS configurável.
- Testes, avaliação com isolamento de origens, CI e documentação de execução.

## Prioridade 1: validar em aparelhos

Instalar em Android e iPhone; verificar permissão negada, interrupção por ligação,
microfone físico, medição, cancelamento, limpeza de cache, duração máxima e upload
em rede móvel. Testar tema escuro, fontes ampliadas, VoiceOver/TalkBack e gestos
nativos. Exportação de bundle e prévia web não cumprem esse critério.

## Prioridade 2: evidência biológica independente

Curar múltiplas gravações CC0/CC BY de várias origens para cada espécie prioritária.
Brasil e Amazônia primeiro, com revisão de especialistas e taxa de identificação
por grupo. Separar gravação/gravador/localidade entre splits. Verificar também
amostras não animais e espécies fora do catálogo.

Calibrar pontuações em conjunto reservado; publicar precision/recall/F1, top-k,
confusão, ECE/Brier, rejeição e efeitos de ruído, sobreposição e trechos curtos.
Somente então liberar `probable`, confiança e a flag `validated` do catálogo.

## Prioridade 3: ampliar especialistas e fontes

Avaliar Perch 2 CPU e especialistas para anuros, insetos, primatas e cetáceos.
Resolver credenciais oficiais de Xeno-canto e, se desejado, contrato Freesound.
Respeitar o bloqueio Wikimedia; corrigir acesso com o operador da plataforma,
sem rotação de identidade ou evasão. Licença CC BY sem versão exige verificação.

Adicionar fingerprints para transcodificações, revisão de duplicatas acústicas,
metadados de habitat/distribuição com fontes autorizadas e imagens licenciadas.
O catálogo atual não inventa textos para preencher esses campos.

## Prioridade 4: operar publicamente

Worker durável separado da API, limites por conta, cancelamento, observabilidade,
autenticação opcional recuperável, armazenamento gerenciado, backups/exclusão,
gestão de consentimento e textos legais próprios do controlador. Dimensionar e
testar carga antes de permitir múltiplas instâncias.
