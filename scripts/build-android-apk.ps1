[CmdletBinding()]
param(
  [string]$SdkPath = 'D:\escuta-android-sdk',
  [string]$JavaPath = 'C:\Program Files\Java\jdk-17.0.20.1',
  [string]$BuildPath = 'D:\EscutaBuild',
  [string]$ApiUrl = '',
  [string]$Architectures = 'arm64-v8a,armeabi-v7a',
  [switch]$SkipDependencyInstall,
  [switch]$SkipPrebuild
)
$ErrorActionPreference = 'Stop'
function Invoke-External {
  param([string]$Executable, [string[]]$Arguments)
  # Windows PowerShell 5 treats native stderr as an error stream, even for successful tools.
  $ErrorActionPreference = 'Continue'
  & $Executable @Arguments
  if ($LASTEXITCODE -ne 0) { throw "Falha em $Executable (código $LASTEXITCODE)." }
}
$workspacePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$mobilePath = Join-Path $workspacePath 'apps\mobile'
if (-not $ApiUrl) {
  $network = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.IPv4Address } | Select-Object -First 1
  if (-not $network) { throw 'Informe -ApiUrl com o endereço do servidor acessível pelo celular.' }
  $apiHostAddress = @($network.IPv4Address.IPAddress)[0]
  $ApiUrl = "http://${apiHostAddress}:8000"
}
$resolvedBuildPath = [IO.Path]::GetFullPath($BuildPath)
if ($resolvedBuildPath.Contains(' ') -or $resolvedBuildPath -eq [IO.Path]::GetPathRoot($resolvedBuildPath)) {
  throw 'Use uma pasta de build própria, sem espaços, que não seja a raiz do disco.'
}
$buildMarker = Join-Path $resolvedBuildPath '.escuta-apk-build'
if ((Test-Path -LiteralPath $resolvedBuildPath) -and -not (Test-Path -LiteralPath $buildMarker)) {
  throw 'A pasta de build existe e não foi criada por este script. Escolha outra pasta.'
}
New-Item -ItemType Directory -Force -Path $resolvedBuildPath | Out-Null
Set-Content -LiteralPath $buildMarker -Value $workspacePath
$env:JAVA_HOME = $JavaPath
$env:ANDROID_HOME = [IO.Path]::GetFullPath($SdkPath)
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:GRADLE_USER_HOME = Join-Path $env:ANDROID_HOME 'gradle-cache'
$env:ESCUTA_LOCAL_PREVIEW = 'true'
$env:EXPO_PUBLIC_ALLOW_LOCAL_HTTP = 'true'
$env:EXPO_PUBLIC_API_URL = $ApiUrl
$env:CI = '1'
$signingPath = Join-Path $workspacePath 'data\android-signing'
New-Item -ItemType Directory -Force -Path $signingPath | Out-Null
$passwordPath = Join-Path $signingPath 'preview-password.txt'
if (-not (Test-Path -LiteralPath $passwordPath)) {
  $randomBytes = New-Object byte[] 32
  $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
  $generator.GetBytes($randomBytes)
  $generator.Dispose()
  Set-Content -LiteralPath $passwordPath -Value ([Convert]::ToBase64String($randomBytes)) -NoNewline
}
$env:ESCUTA_KEYSTORE_PATH = Join-Path $signingPath 'escuta-preview.jks'
$env:ESCUTA_KEYSTORE_PASSWORD = Get-Content -LiteralPath $passwordPath -Raw
if (-not (Test-Path -LiteralPath $env:ESCUTA_KEYSTORE_PATH)) {
  Invoke-External -Executable (Join-Path $JavaPath 'bin\keytool.exe') -Arguments @('-genkeypair', '-noprompt', '-keystore', $env:ESCUTA_KEYSTORE_PATH, '-alias', 'escuta-preview', '-keyalg', 'RSA', '-keysize', '3072', '-validity', '3650', '-dname', 'CN=Escuta Preview', '-storepass:env', 'ESCUTA_KEYSTORE_PASSWORD', '-keypass:env', 'ESCUTA_KEYSTORE_PASSWORD')
}
# Copy only application source. Never delete a pre-existing checkout or native project.
& robocopy $mobilePath $resolvedBuildPath /E /XD node_modules android ios dist .git .expo .claude /XF .env .env.local /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -ge 8) { throw 'Falha ao preparar a cópia para compilação.' }
Push-Location $resolvedBuildPath
try {
  if (-not $SkipDependencyInstall -or -not (Test-Path -LiteralPath (Join-Path $resolvedBuildPath 'node_modules'))) {
    Invoke-External -Executable 'npm.cmd' -Arguments @('ci', '--no-audit', '--no-fund')
  }
  if (-not $SkipPrebuild -or -not (Test-Path -LiteralPath (Join-Path $resolvedBuildPath 'android\app\build.gradle'))) {
    Invoke-External -Executable 'npx.cmd' -Arguments @('expo', 'prebuild', '--platform', 'android', '--no-install')
  }
  $sdkDeadline = (Get-Date).AddMinutes(10)
  $requiredSdkFiles = @('platforms\android-37.0\source.properties', 'build-tools\37.0.0\apksigner.bat', 'ndk\27.1.12297006\source.properties', 'cmake\3.22.1\bin\ninja.exe')
  while (@($requiredSdkFiles | Where-Object { -not (Test-Path -LiteralPath (Join-Path $SdkPath $_)) }).Count -gt 0) {
    if ((Get-Date) -gt $sdkDeadline) { throw 'SDK incompleto. Instale as plataformas e ferramentas indicadas na documentação.' }
    Start-Sleep -Seconds 2
  }
  $ninjaPath = Join-Path $SdkPath 'cmake\3.22.1\bin\ninja.exe'
  $ninjaVersion = & $ninjaPath --version
  if ([version]$ninjaVersion -lt [version]'1.12.0') {
    # The SDK's Ninja 1.10 cannot handle React Native codegen paths on Windows.
    $ninjaArchive = Join-Path $workspacePath 'data\ninja-win.zip'
    $priorProgress = $ProgressPreference
    try {
      $ProgressPreference = 'SilentlyContinue'
      Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/ninja-build/ninja/releases/download/v1.13.2/ninja-win.zip' -OutFile $ninjaArchive
    } finally { $ProgressPreference = $priorProgress }
    if ((Get-FileHash -LiteralPath $ninjaArchive -Algorithm SHA256).Hash.ToLower() -ne '07fc8261b42b20e71d1720b39068c2e14ffcee6396b76fb7a795fb460b78dc65') { throw 'Checksum do Ninja inválido.' }
    $ninjaBackup = Join-Path (Split-Path $ninjaPath) 'ninja-sdk-original.exe'
    if (-not (Test-Path -LiteralPath $ninjaBackup)) { Copy-Item -LiteralPath $ninjaPath -Destination $ninjaBackup }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $ninjaZip = [IO.Compression.ZipFile]::OpenRead($ninjaArchive)
    try { [IO.Compression.ZipFileExtensions]::ExtractToFile($ninjaZip.GetEntry('ninja.exe'), $ninjaPath, $true) }
    finally { $ninjaZip.Dispose() }
  }
  Push-Location (Join-Path $resolvedBuildPath 'android')
  try {
    Invoke-External -Executable '.\gradlew.bat' -Arguments @('app:assembleRelease', '--no-daemon', '--max-workers=4', '-Dorg.gradle.jvmargs=-Xmx4096m', "-PreactNativeArchitectures=$Architectures")
  } finally { Pop-Location }
  $apkSource = Join-Path $resolvedBuildPath 'android\app\build\outputs\apk\release\app-release.apk'
  $deliveryPath = Join-Path $workspacePath 'artifacts\android'
  New-Item -ItemType Directory -Force -Path $deliveryPath | Out-Null
  $apkTarget = Join-Path $deliveryPath 'escuta-preview.apk'
  Copy-Item -LiteralPath $apkSource -Destination $apkTarget
  Invoke-External -Executable (Join-Path $SdkPath 'build-tools\37.0.0\apksigner.bat') -Arguments @('verify', '--verbose', $apkTarget)
  $hash = Get-FileHash -LiteralPath $apkTarget -Algorithm SHA256
  Set-Content -LiteralPath (Join-Path $deliveryPath 'SHA256.txt') -Value "$($hash.Hash.ToLower())  escuta-preview.apk"
  Write-Output "APK pronto: $apkTarget"
} finally {
  Pop-Location
  Remove-Item Env:ESCUTA_KEYSTORE_PASSWORD -ErrorAction SilentlyContinue
}
