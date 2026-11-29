# Pipeline de áudio e IA

## Entrada e segurança

Até 20 MiB, 0,5 a 60 segundos. Extensão permitida e assinatura binária são
verificadas; o MIME informado pelo remetente não é considerado prova. FFmpeg
decodifica em subprocesso com timeout de 20 s, uma thread e protocolos file/pipe.
Playlists e URLs não são aceitas. Somente a faixa de áudio é extraída. A saída
é limitada a 61 s; arquivos maiores são rejeitados. Metadados são descartados na
normalização para WAV PCM16, mono, 16 kHz.

## Segmentação e roteamento

Janela energética de 0,5 s, RMS > 0,003, margem de 0,5 s; regiões adjacentes são
unidas e divididas em até cinco segundos. É um detector energético simples, não
um detector neural de vocalização nem separação de fontes. Pode perder sons fracos.
Janelas finais curtas recebem padding para o modelo, preservando o tempo real.

YAMNet Google v1 calcula 521 eventos e embeddings médios de 1024 dimensões.
Roteamento usa uma lista explícita de eventos animais. Pontuação abaixo de 0,20
ou fala dominante produz `unknown`. Valores são limiares operacionais, não
garantias de detecção fora da distribuição.

Aves passam pelo Perch v1, variante `bird-vocalization-classifier/8`, cinco segundos
a 32 kHz, pico normalizado para 0,25. São retornados os três maiores logits com
nomes mapeados pela taxonomia oficial versionada. Logits não são softmax nem
probabilidades calibradas. Há 10.932 rótulos no modelo; 10.885 possuem mapeamento
científico não ambíguo na conversão usada. Isso não mede acurácia nem cobertura local.

## Evidências e decisão

Embeddings YAMNet buscam até três referências autorizadas do mesmo grupo. Cada
resultado inclui fonte, autor, licença e áudio. Não se transforma cosseno em
confiança. A comparação exata da referência com ela própria é teste técnico de
indexação, nunca validação científica.

`partial`: evento animal com evidência suficiente para grupo. Pode conter
hipóteses de aves e referências semelhantes, com aviso de incerteza.

`unknown`: silêncio, fala dominante, baixa evidência ou som não coberto. Falha
operacional é `failed`, separada de uma inferência inconclusiva.

`probable`: reservado até existir uma versão avaliada e calibrada com dados
independentes. Nenhuma resposta atual atribui esse estado. `confidence` é sempre
null. Não há treinamento de uma rede do zero nem uso das gravações pessoais.

Cada janela pode ter hipóteses diferentes; vocalizações sobrepostas não são
separadas e a média de frames pode diluir eventos curtos. Répteis e várias classes
de mamíferos silvestres não têm classificador especializado integrado.

## Reprodutibilidade

Modelos baixados somente pelo comando explícito, URLs versionadas e SHA256 fixos.
Extração recusa traversal e links; manifesto registra origem, licença e hash.
Taxonomia Hoplite fixada no commit `379704149b8f22771d4cb89f06d43e584c48411e`, com
hash verificado. Pesos são TensorFlow SavedModel; CPU suficiente, sem GPU.

A taxonomia e os pesos possuem sua própria versão. Mudanças no backbone,
normalização ou agregação exigem reindexação das referências e nova avaliação.
