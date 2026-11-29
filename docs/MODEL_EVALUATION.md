# Avaliação e cobertura

## Evidências executadas

YAMNet v1 e Perch v1/8 foram executados em CPU com pesos oficiais. Uma gravação
CC0 de sabiá-laranjeira (38,6859375 s) produziu oito segmentos, grupo Aves e
*Turdus rufiventris* como primeira hipótese nos oito segmentos. O relatório está
em `artifacts/reference-smoke.json`. Sem referência na comparação nessa execução,
a hipótese veio do classificador Perch, não do catálogo.

Isso é **smoke test de integração**, sem amostra independente suficiente para
estimar acurácia. A gravação pode ter aparecido no pré-treinamento público do
modelo. Ela também integra nosso catálogo e não pode entrar como teste
independente de recuperação. Não há garantia de generalização.

O fluxo HTTP de arquivo/histórico/exclusão foi executado. Depois de aquecer os
modelos, o pipeline levou cerca de 2,4 s para esse áudio na máquina de trabalho.
Carregamento, compilação XLA e contenção de CPU podem tornar a primeira execução
substancialmente mais lenta. Não é benchmark de servidor dimensionado.

24 testes automatizados passaram na primeira rodada completa; dois executam
pesos reais. Ruído gaussiano foi rejeitado pelo pipeline. Silêncio não executa
rede neural. Testes adicionais de licença, limites, sessão, exclusão e vazamento
protegem comportamento, não medem cobertura biológica.

## Cobertura publicada

| Dimensão | Estado |
|---|---|
| Eventos gerais YAMNet | 521 saídas do modelo; subconjunto explícito roteia animais |
| Rótulos Perch v1/8 | 10.932 rótulos de aves; 10.885 nomes científicos mapeados |
| Espécies com referência própria | 1: *Turdus rufiventris* |
| Espécies com identificação validada independentemente | **0** |
| Evidência brasileira inicial | 1 gravação de sabiá-laranjeira sob CC0 |
| Evidência amazônica validada | Nenhuma |
| Cobertura mundial comprovada | Não estabelecida |
| Probabilidades calibradas | Indisponíveis; campo null |

Anfíbios, insetos, mamíferos terrestres e marinhos têm eventos no backbone, mas
faltam conjuntos locais de avaliação. Répteis não têm especialista. Não são
anunciados como categorias com acurácia comprovada.

## Protocolo reproduzível

`escuta evaluate manifesto.json --output artifacts/evaluation.json` realiza
inferência nos itens `test` e produz precision/recall/F1 binários por grupo,
matrizes de confusão, top-1/top-3 das hipóteses de espécies, rejeição de controles
desconhecidos e latência p50/p95. Valores sem observações elegíveis ficam null.

Formato de cada item do manifesto:

```json
{
  "audio_path": "relative/audio.wav",
  "origin_group": "source:original-recording-id",
  "split": "test",
  "expected_groups": ["Aves"],
  "expected_species": "Turdus rufiventris",
  "condition": "clean"
}
```

O arquivo contém uma lista. `split` admite reference/train/calibration/test.
Mesmo `origin_group` ou mesmo hash em splits diferentes causa erro. Todos os
segmentos e versões com ruído de uma gravação original compartilham origin_group.
Metadados não substituem inspeção humana da verdade de referência.

Inclua condições `clean`, `noise`, `multiple_animals`, `short` e `unknown` com
várias origens, locais, aparelhos e gravadores. Áudios multigrupo usam
`expected_groups` com várias classes. Não há isolamento automático de fontes.

## Antes de liberar confirmação de espécie

Obter corpus autorizado com origens independentes; definir e congelar splits por
gravador/localidade quando possível; verificar sobreposição com pré-treinamento;
treinar classificador leve sobre embeddings quando útil; ajustar limiares apenas
no split calibration; medir desempenho por espécie e grupo no test congelado.

A calibração numérica, ECE/Brier/reliability diagram e validação de rejeição de
espécies inéditas permanecem pendentes. O avaliador não finge calcular essas
métricas a partir de similaridades. Só depois de release científico revisado
deverá haver confidence ou outcome probable no produto.
