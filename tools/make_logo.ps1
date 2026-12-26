# Draws docs\logo.png: a game screen at dusk, its colours spilling onto the LED beam underneath.
Add-Type -A System.Drawing
$root = Split-Path $PSScriptRoot -Parent
New-Item -ItemType Directory -Force (Join-Path $root 'docs') | Out-Null
$S = 1024
$bmp = New-Object Drawing.Bitmap $S, $S
$g = [Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'

function C($a, $r, $gr, $b) { [Drawing.Color]::FromArgb($a, $r, $gr, $b) }
function Round($x, $y, $w, $h, $r) {
    $p = New-Object Drawing.Drawing2D.GraphicsPath
    $d = 2 * $r
    $p.AddArc($x, $y, $d, $d, 180, 90); $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90); $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $p.CloseFigure(); $p
}
function Glow($cx, $cy, $rx, $ry, $color, $alpha) {
    $p = New-Object Drawing.Drawing2D.GraphicsPath
    $p.AddEllipse([single]($cx - $rx), [single]($cy - $ry), [single](2 * $rx), [single](2 * $ry))
    $b = New-Object Drawing.Drawing2D.PathGradientBrush $p
    $b.CenterColor = C $alpha $color[0] $color[1] $color[2]
    $b.SurroundColors = [Drawing.Color[]]@((C 0 $color[0] $color[1] $color[2]))
    $g.FillPath($b, $p); $b.Dispose(); $p.Dispose()
}

# background
$tile = Round 0 0 $S $S 180
$g.SetClip($tile)
$bg = New-Object Drawing.Drawing2D.LinearGradientBrush (New-Object Drawing.Point 0, 0), (New-Object Drawing.Point 0, $S), (C 255 14 16 38), (C 255 4 5 14)
$g.FillRectangle($bg, 0, 0, $S, $S)

# the colours that run along the beam, left to right
$stops = @(@(0, 214, 255), @(40, 130, 255), @(150, 70, 255), @(255, 60, 170), @(255, 120, 50), @(255, 205, 60))
function Along($t) {
    $f = $t * ($stops.Count - 1); $i = [Math]::Min([int][Math]::Floor($f), $stops.Count - 2); $k = $f - $i
    @(0..2 | ForEach-Object { [int]($stops[$i][$_] * (1 - $k) + $stops[$i + 1][$_] * $k) })
}
$n = 13
for ($i = 0; $i -lt $n; $i++) {
    $c = Along ($i / ($n - 1))
    Glow (110 + $i * 67) 690 150 210 $c 85
}
Glow 512 350 520 340 @(90, 80, 220) 60

