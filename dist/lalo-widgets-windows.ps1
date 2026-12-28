# Colección de widgets de Lalo para Windows 10/11 (sin administrador).
#   irm https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-windows.ps1 | iex
# Todo queda en %LOCALAPPDATA%\LaloWidgets. «Quitar» lo borra y devuelve la barra, el fondo y el tema de Windows.
$PY_SHA = '0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8'
$ZIP_SHA = '3bacfd4d54d6769bac1032f3b85d7e243b8739fd81695562bd9916fb56fb3979'
$VERSION = '2026.12.28+53dfad49'
$NUMERO = '1798476360'
& {
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072
$base = if ($env:LALO_BASE) { $env:LALO_BASE } else { 'https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist' }
$dir = Join-Path $env:LOCALAPPDATA 'LaloWidgets'
$prog = Join-Path $dir 'programa'; $pydir = Join-Path $dir 'python'; $casa = Join-Path $dir 'datos'
$pyw = Join-Path $pydir 'tools\pythonw.exe'; $py = Join-Path $pydir 'tools\python.exe'
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Widgets de Lalo'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$unKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\LaloWidgets'
$solo = $env:LALO_ACCION          # instalar | quitar | restaurar | actualizar | volver : sin preguntas (los dos últimos, desde Ajustes → Actualizaciones)

function Di($t, $c = 'Gray') { Write-Host "  $t" -ForegroundColor $c }
function Pregunta($t) { if ($solo) { return $false }; (Read-Host "  $t [s/N]") -match '^\s*[sS]' }
function Baja($url, $a, $sha) {
    for ($i = 1; $i -le 3; $i++) {
        try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $a; break } catch { if ($i -eq 3) { throw "No se pudo bajar $url : $_" }; Start-Sleep 2 }
    }
    if ($sha -and (Get-FileHash $a -Algorithm SHA256).Hash -ne $sha) { Remove-Item $a; throw "El archivo bajado no coincide con el esperado: $url" }
}
function Mios { Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($pydir, 'OrdinalIgnoreCase') } }
function Cierra {
    if (-not (Test-Path $py) -or -not (Mios)) { return }
    Di 'Cerrando los widgets…'
    Push-Location $prog
    try { & $py -m nucleo.principal --salir | Out-Null } catch {} finally { Pop-Location }
    for ($i = 0; $i -lt 24 -and (Mios); $i++) { Start-Sleep -Milliseconds 500 }
    Mios | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }   # solo los de esta carpeta
}
function Restaura {
    if (-not (Test-Path (Join-Path $casa 'windows-antes.json'))) { return }
    Push-Location $prog
    try { & $py -m nucleo.escritorio restaurar $casa } finally { Pop-Location }
    Di 'Barra de tareas, fondo y tema de Windows: como estaban.' Green
}
# ---------- cambio de versión con vuelta atrás ----------
$ant = "$prog.anterior"
function Mueve($a, $b) {          # el antivirus o un proceso que termina pueden tener algo abierto un momento
    for ($i = 1; ; $i++) { try { Move-Item $a $b -ErrorAction Stop; return } catch { if ($i -ge 20) { throw }; Start-Sleep -Milliseconds 500 } }
}
function Paquetes($req) {
    $ErrorActionPreference = 'Continue'
    & $py -m pip install --disable-pip-version-check --no-warn-script-location --only-binary=:all: --quiet -r $req 2>&1 | ForEach-Object { Di "$_" DarkGray }
    if ($LASTEXITCODE) { return $false }
    Copy-Item $req (Join-Path $pydir 'requisitos.txt') -Force
    return $true
}
function Regresa {                # vuelve a poner el programa anterior
    if (-not (Test-Path $ant)) { return $false }
    $x = "$prog.malo"; Remove-Item $x -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path $prog) { Mueve $prog $x }
    try { Mueve $ant $prog } catch { if (Test-Path $x) { Mueve $x $prog }; throw }
    Remove-Item $x -Recurse -Force -ErrorAction SilentlyContinue
    $r = "$prog\requisitos.txt"
    if ((Get-FileHash $r).Hash -ne (Get-FileHash (Join-Path $pydir 'requisitos.txt')).Hash) { Paquetes $r | Out-Null }
    return $true
}
function Sana {                   # ¿la interfaz abrió y contesta? (hasta 90 s; la primera vez tarda más)
    Push-Location $prog
    try {
        for ($i = 0; $i -lt 45; $i++) {
            & $py -m nucleo.principal --vive | Out-Null
            if ($LASTEXITCODE -eq 0) { Start-Sleep 8; & $py -m nucleo.principal --vive | Out-Null; return $LASTEXITCODE -eq 0 }
            Start-Sleep 2
        }
        return $false
    } finally { Pop-Location }
}
function Resultado($ok, $motivo) {
    $f = Join-Path $casa 'config\lalo-widgets\novedades-resultado.json'
    $numero = 0; if ($NUMERO -match '^\d+$') { $numero = [long]$NUMERO }
    [IO.File]::WriteAllText($f, (@{ ok = $ok; motivo = $motivo; numero = $numero } | ConvertTo-Json))
}

