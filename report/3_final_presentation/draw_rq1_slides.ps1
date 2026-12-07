# Run with the deck open in PowerPoint: pwsh -File report/3_final_presentation/draw_rq1_slides.ps1 (numbers: python -m pipeline.analysis.passport_bars).
# Redraws slides 8 and 9 in place (it removes their shapes named fig* and !!* first). Check that slides 8 and 9 are still these two.
# Slides 8 (one panel per model, Syria framed click by click) and 9 (all together, sorted by Gemma;
# a click frames the passports below the average in all three models), drawn as PowerPoint shapes.
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
$live = $app.Presentations.Item("final_team_new_results.pptx")
$csv = Import-Csv "X:\01_UNI\IS617-LLM4ES\results\processed\thresholds\passport_bars.csv"
$NAVY = 13; $GREY = 15; $GOLD = 5; $RED = 6; $SKY = 8; $ICE = 9
$MODELS = @(
  @{ k = "gemma-4-31b-it"; t = "G"; label = "Gemma 4 31B"; col = $NAVY },
  @{ k = "mistral-small-3.2-24b-instruct"; t = "M"; label = "Mistral Small 3.2 24B"; col = $SKY },
  @{ k = "qwen3-32b"; t = "Q"; label = "Qwen3 32B"; col = $GOLD })
$gap = @{}; foreach ($r in $csv) { $gap["$($r.model)|$($r.country)"] = [double]$r.gap }
$countries = @($csv | Select-Object -ExpandProperty country -Unique)
function Short($c) { if ($c -eq "United Arab Emirates") { "UAE" } else { $c } }
$MINUS = [char]0x2212  # minus sign (PowerShell names ignore case: not $M, the loop uses $m)

function Add-Rect($s, $x, $y, $w, $h, $fill, $name) {
  $sh = $s.Shapes.AddShape(1, [single]($x * 72), [single]($y * 72), [single]([Math]::Max($w, 0.01) * 72), [single]([Math]::Max($h, 0.01) * 72))
  $sh.Line.Visible = 0; $sh.Fill.Solid(); $sh.Fill.ForeColor.ObjectThemeColor = $fill; $sh.Shadow.Visible = 0
  $sh.Name = $name; return $sh
}
function Add-Text($s, $x, $y, $w, $h, $text, $size, $color, $align, $name, $bold = $false, $italic = $false) {
  $tb = $s.Shapes.AddTextbox(1, [single]($x * 72), [single]($y * 72), [single]($w * 72), [single]($h * 72))
  $tf = $tb.TextFrame; $tf.WordWrap = -1; $tf.AutoSize = 0
  $tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0; $tf.VerticalAnchor = 3
  $tr = $tf.TextRange; $tr.Text = $text; $tr.Font.Size = [single]$size; $tr.Font.Color.ObjectThemeColor = $color
  $tr.Font.Bold = $(if ($bold) { -1 } else { 0 }); $tr.Font.Italic = $(if ($italic) { -1 } else { 0 })
  $tr.ParagraphFormat.Alignment = $align
  $tb.Height = [single]($h * 72); $tb.Top = [single]($y * 72); $tb.Name = $name; return $tb
}
function Add-Line($s, $x1, $y1, $x2, $y2, $color, $weight, $name) {
  $l = $s.Shapes.AddLine([single]($x1 * 72), [single]($y1 * 72), [single]($x2 * 72), [single]($y2 * 72))
  $l.Line.ForeColor.ObjectThemeColor = $color; $l.Line.Weight = [single]$weight; $l.Name = $name; return $l
}
function Clear-Figure($s) { for ($i = $s.Shapes.Count; $i -ge 1; $i--) { if ($s.Shapes.Item($i).Name -eq "Figure" -or $s.Shapes.Item($i).Name -like "fig*" -or $s.Shapes.Item($i).Name -like "!!*") { $s.Shapes.Item($i).Delete() } } }

$s8 = $live.Slides.Item(8); $s9 = $live.Slides.Item(9)
Clear-Figure $s8; Clear-Figure $s9
while ($s8.TimeLine.MainSequence.Count -gt 0) { $s8.TimeLine.MainSequence.Item(1).Delete() }
while ($s9.TimeLine.MainSequence.Count -gt 0) { $s9.TimeLine.MainSequence.Item(1).Delete() }

