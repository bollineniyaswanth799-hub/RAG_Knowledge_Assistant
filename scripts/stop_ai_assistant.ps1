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

function Get-CimCreationTicks {
  param($Process)

  if (-not $Process.CreationDate) {
    return 0L
  }
  if ($Process.CreationDate -is [datetime]) {
    return $Process.CreationDate.ToUniversalTime().Ticks
  }
  return [System.Management.ManagementDateTimeConverter]::ToDateTime(
    [string]$Process.CreationDate
  ).ToUniversalTime().Ticks
}

function Test-TimestampMatch {
  param(
    [long]$FirstTicks,
    [long]$SecondTicks
  )

  return [Math]::Abs($FirstTicks - $SecondTicks) -le 200000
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

    $cimProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$Entry.ProcessId)" -ErrorAction Stop
    return $cimProcess.CommandLine -and $cimProcess.CommandLine.Contains([string]$Entry.CommandMarker)
  }
  catch {
    return $false
  }
}

function Get-ProcessTree {
  param(
    [int]$RootProcessId,
    [long]$RootStartTicks,
    [object[]]$ProcessSnapshot
  )

  $result = @()
  $queue = @([PSCustomObject]@{
    ProcessId = $RootProcessId
    StartTicks = $RootStartTicks
    Depth = 0
  })

  while ($queue.Count -gt 0) {
    $parent = $queue[0]
    if ($queue.Count -eq 1) {
      $queue = @()
    }
    else {
      $queue = @($queue | Select-Object -Skip 1)
    }

    foreach ($child in $ProcessSnapshot) {
      if ([int]$child.ParentProcessId -ne [int]$parent.ProcessId) {
        continue
      }

      $childStartTicks = Get-CimCreationTicks -Process $child
      if (($childStartTicks + 200000) -lt [long]$parent.StartTicks) {
        continue
      }

      $entry = [PSCustomObject]@{
        ProcessId = [int]$child.ProcessId
        ParentProcessId = [int]$child.ParentProcessId
        StartTicks = [long]$childStartTicks
        Depth = [int]$parent.Depth + 1
        Name = [string]$child.Name
        ExecutablePath = [string]$child.ExecutablePath
        CommandLine = [string]$child.CommandLine
      }
      $result += $entry
      $queue += $entry
    }
  }

  return $result
}

try {
  $statePath = Get-LauncherStatePath
  if (-not (Test-Path -LiteralPath $statePath -PathType Leaf)) {
    Write-Host "No launcher state was found. No processes were stopped."
    exit 0
  }

  $state = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
  $processSnapshot = @(Get-CimInstance Win32_Process)
  $stoppedIds = @{}
  $unverifiedIds = @{}

  foreach ($root in @($state.Processes)) {
    $tree = @(Get-ProcessTree `
      -RootProcessId ([int]$root.ProcessId) `
      -RootStartTicks ([long]$root.StartedUtcTicks) `
      -ProcessSnapshot $processSnapshot)
    if (-not (Test-LauncherWindow $root)) {
      $rootInSnapshot = $processSnapshot |
        Where-Object { [int]$_.ProcessId -eq [int]$root.ProcessId } |
        Select-Object -First 1
      if ($rootInSnapshot) {
        Write-Host "Leaving PID $($root.ProcessId) untouched: its identity no longer matches this launch." -ForegroundColor Yellow
        continue
      }

      $ownedParents = @([int]$root.ProcessId)
      $verifiedTree = @()
      foreach ($entry in ($tree | Sort-Object -Property Depth)) {
        if ($entry.Depth -eq 1) {
          $expectedChild = if ($root.Role -eq "backend") {
            $entry.Name -eq "python.exe" -and
              $entry.ExecutablePath -eq (Join-Path $state.ProjectRoot ".venv\Scripts\python.exe") -and
              ([string]$entry.CommandLine).Contains([string]$root.CommandMarker)
          }
          else {
            $entry.Name -eq "node.exe" -and
              ([string]$entry.CommandLine).Contains("npm-cli.js run dev -- --host 127.0.0.1")
          }
          if (-not $expectedChild) {
            continue
          }
        }
        elseif ($entry.ParentProcessId -notin $ownedParents) {
          continue
        }

        $verifiedTree += $entry
        $ownedParents += [int]$entry.ProcessId
      }
      $tree = $verifiedTree
    }

    $tree += [PSCustomObject]@{
      ProcessId = [int]$root.ProcessId
      StartTicks = [long]$root.StartedUtcTicks
      Depth = 0
    }

    foreach ($entry in ($tree | Sort-Object -Property Depth -Descending)) {
      if ($stoppedIds.ContainsKey([string]$entry.ProcessId)) {
        continue
      }

      try {
        $process = Get-Process -Id ([int]$entry.ProcessId) -ErrorAction Stop
        $snapshotProcess = $processSnapshot |
          Where-Object { [int]$_.ProcessId -eq [int]$entry.ProcessId } |
          Select-Object -First 1
        $currentProcess = Get-CimInstance Win32_Process `
          -Filter "ProcessId = $([int]$entry.ProcessId)" `
          -ErrorAction Stop
        if (
          -not (Test-TimestampMatch `
            -FirstTicks $process.StartTime.ToUniversalTime().Ticks `
            -SecondTicks ([long]$entry.StartTicks)) -or
          -not $snapshotProcess -or
          [int]$currentProcess.ParentProcessId -ne [int]$snapshotProcess.ParentProcessId -or
          $currentProcess.CommandLine -ne $snapshotProcess.CommandLine -or
          $currentProcess.ExecutablePath -ne $snapshotProcess.ExecutablePath
        ) {
          Write-Host "Leaving PID $($entry.ProcessId) untouched: the process identity changed." -ForegroundColor Yellow
          $unverifiedIds[[string]$entry.ProcessId] = $true
          continue
        }

        Stop-Process -Id ([int]$entry.ProcessId) -Force -ErrorAction Stop
        $stoppedIds[[string]$entry.ProcessId] = $true
      }
      catch {
        $stillRunning = Get-Process -Id ([int]$entry.ProcessId) -ErrorAction SilentlyContinue
        if ($stillRunning) {
          Write-Host "Could not stop PID $($entry.ProcessId): $($_.Exception.Message)" -ForegroundColor Yellow
          $unverifiedIds[[string]$entry.ProcessId] = $true
        }
      }
    }
  }

  if ($unverifiedIds.Count -eq 0) {
    Remove-Item -LiteralPath $statePath -Force
  }
  if ($unverifiedIds.Count -gt 0) {
    Write-Host "Some processes could not be verified and were left untouched. The launcher state is retained so you can retry safely." -ForegroundColor Yellow
  }
  elseif ($stoppedIds.Count -gt 0) {
    Write-Host "Stopped only the backend and frontend process trees started by this launcher." -ForegroundColor Green
  }
  else {
    Write-Host "No matching launcher processes were running. No unrelated processes were stopped."
  }
}
catch {
  Write-Host "Stop failed: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
