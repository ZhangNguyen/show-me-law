# kill B's codex processes (out path in legalrag_d5b_codexwd) older than 260 s: llm.call's timeout kills only cmd.exe, children linger
while ($true) {
  $now = Get-Date
  Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'legalrag_d5b_codexwd' -and ($now - $_.CreationDate).TotalSeconds -gt 260 } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  if (Select-String -Path C:\LegalRAG\experiments\D5\B\runs\score_r2_log.txt -Pattern 'SCORE_ALL_DONE|Traceback' -Quiet -ErrorAction SilentlyContinue) { break }
  Start-Sleep 30
}