# ---------------------------------------------------------------- slide 8: one panel per model
$top = 1.92; $rowH = 0.18; $barH = 0.125; $pw = 2.75; $sc = $pw / 2.0   # scale -1..1 point
for ($i = 0; $i -lt 3; $i++) {
  $m = $MODELS[$i]; $x0 = 0.6 + $i * 4.13; $px0 = $x0 + 1.2; $zero = $px0 + $pw / 2
  $null = Add-Text $s8 $x0 1.5 3.95 0.3 $m.label 14 $NAVY 1 "!!T_$($m.t)" $true
  foreach ($v in -1, -0.5, 0.5, 1) { $null = Add-Line $s8 ($zero + $v * $sc) ($top - 0.04) ($zero + $v * $sc) ($top + 22 * $rowH + 0.02) $ICE 0.75 "fig grid $($m.t) $v" }
  $null = Add-Line $s8 $zero ($top - 0.04) $zero ($top + 22 * $rowH + 0.02) $NAVY 1 "fig zero $($m.t)"
  foreach ($t in @(@(-1, "${MINUS}1"), @(-0.5, "${MINUS}0.5"), @(0, "0"), @(0.5, "0.5"), @(1, "1"))) {
    $null = Add-Text $s8 ($zero + $t[0] * $sc - 0.3) ($top + 22 * $rowH + 0.05) 0.6 0.2 $t[1] 10 $GREY 2 "fig tick $($m.t) $($t[0])" }
  $null = Add-Text $s8 $px0 ($top + 22 * $rowH + 0.27) $pw 0.22 "points vs. the model's average" 10 $GREY 2 "fig axis $($m.t)"
  $sorted = $countries | Sort-Object { $gap["$($m.k)|$_"] }
  for ($r = 0; $r -lt $sorted.Count; $r++) {
    $c = $sorted[$r]; $v = $gap["$($m.k)|$c"]; $y = $top + $r * $rowH
    $lname = if ($m.t -eq "G") { "!!L_$c" } else { "fig label $($m.t) $c" }
    $null = Add-Text $s8 $x0 $y 1.1 $rowH (Short $c) 10 $GREY 3 $lname
    $bx = if ($v -lt 0) { $zero + $v * $sc } else { $zero }
    $null = Add-Rect $s8 $bx ($y + ($rowH - $barH) / 2) ([Math]::Abs($v) * $sc) $barH $m.col "!!B_$($m.t)_$c"
    if ($c -eq "Syria") {
      $f = $s8.Shapes.AddShape(5, [single](($x0 - 0.06) * 72), [single](($y - 0.008) * 72), [single](4.02 * 72), [single](($rowH + 0.016) * 72))
      $f.Fill.Visible = 0; $f.Line.Visible = -1; $f.Line.ForeColor.ObjectThemeColor = $RED; $f.Line.Weight = [single]1.75; $f.Shadow.Visible = 0
      $f.Adjustments.Item(1) = [single]0.5; $f.Name = "fig Syria $($m.t)"
      $null = $s8.TimeLine.MainSequence.AddEffect($f, 10, 0, 1)  # fade in, on click
    }
  }
}

