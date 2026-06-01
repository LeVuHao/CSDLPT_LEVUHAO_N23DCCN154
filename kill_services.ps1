$ports = @(5000, 8001, 8002, 8003, 9000, 9001)
$connections = netstat -ano | Select-String 'LISTENING'
foreach ($port in $ports) {
    $line = $connections | Select-String ":$port\s"
    if ($line) {
        $parts = $line -split '\s+'
        $the_pid = $parts[-1]
        Write-Host "Stopping PID $the_pid on port $port"
        Stop-Process -Id $the_pid -Force -ErrorAction SilentlyContinue
    }
}
Write-Host "Done. All service processes killed."
