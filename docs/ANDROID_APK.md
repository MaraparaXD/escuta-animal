# APK Android de teste

O APK é uma compilação de release com o JavaScript incluído e assinatura própria
de teste. Não precisa do Expo Go nem do Metro. A identificação por IA continua no
servidor; o APK não inclui os modelos no celular.

Arquivo gerado e verificado em 26/10/2026: `artifacts/android/escuta-preview-1.0.1.apk`
(46.821.174 bytes), versão 1.0.1, versionCode 2, pacote `br.app.escuta`.
`escuta-preview.apk` contém a mesma atualização. Inclui ARM de 32 e 64 bits,
com Android mínimo 7.0 (API 24). Assinatura APK v2 validada, integridade ZIP/CRC e
presença do bundle Hermes conferidas. Não foi testado em aparelho físico.

Com o servidor de download desta sessão ativo, o celular na mesma rede pode abrir
`http://192.168.1.11:8082/escuta-preview-1.0.1.apk`. Para reativar esse download após
reiniciar o computador, execute na raiz:

```powershell
uv run python -m http.server 8082 --bind 192.168.1.11 --directory artifacts/android
```

Troque o IP no comando caso a rede atribua outro endereço. A assinatura pública
e o relatório de verificação estão na mesma pasta do APK; a chave privada não está.

## Instalar e conectar

1. Copie `artifacts/android/escuta-preview-1.0.1.apk` para o celular e abra o arquivo.
2. Autorize a instalação por essa origem quando o Android solicitar.
3. Deixe o computador e o celular na mesma rede local.
4. Mantenha os serviços ativos com `docker compose up -d` no computador.
5. No Escuta, abra Configurações e verifique a conexão. O endereço inicial desta
   compilação é `http://192.168.1.11:8000`.

SHA256 desta entrega: `7b11e99ecd4899228a58769f7d5d70e085f1e6c1e63b443499ada8beb288d90b`.

Se o IP do computador mudar, atualize o endereço nas configurações. Esta variante
permite HTTP apenas para endereços privados na configuração do cliente. Para uso
pela internet, publique a API em HTTPS e use esse endereço.

O Windows precisa permitir conexões à porta 8000 na rede privada. A concessão de
microfone é solicitada pelo Android somente quando você inicia uma gravação.

## Correção 1.0.1

A versão 1.0.1 (versionCode 2) substitui a parte multipart legada
`{uri, name, type}` por `File` do `expo-file-system`, com transporte explícito
`expo/fetch`. O encoder do Expo SDK 58 rejeita o formato anterior com
`Unsupported FormDataPart implementation`. A atualização usa a mesma chave
de assinatura da versão 1.0.0, permitindo instalar sobre a anterior.

O teste `scripts/test-native-upload.cjs` reproduz a exceção antiga usando o
FormData do React Native e o encoder reais instalados. Depois executa o módulo
de API do aplicativo com arquivos WAV e M4A sintéticos contra o backend local,
confere a reprodução WAV e remove a sessão de teste. Apenas a ponte nativa de
leitura de arquivos é simulada com leituras do disco no Node. Esse teste não
substitui a validação em aparelho físico.

```powershell
node scripts/test-native-upload.cjs data/upload-fixtures/picker.wav data/upload-fixtures/microphone.m4a
```

Com as dependências instaladas, API local ativa e os arquivos de teste presentes,
o relatório fica em `artifacts/native-upload-regression.json`. Foram recebidos
áudios de 2,0 s (WAV) e 2,048 s (M4A convertido pelo servidor). TypeScript e ESLint
também passaram.

## Reproduzir a compilação

O comando preferencial para builds em nuvem está configurado em `apps/mobile/eas.json`:
`npx eas-cli@latest build --platform android --profile preview`. Requer login e
projeto configurado no EAS. O ambiente desta entrega não estava autenticado;
foi usada a compilação local descrita na documentação oficial do Expo.

Ferramentas locais: JDK 17, Android SDK Platform 37.0, Build Tools 37.0.0, NDK
27.1.12297006 e CMake 3.22.1. A geração nativa é feita por Expo prebuild, sem
alteração manual dos diretórios Android. O script usa uma cópia de compilação
sem espaços no caminho, para compatibilidade com CMake no Windows.
O script atualiza o Ninja antigo do SDK para a versão oficial 1.13.2 com SHA256
verificado e preserva uma cópia do executável original. O config plugin também
limita o tamanho dos caminhos de objetos C++ para evitar MAX_PATH no Windows.

Na raiz do projeto:

```powershell
./scripts/build-android-apk.ps1 -ApiUrl http://192.168.1.11:8000
```

Os parâmetros SdkPath, JavaPath e BuildPath permitem adaptar as instalações.
Sem ApiUrl explícita, o script detecta o IPv4 da conexão com gateway padrão.
Configuração de rede e assinatura são aplicadas por `app.config.ts` e um config
plugin. Credenciais ficam em `data/android-signing`, fora do Git. Preserve essa
pasta para assinar atualizações com a mesma chave. Não compartilhe a senha ou o
keystore junto com o APK.

O script verifica a assinatura com apksigner e grava `artifacts/android/SHA256.txt`.
Builds de produção devem usar HTTPS, credenciais próprias de distribuição e uma
versão de aplicativo incrementada. O EAS profile production gera AAB para a loja.
## Entrega atual — 1.0.2 (API pública da VPS)

O arquivo `artifacts/android/escuta-preview-1.0.2.apk` foi compilado em
29/11/2026 com `https://tiago.lat/escuta-api` embutido no bundle. Ele usa
versionCode 3, pacote `br.app.escuta` e suporta `arm64-v8a` e `armeabi-v7a`.
SHA256: `30b2bf41cd6b56755fc7661d2812b14cb82d74f637a0e52e4cbf032c6ccfbbaa`.

Para testar pela internet, instale esse APK e use a API pública; não é necessário
deixar este computador ligado. A API respondeu HTTPS 200 e o smoke test externo
com WAV concluiu upload, identificação, reprodução, histórico e remoção da sessão.
Como o WAV é um sinal sintético, o resultado esperado é `unknown`.

Esta é uma prévia controlada na VPS: SQLite e armazenamento local, `PRODUCTION=false`,
um serviço uvicorn de usuário e um catálogo de referências ainda vazio. Não é a
implantação final com PostgreSQL/S3; o catálogo opcional não foi populado porque a
fonte Wikimedia respondeu HTTP 429 durante o bootstrap.

## Correção 1.0.3 — recuperação de sessão

O APK `artifacts/android/escuta-preview-1.0.3.apk` corrige respostas
`401 Sessão inválida` causadas por um token salvo no celular que não existe mais
na VPS. Ao receber 401 em uma chamada autenticada, o cliente remove somente o
token usado naquela chamada, cria uma sessão nova e repete a operação uma vez.

A regressão foi validada contra `https://tiago.lat/escuta-api` iniciando com um
token propositalmente vencido. Os uploads WAV e M4A, a reprodução e a remoção da
sessão passaram. O APK usa versionCode 4, suporta ARM32/ARM64 e mantém a mesma
assinatura das versões anteriores.

SHA256: `738be870421d682aca2cf362ef8ba3e194ef2812427c847e1b36bf1bb7efbf76`.
