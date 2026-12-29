# Pregateste studioul pe un PC Windows nou. Se poate rula de mai multe ori.
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1            # baza: shorts, reclame, panou
#   ... -Montaj   # + montaj de filmari reale (circa 1 GB de modele, placa NVIDIA)
#   ... -Voce     # + voce locala Qwen (cativa GB, placa NVIDIA cu 6 GB)
#   ... -Tot      # toate
# Sunet, in probe (nu e folosit de filme): kitul mgaudio din github.com/Vincentwei1021/mg-styles-15, lib/audio (MIT), nu e in proiect.
# Mediu separat cu versiuni fixe: uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 --with numba==0.68.1 --with soundfile==0.14.0 python ...
# Fara pyloudnorm si pedalboard merge doar partial: masurarea tariei trebuie inlocuita, iar unele efecte (de ex. shimmer_hit) nu pornesc.
param([switch]$Montaj, [switch]$Voce, [switch]$Tot)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

function Say($m) { Write-Host "`n== $m" -ForegroundColor Cyan }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Run {
    $exe, $rest = $args
    & $exe @rest
    if ($LASTEXITCODE -ne 0) { throw "A esuat ($LASTEXITCODE): $args" }
}
function Need($cmd, $id) {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) { return }
    Say "Instalez $id"
    Run winget install --id $id -e --accept-source-agreements --accept-package-agreements
    Refresh-Path
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "$id instalat, dar '$cmd' nu e in PATH: deschide alt terminal si ruleaza din nou." }
}
# Descarca un model si verifica amprenta SHA256 (aceeasi ca pe PC-ul vechi).
function Get-Model($path, $url, $sha) {
    if (-not (Test-Path $path)) {
        New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
        Say "Descarc $path"
        Run curl.exe -fL --retry 3 -o "$path.part" $url
        Move-Item -Force "$path.part" $path
    }
    if ($sha -and (Get-FileHash $path -Algorithm SHA256).Hash -ne $sha) { throw "$path nu are amprenta asteptata. Sterge fisierul si ruleaza din nou." }
}
function New-Venv($dir) {
    if (-not (Test-Path "$dir\Scripts\python.exe")) { Run uv venv $dir --python 3.12 }
    return (Join-Path $Root "$dir\Scripts\python.exe")
}

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw 'Lipseste winget: instaleaza "App Installer" din Microsoft Store.' }
Say 'Programe'
Need git Git.Git
Need uv astral-sh.uv
Need ffmpeg Gyan.FFmpeg
Need npm OpenJS.NodeJS.LTS
Need claude Anthropic.ClaudeCode
if (-not (Get-Command python -ErrorAction SilentlyContinue) -or (Get-Command python).Source -like '*WindowsApps*') {
    Say 'Instalez Python 3.12'
    Run winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
    Refresh-Path
}

Say 'Kitul de animatie (randare, voce Kokoro, timpii cuvintelor)'
$KitRepo = Join-Path $HOME 'claude-animation-skills'
if (-not (Test-Path $KitRepo)) {
    Run git clone https://github.com/artemnovitckii/claude-animation-skills $KitRepo
    Run git -C $KitRepo checkout --quiet e225238a715e5533c0c8f1579eb159a2b849760a
}
Run powershell -NoProfile -ExecutionPolicy Bypass -File "$KitRepo\kit\setup.ps1" -Voice

Say 'Pachetele Python ale studioului'
Run uv sync

if ($Montaj -or $Voce -or $Tot) {
    # Vocea locala foloseste si mediul de montaj (verifica vorbele cu Whisper).
    Say 'Mediul de montaj'
    $py = New-Venv 'analysis\editing\venv'
    Run uv pip install --python $py -r scripts\pc\requirements-montaj.txt
    $m = 'analysis\editing\models'
    Get-Model "$m\rvm_resnet50_fp32.onnx" 'https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50_fp32.onnx' $null
    Get-Model "$m\face_detection_yunet_2023mar.onnx" 'https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx' '8F2383E4DD3CFBB4553EA8718107FC0423210DC964F9F4280604804ED2552FA4'
    $w = 'https://huggingface.co/Zoont/faster-whisper-large-v3-turbo-int8-ct2/resolve/main'
    Get-Model "$m\turbo-int8\model.bin" "$w/model.bin" '7482F978F9493B93B3D0BF68A148A1A62CA02547E8EE981358FF8EF2DE8A9418'
    foreach ($f in 'config.json', 'preprocessor_config.json', 'tokenizer.json', 'vocabulary.json') { Get-Model "$m\turbo-int8\$f" "$w/$f" $null }
}

if ($Voce -or $Tot) {
    Say 'Vocea locala (Qwen VoiceDesign)'
    New-Item -ItemType Directory -Force 'raw\voice-lab', 'raw\edit-test' | Out-Null
    foreach ($f in 'takes.py', 'cut_lines.py', 'guard_run.py') {
        if (-not (Test-Path "raw\voice-lab\$f")) { Copy-Item "scripts\pc\voice-lab\$f" "raw\voice-lab\$f" }
    }
    if (-not (Test-Path 'raw\edit-test\transcribe.py')) { Copy-Item 'scripts\pc\voice-lab\transcribe.py' 'raw\edit-test\transcribe.py' }
    $py = New-Venv 'raw\voice-lab\qwen\.venv'
    Run uv pip install --python $py -r scripts\pc\requirements-voce.txt --extra-index-url https://download.pytorch.org/whl/cu126 --index-strategy unsafe-best-match
    Get-Model 'analysis\voice-gap\models\spk\resnet34.onnx' 'https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet34-LM/resolve/main/voxceleb_resnet34_LM.onnx' '7BB2F06E9DF17CDF1EF14EE8A15AB08ED28E8D0EF5054EE135741560DF2EC068'
    $env:HF_HOME = Join-Path $Root 'raw\voice-lab\hf'
    $env:HF_HUB_DISABLE_TELEMETRY = '1'
    $env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
    Run $py -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign')"
}

Say 'Verificare'
Run uv run pytest -q

Write-Host @'

Gata. Raman de facut de mana (detalii in README.md):
  1. claude          -> autentificare cu contul tau
  2. Porneste-studio.bat, apoi http://127.0.0.1:8765/ui/
  3. Cheia ElevenLabs se introduce din nou (nu se muta intre PC-uri)
  4. Copiaza videos\, raw\, references\, output\ de pe PC-ul vechi, daca le vrei
'@
