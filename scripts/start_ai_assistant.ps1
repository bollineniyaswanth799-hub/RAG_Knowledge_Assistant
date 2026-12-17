$ErrorActionPreference = "Stop"

function Get-LauncherStatePath {
  $rootPath = [System.IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot)).TrimEnd("\")
  $hash = [System.Security.Cryptography.SHA256]::Create()
  try {
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($rootPath.ToLowerInvariant())
    $rootId = [System.BitConverter]::ToString($hash.ComputeHash($bytes)).Replace("-", "").Substring(0, 16).ToLowerInvariant()
  }
  finally {
    $hash.Dispose()
  }

  $basePath = if ($env:LOCALAPPDATA) {
    Join-Path $env:LOCALAPPDATA "AIKnowledgeAssistant"
  }
  else {
    Join-Path $env:TEMP "AIKnowledgeAssistant"
  }
  Join-Path $basePath "$rootId-processes.json"
}

function Get-ProcessCommandLine {
  param([int]$ProcessId)

  $process = Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue
  if ($process) {
    return $process.CommandLine
  }
  return $null
}

function Test-LauncherWindow {
  param($Entry)

  try {
    $process = Get-Process -Id ([int]$Entry.ProcessId) -ErrorAction Stop
    if ($process.ProcessName -ne "cmd") {
      return $false
    }
    if ($process.StartTime.ToUniversalTime().Ticks -ne [long]$Entry.StartedUtcTicks) {
      return $false
    }

    $commandLine = Get-ProcessCommandLine -ProcessId ([int]$Entry.ProcessId)
    return $commandLine -and $commandLine.Contains([string]$Entry.CommandMarker)
  }
  catch {
    return $false
  }
}

function Test-Endpoint {
  param([string]$Url)

  try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 3
    return $response.StatusCode -eq 200
  }
  catch {
    return $false
  }
}

function Wait-ForApplication {
  param([int]$TimeoutSeconds = 150)

  $backendUrl = "http://127.0.0.1:8000/api/health"
  $frontendUrl = "http://127.0.0.1:5173/"
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $lastProgress = -1

  Write-Host "Waiting for FastAPI and Vite to become ready..." -ForegroundColor Cyan
  while ((Get-Date) -lt $deadline) {
    if ((Test-Endpoint $backendUrl) -and (Test-Endpoint $frontendUrl)) {
      return $true
    }

    $elapsed = [int]($TimeoutSeconds - ($deadline - (Get-Date)).TotalSeconds)
    if ($elapsed -ge ($lastProgress + 10)) {
      Write-Host "  Still starting ($elapsed seconds elapsed)."
      $lastProgress = $elapsed
    }
    Start-Sleep -Seconds 1
  }
  return $false
}

function Get-ListeningOwner {
  param([int]$Port)

  $connection = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue |
    Select-Object -First 1
  if (-not $connection) {
    return $null
  }

  $owner = Get-Process -Id $connection.OwningProcess -ErrorAction SilentlyContinue
  $name = if ($owner) { $owner.ProcessName } else { "unknown process" }
  return [PSCustomObject]@{
    Port = $Port
    ProcessId = $connection.OwningProcess
    ProcessName = $name
  }
}

