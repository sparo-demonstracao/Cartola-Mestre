# Detecta automaticamente a pasta do projeto (a pasta onde este script está).
$ProjectDir = $PSScriptRoot
$IcoPath = "$ProjectDir\cartola_mestre.ico"

# Gera icone de bola de futebol a partir do emoji
Add-Type -AssemblyName System.Drawing

$size = 64
$bitmap = New-Object System.Drawing.Bitmap($size, $size)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$graphics.Clear([System.Drawing.Color]::Transparent)

$font = New-Object System.Drawing.Font("Segoe UI Emoji", 46, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center
$sf.LineAlignment = [System.Drawing.StringAlignment]::Center
$rect = New-Object System.Drawing.RectangleF(0, 0, $size, $size)
$graphics.DrawString([char]::ConvertFromUtf32(0x26BD), $font, [System.Drawing.Brushes]::Black, $rect, $sf)
$graphics.Dispose()

# Salva PNG em memoria e empacota como ICO
$ms = New-Object System.IO.MemoryStream
$bitmap.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
$pngBytes = $ms.ToArray()
$ms.Dispose()
$bitmap.Dispose()

$icoStream = New-Object System.IO.FileStream($IcoPath, [System.IO.FileMode]::Create)
$writer = New-Object System.IO.BinaryWriter($icoStream)
$writer.Write([uint16]0)                      # Reserved
$writer.Write([uint16]1)                      # Type: ICO
$writer.Write([uint16]1)                      # Numero de imagens
$writer.Write([byte]$size)                    # Largura
$writer.Write([byte]$size)                    # Altura
$writer.Write([byte]0)                        # Cores (0 = 256+)
$writer.Write([byte]0)                        # Reserved
$writer.Write([uint16]1)                      # Planes
$writer.Write([uint16]32)                     # Bits por pixel
$writer.Write([uint32]$pngBytes.Length)       # Tamanho da imagem
$writer.Write([uint32]22)                     # Offset da imagem (6 header + 16 entry)
$writer.Write($pngBytes)
$writer.Dispose()
$icoStream.Dispose()

Write-Host "Icone criado em: $IcoPath"

# Cria o atalho no desktop com o icone
$WshShell = New-Object -ComObject WScript.Shell
$Desktop = [Environment]::GetFolderPath('Desktop')
$Shortcut = $WshShell.CreateShortcut("$Desktop\Cartola Mestre.lnk")
$Shortcut.TargetPath = "wscript.exe"
$Shortcut.Arguments = "`"$ProjectDir\Iniciar Cartola Mestre.vbs`""
$Shortcut.WorkingDirectory = $ProjectDir
$Shortcut.Description = "Iniciar Cartola Mestre"
$Shortcut.IconLocation = "$IcoPath,0"
$Shortcut.Save()

Write-Host "Atalho criado em: $Desktop\Cartola Mestre.lnk"