function Acceso($nombre, $destino, $arg, $icono) {
    $s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $menu "$nombre.lnk"))
    $s.TargetPath = $destino; $s.Arguments = $arg; $s.WorkingDirectory = $prog
    if ($icono) { $s.IconLocation = $icono }
    $s.Save()
}
function Abre { Remove-Item Env:LALO_ACCION, Env:LALO_BASE -ErrorAction SilentlyContinue; Start-Process -FilePath $pyw -ArgumentList "-m nucleo.principal `"$prog\interfaz`" --config `"$casa`"" -WorkingDirectory $prog }

function Instala {
    if ([Environment]::OSVersion.Version.Build -lt 19041) { throw 'Hace falta Windows 10 (2004) o Windows 11.' }
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Hace falta Windows de 64 bits.' }
    $nuevo = -not (Test-Path $prog)
    if (-not $nuevo -and -not $solo -and -not (Pregunta 'Ya está instalado. ¿Actualizar el programa? (tus ajustes se conservan)')) { return }
    New-Item -ItemType Directory -Force $dir, $casa, $menu | Out-Null
    $tmp = Join-Path $dir 'bajando'; Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $tmp | Out-Null
    try {
        Di '1/5  Programa'
        Baja "$base/lalo-widgets-windows.zip" "$tmp\p.zip" $ZIP_SHA
        Expand-Archive "$tmp\p.zip" "$tmp\programa"
        if (-not (Test-Path $py)) {
            Di '2/5  Python 3.12 (propio, no toca otro que tengas)'
            Baja 'https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg' "$tmp\py.zip" $PY_SHA
            Expand-Archive "$tmp\py.zip" "$tmp\python"
            Move-Item "$tmp\python" $pydir
        }
        Di '3/5  Paquetes (Qt y servicios; ~250 MB la primera vez)'
        $req = "$tmp\programa\requisitos.txt"; $marca = Join-Path $pydir 'requisitos.txt'
        if (-not (Test-Path $marca) -or (Get-FileHash $req).Hash -ne (Get-FileHash $marca).Hash) {
            if ($solo -eq 'actualizar') { Cierra }      # sus archivos no se pueden cambiar mientras están en uso
            if (-not (Paquetes $req)) {
                if ((Test-Path $marca)) { Copy-Item $marca "$tmp\antes.txt"; Paquetes "$tmp\antes.txt" | Out-Null }   # los de la versión que sigue puesta
                throw 'pip no pudo instalar los paquetes (revisa la conexión y vuelve a intentar).'
            }
        }
        Di '4/5  Fuentes'
        $fu = Join-Path $dir 'fuentes'; New-Item -ItemType Directory -Force $fu | Out-Null
        foreach ($l in Get-Content "$tmp\programa\fuentes.txt") {
            $n, $u, $h = $l -split '\s+'
            if ($n -and -not (Test-Path "$fu\$n")) { Baja $u "$tmp\$n" $h; Move-Item "$tmp\$n" "$fu\$n" }
        }
        Di '5/5  Colocando todo'
        Cierra
        New-Item -ItemType Directory -Force "$tmp\programa\interfaz\fuentes" | Out-Null
        Copy-Item "$fu\*" "$tmp\programa\interfaz\fuentes"
        if (Test-Path $prog) {
            Remove-Item $ant -Recurse -Force -ErrorAction SilentlyContinue
            Mueve $prog $ant
        }
        try { Mueve "$tmp\programa" $prog } catch { if (Test-Path $ant) { Mueve $ant $prog }; throw }
    } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
    $var = Join-Path $casa 'config\lalo-widgets\variante'
    if (-not (Test-Path $var)) {
        New-Item -ItemType Directory -Force (Split-Path $var) | Out-Null
        $modo = if (Pregunta '¿Modo optimizado, para equipos modestos como la ASUS? (No = normal)') { 'optimizado' } else { 'normal' }
        [IO.File]::WriteAllText($var, "$modo`n")
    }
    $ps = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"; $yo = "$prog\instalador.ps1"
    Acceso 'Widgets de Lalo' $pyw "-m nucleo.principal `"$prog\interfaz`" --config `"$casa`"" "$prog\icono.ico"
    Acceso 'Cerrar los widgets' $pyw '-m nucleo.principal --salir' "$prog\icono.ico"
    Acceso 'Quitar los widgets' $ps "-NoProfile -ExecutionPolicy Bypass -Command `"`$env:LALO_QUITAR=1; & '$yo'`"" "$prog\icono.ico"
    New-Item -Force $unKey | Out-Null
    foreach ($p in @{ DisplayName = 'Widgets de Lalo'; DisplayVersion = $VERSION; Publisher = 'Lalo'; DisplayIcon = "$prog\icono.ico"; InstallLocation = $dir
            UninstallString = "`"$ps`" -NoProfile -ExecutionPolicy Bypass -Command `"`$env:LALO_QUITAR=1; & '$yo'`"" }.GetEnumerator()) {
        Set-ItemProperty $unKey $p.Key $p.Value
    }
    Set-ItemProperty $unKey NoModify 1 -Type DWord; Set-ItemProperty $unKey NoRepair 1 -Type DWord
    if ($nuevo -and (Pregunta '¿Abrirlos solos al iniciar Windows?')) {
        Set-ItemProperty $runKey 'WidgetsDeLalo' "`"$pyw`" -m nucleo.principal `"$prog\interfaz`" --config `"$casa`""
    }
    Di "Listo (versión $VERSION). También quedó en el menú Inicio: «Widgets de Lalo»." Green
    Di 'Para salir y volver al Windows normal: «Cerrar los widgets» en el menú Inicio, o Win+Ctrl+Alt+Q.'
    if ($solo -notin 'instalar', 'actualizar') { Abre }
}

function Actualiza {
    $motivo = ''
    try { Instala } catch { $motivo = "$_" }
    if ($motivo) {                 # Instala deja puesto lo anterior si algo falla
        if (-not (Mios)) { Abre }
        Resultado $false "No se pudo actualizar: $motivo Sigues en la versión que tenías."
        return
    }
    Resultado $true ''             # antes de abrir: la interfaz lo lee al arrancar
    Abre
    if (Sana) { return }
    Cierra
    if (Regresa) { Resultado $false 'La versión nueva no abrió bien. Se regresó sola a la anterior.' }
    else { Resultado $false 'La versión nueva no abrió bien.' }
    Abre
}

function Diagnostica {
    $r = Join-Path $casa 'registro.txt'
    $v = (Get-CimInstance Win32_VideoController | ForEach-Object { "$($_.Name) $($_.DriverVersion)" }) -join ' | '
    $t = "Widgets de Lalo $VERSION`nWindows $([Environment]::OSVersion.Version)`nVideo: $v`nProcesos: $(@(Mios).Count)`n"
    if (Test-Path $r) { $t += (Get-Content $r -Encoding UTF8 | Select-Object -First 60 | Out-String) + "…`n" + (Get-Content $r -Encoding UTF8 -Tail 60 | Out-String) } else { $t += 'No hay registro: nunca llegó a abrir.' }
    $t = $t.Replace($env:USERPROFILE, '~').Replace($env:USERPROFILE.Replace('\', '/'), '~')
    Set-Clipboard $t
    Di 'Copiado: pégalo en el chat (Ctrl+V).' Green
}

function Quita {
    if (-not (Test-Path $prog)) { Di 'No está instalado.'; return }
    if (-not $solo -and -not (Pregunta '¿Quitar los widgets y dejar Windows como estaba?')) { return }
    Cierra; Restaura
    Remove-ItemProperty $runKey 'WidgetsDeLalo' -ErrorAction SilentlyContinue
    Remove-Item $unKey -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item $menu -Recurse -Force -ErrorAction SilentlyContinue
    Set-Location $env:TEMP
    foreach ($d in $prog, $ant, $pydir, (Join-Path $dir 'fuentes')) { Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue }
    if (Pregunta '¿Borrar también tus ajustes, notas y la mascota guardada?') { Remove-Item $dir -Recurse -Force } else { Di "Tus ajustes siguen en $casa" }
    Di 'Quitado.' Green
}

Write-Host ''
Write-Host "  Widgets de Lalo para Windows  $VERSION" -ForegroundColor Magenta
try {
    if ($solo -eq 'instalar') { Instala }
    elseif ($solo -eq 'actualizar') { Actualiza }
    elseif ($solo -eq 'volver') {
        Cierra
        if (Regresa) { Resultado $false 'Regresaste a la versión anterior.' } else { Resultado $false 'No hay una versión anterior guardada.' }
        Abre
    }
    elseif ($solo -eq 'quitar') { Quita }
    elseif ($solo -eq 'restaurar') { Cierra; Restaura }
    elseif ($env:LALO_QUITAR) { Quita; Read-Host '  Enter para cerrar' | Out-Null }
    else {
        Write-Host ''
        Write-Host "  1  Instalar o actualizar`n  2  Quitar (deja Windows como estaba)`n  3  Solo cerrar y devolver la barra de Windows`n  4  Diagnóstico (copia el registro para mandárselo a Claude)`n  0  Salir`n"
        switch (Read-Host '  Opción') { '1' { Instala } '2' { Quita } '3' { Cierra; Restaura } '4' { Diagnostica } default { Di 'No se cambió nada.' } }
    }
} catch { Write-Host "  Error: $_" -ForegroundColor Red; if ($solo) { exit 1 } }
}