# the screen
$sx = 152; $sy = 120; $sw = 720; $sh = 440
$screen = Round $sx $sy $sw $sh 40
$g.SetClip($screen)
$sky = New-Object Drawing.Drawing2D.LinearGradientBrush (New-Object Drawing.Point 0, $sy), (New-Object Drawing.Point 0, ($sy + $sh)), (C 255 40 30 110), (C 255 255 140 70)
$blend = New-Object Drawing.Drawing2D.ColorBlend 4
$blend.Colors = [Drawing.Color[]]@((C 255 22 22 78), (C 255 96 50 160), (C 255 236 86 140), (C 255 255 176 80))
$blend.Positions = [single[]]@(0, 0.38, 0.68, 1)
$sky.InterpolationColors = $blend
$g.FillRectangle($sky, $sx, $sy, $sw, $sh)
$rnd = New-Object Random 7
$star = New-Object Drawing.SolidBrush (C 220 255 255 255)
for ($i = 0; $i -lt 55; $i++) { $r = 1.5 + $rnd.NextDouble() * 3; $g.FillEllipse($star, [single]($sx + $rnd.Next($sw)), [single]($sy + $rnd.Next(170)), [single]$r, [single]$r) }
Glow 512 420 190 190 @(255, 236, 160) 230
$g.FillEllipse((New-Object Drawing.SolidBrush (C 255 255 232 170)), 452, 350, 120, 120)
function Ridge($pts, $color) {
    $list = New-Object 'Collections.Generic.List[Drawing.PointF]'
    foreach ($p in $pts) { $list.Add((New-Object Drawing.PointF ([single]$p[0]), ([single]$p[1]))) }
    $g.FillPolygon((New-Object Drawing.SolidBrush $color), $list.ToArray())
}
Ridge @(@(152, 470), @(250, 350), @(300, 400), @(370, 290), @(470, 450), @(560, 440), @(660, 300), @(720, 380), @(780, 330), @(872, 430), @(872, 560), @(152, 560)) (C 255 74 40 112)
Ridge @(@(152, 500), @(230, 440), @(330, 505), @(420, 470), @(512, 515), @(610, 480), @(700, 510), @(800, 430), @(872, 490), @(872, 560), @(152, 560)) (C 255 28 18 56)
# a tower on the right hill
$dark = New-Object Drawing.SolidBrush (C 255 28 18 56)
$g.FillRectangle($dark, 786, 340, 34, 130)
Ridge @(@(774, 346), @(803, 288), @(832, 346)) (C 255 28 18 56)
$g.FillRectangle((New-Object Drawing.SolidBrush (C 255 255 205 90)), 797, 366, 12, 22)
$g.SetClip($tile)
$rim = New-Object Drawing.Pen (C 255 200 210 255), 9
$g.DrawPath($rim, $screen)

# the beam and its lights
$beam = Round 60 640 904 56 28
$g.FillPath((New-Object Drawing.SolidBrush (C 255 30 32 50)), $beam)
$g.DrawPath((New-Object Drawing.Pen (C 255 90 96 130), 4), $beam)
for ($i = 0; $i -lt $n; $i++) {
    $c = Along ($i / ($n - 1)); $x = 110 + $i * 67
    Glow $x 668 58 58 $c 210
    $g.FillEllipse((New-Object Drawing.SolidBrush (C 255 $c[0] $c[1] $c[2])), [single]($x - 19), 649, 38, 38)
    $g.FillEllipse((New-Object Drawing.SolidBrush (C 235 255 255 255)), [single]($x - 8), 660, 16, 16)
}

# the name
$fmt = New-Object Drawing.StringFormat; $fmt.Alignment = 'Center'; $fmt.LineAlignment = 'Center'
$family = New-Object Drawing.FontFamily 'Georgia'
function Word($text, $size, $y, $top, $bottom) {
    $p = New-Object Drawing.Drawing2D.GraphicsPath
    $p.AddString($text, $family, 1, [single]$size, (New-Object Drawing.PointF 512, ([single]$y)), $fmt)
    foreach ($w in 30, 18) { $pen = New-Object Drawing.Pen (C 70 150 90 255), $w; $pen.LineJoin = 'Round'; $g.DrawPath($pen, $p) }
    $edge = New-Object Drawing.Pen (C 255 10 8 26), 10; $edge.LineJoin = 'Round'; $g.DrawPath($edge, $p)
    $fill = New-Object Drawing.Drawing2D.LinearGradientBrush (New-Object Drawing.PointF 0, ([single]($y - $size / 2))), (New-Object Drawing.PointF 0, ([single]($y + $size / 2))), $top, $bottom
    $g.FillPath($fill, $p)
}
Word 'AZEROTH' 100 785 (C 255 255 255 255) (C 255 190 200 245)
Word 'AGLOW' 158 910 (C 255 255 236 150) (C 255 255 120 70)

$g.Dispose()
$out = New-Object Drawing.Bitmap 512, 512
$o = [Drawing.Graphics]::FromImage($out)
$o.InterpolationMode = 'HighQualityBicubic'; $o.PixelOffsetMode = 'HighQuality'
$o.DrawImage($bmp, 0, 0, 512, 512)
$o.Dispose()
$out.Save((Join-Path $root 'docs\logo.png'), [Drawing.Imaging.ImageFormat]::Png)
"made docs\logo.png"