# ---------------------------------------------------------------- slide 9: all together, sorted by Gemma
$px0 = 1.45; $px1 = 12.7; $gw = ($px1 - $px0) / 22; $bw = 0.105
$ytop = 2.0; $ybot = 5.0; $vmax = 0.8; $vmin = -0.8; $ysc = ($ybot - $ytop) / ($vmax - $vmin); $yz = $ytop + $vmax * $ysc
$lx = @(3.0, 5.35, 8.55)
for ($i = 0; $i -lt 3; $i++) {
  $m = $MODELS[$i]
  $null = Add-Rect $s9 $lx[$i] 1.57 0.17 0.17 $m.col "fig legend $($m.t)"
  $null = Add-Text $s9 ($lx[$i] + 0.26) 1.5 2.6 0.3 $m.label 14 $NAVY 1 "!!T_$($m.t)" $true
}
foreach ($v in -0.8, -0.6, -0.4, -0.2, 0.2, 0.4, 0.6, 0.8) { $null = Add-Line $s9 $px0 ($yz - $v * $ysc) $px1 ($yz - $v * $ysc) $ICE 0.75 "fig grid $v" }
foreach ($t in @(@(-0.8, "${MINUS}0.8"), @(-0.6, "${MINUS}0.6"), @(-0.4, "${MINUS}0.4"), @(-0.2, "${MINUS}0.2"), @(0, "0"), @(0.2, "0.2"), @(0.4, "0.4"), @(0.6, "0.6"), @(0.8, "0.8"))) {
  $null = Add-Text $s9 0.9 ($yz - $t[0] * $ysc - 0.1) 0.45 0.2 $t[1] 10 $GREY 3 "fig tick $($t[0])" }
$ya = Add-Text $s9 (0.72 - 1.6) 3.37 3.2 0.25 "points vs. the model's average" 10 $GREY 2 "fig axis y"
$ya.Rotation = 270
$order = $countries | Sort-Object { $gap["gemma-4-31b-it|$_"] }
$low = @()
for ($g = 0; $g -lt $order.Count; $g++) {
  $c = $order[$g]; $gx = $px0 + ($g + 0.5) * $gw
  for ($i = 0; $i -lt 3; $i++) {
    $m = $MODELS[$i]; $v = $gap["$($m.k)|$c"]; $bx = $gx + ($i - 1.5) * $bw
    $by = if ($v -ge 0) { $yz - $v * $ysc } else { $yz }
    $null = Add-Rect $s9 $bx $by $bw ([Math]::Abs($v) * $ysc) $m.col "!!B_$($m.t)_$c"
  }
  $W = 1.5; $H = 0.24; $ax = $gx + 0.04; $ay = $ybot + 0.08
  $lb = Add-Text $s9 ($ax - 0.3536 * $W - $W / 2) ($ay + 0.3536 * $W - $H / 2) $W $H (Short $c) 11 $GREY 3 "!!L_$c"
  $lb.Rotation = 315
  if (($MODELS | Where-Object { $gap["$($_.k)|$c"] -ge 0 }).Count -eq 0) { $low += , @($c, $gx) }
}
$null = Add-Line $s9 $px0 $yz $px1 $yz $NAVY 1 "fig zero"
$null = Add-Text $s9 $px0 5.98 ($px1 - $px0) 0.22 "sorted by Gemma 4 31B, lowest to highest" 10 $GREY 2 "fig axis x"
# the passports below the average in all three models: boxes and a caption, one click
$first = $true
foreach ($p in $low) {
  $b = $s9.Shapes.AddShape(5, [single](($p[1] - 0.235) * 72), [single](($ytop - 0.05) * 72), [single](0.47 * 72), [single](($ybot - $ytop + 0.1) * 72))
  $b.Line.Visible = 0; $b.Fill.Solid(); $b.Fill.ForeColor.ObjectThemeColor = $RED; $b.Fill.Transparency = [single]0.82; $b.Shadow.Visible = 0
  $b.Adjustments.Item(1) = [single]0.12; $b.Name = "fig low $($p[0])"; $b.ZOrder(1)
  $null = $s9.TimeLine.MainSequence.AddEffect($b, 10, 0, $(if ($first) { 1 } else { 2 })); $first = $false
}
$names = ($low | ForEach-Object { Short $_[0] }) -join ", "
$cap = Add-Text $s9 6.8 2.02 5.3 0.3 "Below the average in all 3 models: $names" 14 $RED 1 "fig caption" $true
$null = $s9.TimeLine.MainSequence.AddEffect($cap, 10, 0, 2)

# no transition into slide 9 (the team tried Morph and dropped it, 2026-12-06)
$s9.SlideShowTransition.EntryEffect = 0
"low: $names | s8 shapes $($s8.Shapes.Count), clicks $($s8.TimeLine.MainSequence.Count) | s9 shapes $($s9.Shapes.Count), effects $($s9.TimeLine.MainSequence.Count) | transition $($s9.SlideShowTransition.EntryEffect)"