try {
  $projectRoot = [System.IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
  $python = Join-Path $projectRoot ".venv\Scripts\python.exe"
  $frontendRoot = Join-Path $projectRoot "frontend"
  $viteEntry = Join-Path $frontendRoot "node_modules\vite\bin\vite.js"

  if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python virtual environment was not found. Expected: $python"
  }
  if (-not (Get-Command node.exe -ErrorAction SilentlyContinue)) {
    throw "Node.js is missing or not on PATH. Install Node.js 20 or newer, then reopen this launcher."
  }
  if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw "npm is missing or not on PATH. Install Node.js with npm, then reopen this launcher."
  }
  if (-not (Test-Path -LiteralPath $frontendRoot -PathType Container)) {
    throw "Frontend folder was not found: $frontendRoot"
  }
  if (-not (Test-Path -LiteralPath $viteEntry -PathType Leaf)) {
    throw "Frontend dependencies are missing. Run 'npm install' in '$frontendRoot' and try again."
  }

  $statePath = Get-LauncherStatePath
  if (Test-Path -LiteralPath $statePath -PathType Leaf) {
    $state = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    $activeWindows = @($state.Processes | Where-Object { Test-LauncherWindow $_ })

    if ($activeWindows.Count -eq 2) {
      Write-Host "This launcher already started both servers." -ForegroundColor Yellow
      if (Wait-ForApplication) {
        Start-Process "http://127.0.0.1:5173/"
        Write-Host "The application is ready at http://127.0.0.1:5173/" -ForegroundColor Green
        exit 0
      }
      throw "The launcher windows are still open, but the application did not become ready. Check those windows; use STOP_AI_ASSISTANT.bat before retrying."
    }
    if ($activeWindows.Count -gt 0) {
      throw "A previous launcher window is still active. Use STOP_AI_ASSISTANT.bat, then try again."
    }

    Remove-Item -LiteralPath $statePath -Force
  }

  foreach ($port in @(8000, 5173)) {
    $owner = Get-ListeningOwner -Port $port
    if ($owner) {
      throw "Port $($owner.Port) is already in use by $($owner.ProcessName) (PID $($owner.ProcessId)). No server was started. Close that application or use its existing server."
    }
  }

  Write-Host "Starting AI Knowledge Assistant..." -ForegroundColor Cyan
  Write-Host "Backend and frontend will open in separate terminal windows."

  $stateDirectory = Split-Path -Parent $statePath
  New-Item -ItemType Directory -Path $stateDirectory -Force | Out-Null
  $state = [PSCustomObject]@{
    ProjectRoot = $projectRoot
    Processes = @()
  }

  $backendMarker = "-m uvicorn api.main:app"
  $backendCommand = 'title AI Knowledge Assistant - FastAPI & cd /d "' + $projectRoot + '" && "' + $python + '" -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload'
  $backendWindow = Start-Process -FilePath $env:ComSpec -ArgumentList @("/k", $backendCommand) -PassThru -WindowStyle Normal
  $backendIdentity = [PSCustomObject]@{
    Role = "backend"
    ProcessId = $backendWindow.Id
    StartedUtcTicks = (Get-Process -Id $backendWindow.Id).StartTime.ToUniversalTime().Ticks
    CommandMarker = $backendMarker
  }
  $state.Processes = @($backendIdentity)
  $state | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $statePath -Encoding UTF8

  $frontendMarker = "npm run dev -- --host 127.0.0.1"
  $frontendCommand = 'title AI Knowledge Assistant - React & cd /d "' + $frontendRoot + '" && npm run dev -- --host 127.0.0.1'
  $frontendWindow = Start-Process -FilePath $env:ComSpec -ArgumentList @("/k", $frontendCommand) -PassThru -WindowStyle Normal
  $frontendIdentity = [PSCustomObject]@{
    Role = "frontend"
    ProcessId = $frontendWindow.Id
    StartedUtcTicks = (Get-Process -Id $frontendWindow.Id).StartTime.ToUniversalTime().Ticks
    CommandMarker = $frontendMarker
  }
  $state.Processes = @($backendIdentity, $frontendIdentity)
  $state | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $statePath -Encoding UTF8

  if (-not (Wait-ForApplication)) {
    throw "The servers did not become ready within 150 seconds. Check both terminal windows for errors. Use STOP_AI_ASSISTANT.bat to close only these launcher windows."
  }

  Start-Process "http://127.0.0.1:5173/"
  Write-Host "AI Knowledge Assistant is ready at http://127.0.0.1:5173/" -ForegroundColor Green
}
catch {
  Write-Host "Startup failed: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
