param(
    [switch]$TestTelegram,
    [switch]$ResetHistory
)

$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$configPath = Join-Path $scriptDir "config.json"
$historyPath = Join-Path $scriptDir "history.json"
$jsonPath = Join-Path $scriptDir "conciertos_detectados.json"
$jsPath = Join-Path $scriptDir "data.js"

# -----------------------------------------------------------------------------
# CARGAR CONFIGURACIÓN
# -----------------------------------------------------------------------------
$config = $null
if (Test-Path $configPath) {
    try {
        $config = Get-Content $configPath -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch {
        Write-Host "Advertencia: Error leyendo config.json." -ForegroundColor Yellow
    }
}

# Función para enviar mensajes a Telegram
function Send-TelegramAlert {
    param(
        [string]$Message,
        [string]$BotToken,
        [string]$ChatId
    )
    if (-not $BotToken -or -not $ChatId -or $BotToken -match "PEGA_AQUI") {
        Write-Host "  [Telegram] Token o ChatId no configurados en config.json." -ForegroundColor DarkYellow
        return $false
    }
    try {
        $tgUrl = "https://api.telegram.org/bot$BotToken/sendMessage"
        $body = @{
            chat_id = $ChatId
            text = $Message
            parse_mode = "HTML"
            disable_web_page_preview = $false
        } | ConvertTo-Json -Compress

        $tgRes = Invoke-RestMethod -Uri $tgUrl -Method Post -Body $body -ContentType "application/json; charset=utf-8" -TimeoutSec 10
        if ($tgRes.ok) {
            return $true
        } else {
            Write-Host "  [Telegram Error] $($tgRes.description)" -ForegroundColor Red
            return $false
        }
    } catch {
        Write-Host "  [Telegram Error] $_" -ForegroundColor Red
        return $false
    }
}

# Modo de prueba de Telegram
if ($TestTelegram) {
    Write-Host "`n--- MODO DE PRUEBA DE TELEGRAM ---" -ForegroundColor Cyan
    if (-not $config.telegram.enabled) {
        Write-Host "Nota: telegram.enabled está en 'false' en config.json, pero enviaremos la prueba de todos modos." -ForegroundColor Yellow
    }
    $testMsg = @"
🎟️ <b>LiveRadar Colombia - Prueba de Conexión</b>

¡Tu bot de Telegram está configurado correctamente!
A partir de ahora recibirás alertas instantáneas cuando se detecte un nuevo concierto o preventa en <b>Bogotá</b> o <b>Medellín</b>.
"@
    $sent = Send-TelegramAlert -Message $testMsg -BotToken $config.telegram.bot_token -ChatId $config.telegram.chat_id
    if ($sent) {
        Write-Host "¡Mensaje de prueba enviado exitosamente a tu Telegram!" -ForegroundColor Green
    } else {
        Write-Host "No se pudo enviar el mensaje. Revisa tu bot_token y chat_id en config.json." -ForegroundColor Red
    }
    return
}

# -----------------------------------------------------------------------------
# CARGAR HISTORIAL DE CONCIERTOS CONOCIDOS
# -----------------------------------------------------------------------------
$history = @{}
$isFirstRun = -not (Test-Path $historyPath)

if ($ResetHistory) {
    Write-Host "[Aviso] Reiniciando historial por solicitud..." -ForegroundColor Yellow
    $isFirstRun = $true
} elseif (-not $isFirstRun) {
    try {
        $rawHistory = Get-Content $historyPath -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($item in $rawHistory) {
            $history[$item.Id] = $item
        }
    } catch {
        Write-Host "Advertencia al leer history.json, reconstruyendo..." -ForegroundColor Yellow
        $isFirstRun = $true
    }
}

# Función para generar ID único por evento
function Get-EventId([string]$title, [string]$city, [string]$source) {
    $clean = "$source-$city-$title".ToLower() -replace '[^a-z0-9]', ''
    $md5 = [System.Security.Cryptography.MD5]::Create()
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($clean)
    $hash = [System.BitConverter]::ToString($md5.ComputeHash($bytes)) -replace '-', ''
    return $hash.Substring(0, 16)
}

$headers = @{
    "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

$allEvents = [System.Collections.Generic.List[PSCustomObject]]::new()
$newEventsFound = [System.Collections.Generic.List[PSCustomObject]]::new()
$nowIso = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "  RASTREADOR DE CONCIERTOS: BOGOTÁ Y MEDELLÍN" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan

# -----------------------------------------------------------------------------
# 1. TU BOLETA
# -----------------------------------------------------------------------------
Write-Host "`n[1/3] Consultando TuBoleta.com..." -ForegroundColor Yellow

$tuBoletaCities = @(
    @{ Name = "Medellín"; Id = "12030" },
    @{ Name = "Bogotá"; Id = "12012" }
)

foreach ($city in $tuBoletaCities) {
    try {
        $url = "https://www.tuboleta.com/es/resultados-de-busqueda?ciudades=$($city.Id)&categorias=26838"
        $res = Invoke-WebRequest -Uri $url -Headers $headers -Method Get -TimeoutSec 15
        
        $pattern = '(?s)<a class="content-link-container[^"]*" href="(?<url>[^"]+)".*?<div class="fs-8 fs-md-7 text-uppercase fw-bold mb-1">\s*<span>\s*(?<title>[^<]+?)\s*</span>.*?<div class="fs-8 fs-md-7 text-grey">\s*<span>\s*(?<venue>[^<]+?)\s*</span>'
        $matches = [regex]::Matches($res.Content, $pattern)
        
        $count = 0
        foreach ($m in $matches) {
            $title = [System.Net.WebUtility]::HtmlDecode($m.Groups['title'].Value.Trim())
            $venue = [System.Net.WebUtility]::HtmlDecode($m.Groups['venue'].Value.Trim())
            $eventUrl = "https://www.tuboleta.com" + $m.Groups['url'].Value.Trim()
            
            $blockStart = $m.Index
            $blockEnd = [Math]::Min($res.Content.Length, $blockStart + 1200)
            $blockSnippet = $res.Content.Substring($blockStart, $blockEnd - $blockStart)
            $dateMatch = [regex]::Match($blockSnippet, '<span class="fs-7 fw-bold d-block d-md-none">(?<date>[^<]+)</span>')
            $dateStr = if ($dateMatch.Success) { $dateMatch.Groups['date'].Value.Trim() } else { "Consultar fecha" }

            $id = Get-EventId $title $city.Name "TuBoleta"
            $evObj = [PSCustomObject]@{
                Id        = $id
                Title     = $title
                City      = $city.Name
                Venue     = if ($venue) { $venue } else { "Por definir" }
                Date      = $dateStr
                Source    = "TuBoleta"
                Url       = $eventUrl
                FirstSeen = if ($history.ContainsKey($id)) { $history[$id].FirstSeen } else { $nowIso }
            }
            $allEvents.Add($evObj)

            if (-not $isFirstRun -and -not $history.ContainsKey($id)) {
                $newEventsFound.Add($evObj)
            }
            $count++
        }
        Write-Host "  -> $($city.Name): $count conciertos encontrados." -ForegroundColor Green
    } catch {
        Write-Host "  -> Error consultando $($city.Name) en TuBoleta: $_" -ForegroundColor Red
    }
}

# -----------------------------------------------------------------------------
# 2. TICKETMASTER COLOMBIA
# -----------------------------------------------------------------------------
Write-Host "`n[2/3] Consultando Ticketmaster Colombia (ticketmaster.co)..." -ForegroundColor Yellow
try {
    $urlTM = "https://www.ticketmaster.co/page/CONCIERTOS"
    $resTM = Invoke-WebRequest -Uri $urlTM -Headers $headers -Method Get -TimeoutSec 15
    
    $patternTM = '(?s)<div role="listitem" class="grid_element">\s*<a href=[''"](?<url>[^''"]+)[''"][^>]*>.*?<h3 class="item_title">(?<title>[^<]+)</h3>\s*<strong>(?<date>[^<]+)</strong>\s*<span>(?<city>[^<]+)</span>'
    $matchesTM = [regex]::Matches($resTM.Content, $patternTM)
    
    $tmCount = 0
    foreach ($m in $matchesTM) {
        $rawCity = [System.Net.WebUtility]::HtmlDecode($m.Groups['city'].Value.Trim())
        $title = [System.Net.WebUtility]::HtmlDecode($m.Groups['title'].Value.Trim())
        $dateInfo = [System.Net.WebUtility]::HtmlDecode($m.Groups['date'].Value.Trim())
        $rawUrl = $m.Groups['url'].Value.Replace('../', '').Trim()
        $eventUrl = "https://www.ticketmaster.co/" + $rawUrl

        $normalizedCity = $null
        if ($rawCity -match "Bogot|Cota|Chía") {
            $normalizedCity = "Bogotá"
        } elseif ($rawCity -match "Medell|Envigado|Poblado") {
            $normalizedCity = "Medellín"
        }

        if ($normalizedCity) {
            $id = Get-EventId $title $normalizedCity "Ticketmaster"
            $evObj = [PSCustomObject]@{
                Id        = $id
                Title     = $title
                City      = $normalizedCity
                Venue     = "Ver en boletería ($rawCity)"
                Date      = $dateInfo
                Source    = "Ticketmaster"
                Url       = $eventUrl
                FirstSeen = if ($history.ContainsKey($id)) { $history[$id].FirstSeen } else { $nowIso }
            }
            $allEvents.Add($evObj)

            if (-not $isFirstRun -and -not $history.ContainsKey($id)) {
                $newEventsFound.Add($evObj)
            }
            $tmCount++
        }
    }
    Write-Host "  -> Conciertos en Bogotá / Medellín: $tmCount encontrados." -ForegroundColor Green
} catch {
    Write-Host "  -> Error en Ticketmaster: $_" -ForegroundColor Red
}

# -----------------------------------------------------------------------------
# 3. LA TIQUETERA
# -----------------------------------------------------------------------------
Write-Host "`n[3/3] Consultando La Tiquetera (latiquetera.com)..." -ForegroundColor Yellow

$tiqCities = @(
    @{ Query = "medellin"; Name = "Medellín" },
    @{ Query = "bogota"; Name = "Bogotá" }
)

foreach ($tc in $tiqCities) {
    try {
        $urlTiq = "https://latiquetera.com/events/search?city=$($tc.Query)&category=1"
        $resTiq = Invoke-WebRequest -Uri $urlTiq -Headers $headers -Method Get -TimeoutSec 15
        
        $patternTiq = '(?s)<div class="item-box[^"]*event[^"]*"[^>]*>.*?<h3[^>]*item-box-content-title">(?<title>[^<]+)</h3>\s*<div class="item-box-content-subtitle">(?<date>[^<]+)</div>.*?<a href="(?<url>[^"]+)" class="item-box-bottom-action"'
        $matchesTiq = [regex]::Matches($resTiq.Content, $patternTiq)
        
        $count = 0
        foreach ($m in $matchesTiq) {
            $title = [System.Net.WebUtility]::HtmlDecode($m.Groups['title'].Value.Trim())
            $date = [System.Net.WebUtility]::HtmlDecode($m.Groups['date'].Value.Trim())
            $rawUrl = $m.Groups['url'].Value.Trim()
            $eventUrl = if ($rawUrl.StartsWith("http")) { $rawUrl } else { "https://latiquetera.com" + $rawUrl }

            $id = Get-EventId $title $tc.Name "La Tiquetera"
            $evObj = [PSCustomObject]@{
                Id        = $id
                Title     = $title
                City      = $tc.Name
                Venue     = "La Tiquetera"
                Date      = $date
                Source    = "La Tiquetera"
                Url       = $eventUrl
                FirstSeen = if ($history.ContainsKey($id)) { $history[$id].FirstSeen } else { $nowIso }
            }
            $allEvents.Add($evObj)

            if (-not $isFirstRun -and -not $history.ContainsKey($id)) {
                $newEventsFound.Add($evObj)
            }
            $count++
        }
        Write-Host "  -> $($tc.Name): $count conciertos encontrados." -ForegroundColor Green
    } catch {
        Write-Host "  -> Error en La Tiquetera para $($tc.Name): $_" -ForegroundColor Red
    }
}

# -----------------------------------------------------------------------------
# GESTIÓN DE ALERTAS Y NOVEDADES
# -----------------------------------------------------------------------------
Write-Host "`n------------------------------------------------------" -ForegroundColor DarkGray
if ($isFirstRun) {
    Write-Host "ℹ️  PRIMERA EJECUCIÓN: Se inicializó el historial con $($allEvents.Count) conciertos existentes." -ForegroundColor Cyan
    Write-Host "    (No se envían alertas de Telegram para no saturar tu bandeja inicial)." -ForegroundColor DarkGray
} else {
    if ($newEventsFound.Count -gt 0) {
        Write-Host "🚨 ¡SE DETECTARON $($newEventsFound.Count) NUEVOS CONCIERTOS! 🚨" -ForegroundColor Green
        foreach ($ne in $newEventsFound) {
            Write-Host "  * [NUEVO] $($ne.Title) en $($ne.City) ($($ne.Source))" -ForegroundColor Yellow
            
            # Si Telegram está habilitado, enviar mensaje individual o consolidado
            if ($config -and $config.telegram.enabled) {
                $msg = @"
🚨 <b>¡NUEVO CONCIERTO DETECTADO!</b>

🎤 <b>Artista / Evento:</b> $($ne.Title)
📍 <b>Ciudad:</b> $($ne.City)
🏟️ <b>Lugar:</b> $($ne.Venue)
🗓️ <b>Fecha:</b> $($ne.Date)
🎫 <b>Boletería:</b> $($ne.Source)

🔗 <a href="$($ne.Url)">Ver entradas en $($ne.Source)</a>
"@
                Send-TelegramAlert -Message $msg -BotToken $config.telegram.bot_token -ChatId $config.telegram.chat_id | Out-Null
                Start-Sleep -Milliseconds 600
            }
        }
        if (-not $config.telegram.enabled) {
            Write-Host "  (Configura tu bot de Telegram en config.json para recibir estas alertas en tu celular)." -ForegroundColor DarkGray
        }
    } else {
        Write-Host "✅ No hay conciertos nuevos desde la última revisión. Todo al día." -ForegroundColor Green
    }
}

# -----------------------------------------------------------------------------
# ACTUALIZAR ARCHIVOS DE BASE DE DATOS Y VISUALIZADOR
# -----------------------------------------------------------------------------
# Actualizar history.json
$allEvents | ConvertTo-Json -Depth 3 | Set-Content -Path $historyPath -Encoding UTF8

# Guardar conciertos_detectados.json y data.js para la web
$jsonContent = $allEvents | ConvertTo-Json -Depth 3
$jsonContent | Set-Content -Path $jsonPath -Encoding UTF8
"window.CONCERT_DATA = $jsonContent;" | Set-Content -Path $jsPath -Encoding UTF8

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host " TOTAL DE CONCIERTOS IDENTIFICADOS: $($allEvents.Count)" -ForegroundColor Green
Write-Host " Dashboard Web: $scriptDir\index.html" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
