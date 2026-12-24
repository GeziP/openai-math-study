param(
    [string]$OutputDir = (Join-Path $PSScriptRoot 'voice')
)

$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null

Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer

$linesPath = Join-Path $PSScriptRoot 'voice/lines.json'
$lines = Get-Content -LiteralPath $linesPath -Raw -Encoding UTF8 | ConvertFrom-Json

$preferred = @('Microsoft Yaoyao Desktop', 'Microsoft Huihui Desktop', 'Microsoft Yaoyao', 'Microsoft Huihui')
$voices = @($synth.GetInstalledVoices())
$selected = $null
foreach ($name in $preferred) {
    $selected = $voices | Where-Object { $_.VoiceInfo.Name -eq $name -and $_.VoiceInfo.Culture.Name -like 'zh-*' } | Select-Object -First 1
    if ($selected) { break }
}
if (-not $selected) {
    $selected = $voices | Where-Object { $_.VoiceInfo.Culture.Name -like 'zh-*' } | Select-Object -First 1
}
if (-not $selected) {
    throw 'No installed Chinese SAPI voice was found.'
}

$synth.SelectVoice($selected.VoiceInfo.Name)
$synth.Rate = 1
$synth.Volume = 100

try {
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $path = Join-Path $OutputDir ('scene-{0:D2}.wav' -f ($i + 1))
        $synth.SetOutputToWaveFile($path)
        $synth.Speak($lines[$i])
        $synth.SetOutputToNull()
        Write-Host ("Wrote {0}" -f $path)
    }
}
finally {
    $synth.Dispose()
}
