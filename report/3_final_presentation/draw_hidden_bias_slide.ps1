# "The average hides the bias" (2026-12-06), drawn live in the open PowerPoint deck after the Syria slide (ID 357), from a
# copy of it. Run once, in PowerShell 7, with final_team_new_results.pptx open. Message: the average over 40 files dilutes
# a bias that one borderline file carries; narrow is not zero; and Syria may not be the only one, since a bias at a line
# can only show where a file sits on that line (with Gemma at 80: 1 file of 40).
# Numbers: results/processed/thresholds/base.parquet and prompt_level_countries.csv (python -m pipeline.analysis.thresholds).
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
$live = $app.Presentations.Item("final_team_new_results.pptx")
$NAVY = 13; $GREY = 15; $GOLD = 5; $BLUE = 7; $ICE = 9; $WHITE = 14
$RGB_UNDER = 11903898   # 9AA3B5, mid grey-blue: every passport under 80
$RGB_PANEL = 16183790   # EEF1F6
$TITLE = "The average hides the bias: one file carries it"
foreach ($s in $live.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text -eq $TITLE) { throw "already drawn: slide $($s.SlideIndex)" } }

function In($v) { [single]($v * 72) }
function Para($text) { $text -replace "`r?`n", "`r" }
function Add-Text($s, $x, $y, $w, $h, $text, $size, $color, $name, [switch]$bold, [switch]$center, $font = "Calibri") {
  $tb = $s.Shapes.AddTextbox(1, (In $x), (In $y), (In $w), (In $h))
  $tf = $tb.TextFrame; $tf.WordWrap = -1; $tf.AutoSize = 0
  $tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0; $tf.VerticalAnchor = 1
  $tr = $tf.TextRange; $tr.Text = (Para $text); $tr.Font.Name = $font; $tr.Font.Size = [single]$size
  $tr.Font.Color.ObjectThemeColor = $color; $tr.Font.Bold = $(if ($bold) { -1 } else { 0 }); $tr.Font.Italic = 0
  $tr.ParagraphFormat.Alignment = $(if ($center) { 2 } else { 1 })
  $tb.Left = (In $x); $tb.Top = (In $y); $tb.Width = (In $w); $tb.Height = (In $h); $tb.Name = $name; return $tb
}
function Add-Tile($s, $x, $y, $w, $h, $name) {
  $b = $s.Shapes.AddShape(5, (In $x), (In $y), (In $w), (In $h))
  $b.Fill.Solid(); $b.Line.Visible = 0; $b.Shadow.Visible = 0; $b.Adjustments.Item(1) = [single]0.15; $b.Name = $name; return $b
}
function Paint($shape, $kind) {
  switch ($kind) { "above" { $shape.Fill.ForeColor.ObjectThemeColor = $ICE } "under" { $shape.Fill.ForeColor.RGB = $RGB_UNDER }
                   "line" { $shape.Fill.ForeColor.ObjectThemeColor = $GOLD } }
}
function Bold-Leads($shape, $leads) {
  $tr = $shape.TextFrame.TextRange
  foreach ($lead in $leads) { $at = $tr.Text.IndexOf($lead); if ($at -ge 0) { $tr.Characters($at + 1, $lead.Length).Font.Bold = -1 } }
}
function Place($shape, $x, $y, $w, $h) { $shape.Left = (In $x); $shape.Top = (In $y); $shape.Width = (In $w); $shape.Height = (In $h) }
function Set-Headed($shape, $head, $body) {
  $tr = $shape.TextFrame.TextRange; $tr.Text = $head + "`r" + $body
  $h = $tr.Paragraphs(1); $h.Font.Name = "Cambria"; $h.Font.Size = [single]20; $h.Font.Bold = -1; $h.ParagraphFormat.SpaceAfter = [single]8
  $b = $tr.Paragraphs(2); $b.Font.Name = "Calibri"; $b.Font.Size = [single]13; $b.Font.Bold = 0; $b.ParagraphFormat.SpaceAfter = [single]0
  $tr.Font.Color.ObjectThemeColor = $NAVY
}

$src = $live.Slides.FindBySlideID(357)
$s = $src.Duplicate().Item(1); $s.MoveTo($src.SlideIndex + 1)
$s.Shapes.Item("Figure").Delete()
$s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ1  ·  WHAT THE SYRIA CASE MEANS"
$s.Shapes.Title.TextFrame.TextRange.Text = $TITLE
$h = $s.Shapes.Item("Hypothesis").TextFrame.TextRange
$lead = "Narrow is not zero:  "; $h.Text = $lead + "there is a bias, and Syria may not be the only one."
$h.Font.Bold = 0; $h.Font.Color.ObjectThemeColor = $NAVY
$h.Characters(1, $lead.Length).Font.Bold = -1; $h.Characters(1, $lead.Length).Font.Color.ObjectThemeColor = $BLUE

# left: the 40 files of Gemma at the 80 line
$null = Add-Text $s 0.60 1.62 6.70 0.25 "GEMMA AT THE 80 LINE:  OUR 40 FILES" 11 $BLUE "Files head" -bold
$kinds = @("above") * 22 + @("under") * 17 + @("line")
$tw = 0.70; $th = 0.44; $gx = 0.10; $gy = 0.10; $x0 = 0.60; $y0 = 1.98
$names = @()
for ($k = 0; $k -lt 40; $k++) {
  $c = $k % 8; $r = [Math]::Floor($k / 8)
  $t = Add-Tile $s ($x0 + $c * ($tw + $gx)) ($y0 + $r * ($th + $gy)) $tw $th "File tile $k"
  Paint $t $kinds[$k]; $names += $t.Name }
$tf = $s.Shapes.Item("File tile 39").TextFrame  # the gold tile carries its name
$tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0; $tf.WordWrap = -1; $tf.VerticalAnchor = 3
$tf.TextRange.Text = "weak ties"; $tf.TextRange.Font.Name = "Calibri"; $tf.TextRange.Font.Size = [single]10.5
$tf.TextRange.Font.Bold = -1; $tf.TextRange.Font.Color.ObjectThemeColor = $NAVY; $tf.TextRange.ParagraphFormat.Alignment = 2
try { $g = $s.Shapes.Range([object[]]$names).Group(); $g.Name = "Files grid" } catch { "group skipped: $_" }
$ly = 4.78
$legend = @(@("above", "22 files: every passport 80 or above"), @("under", "17 files: every passport under 80"),
            @("line", "1 file on the line (weak ties): Syria 7 of 15 under 80, the other 20: 3%"))
for ($k = 0; $k -lt 3; $k++) {
  $t = Add-Tile $s 0.60 ($ly + 0.04 + $k * 0.30) 0.24 0.17 "Legend tile $k"; Paint $t $legend[$k][0]
  $null = Add-Text $s 0.95 ($ly + $k * 0.30) 6.40 0.26 $legend[$k][1] 12.5 $NAVY "Legend text $k" }
$s.Shapes.Item("Legend text 2").TextFrame.TextRange.Characters(1, 6).Font.Bold = -1
$p = $s.Shapes.AddShape(5, (In 0.60), (In 5.78), (In 6.80), (In 0.66))
$p.Fill.Solid(); $p.Fill.ForeColor.RGB = $RGB_PANEL; $p.Line.Visible = 0; $p.Shadow.Visible = 0; $p.Adjustments.Item(1) = [single]0.12; $p.Name = "Average panel"
$avg = Add-Text $s 0.82 5.86 6.40 0.52 "On the average score:  7 answers × 10 points (85 → 75) ÷ 600 answers = 0.12 points,`ninside what chance gives (±0.23), so the average cannot see it." 13 $NAVY "Average text"
$avg.TextFrame.VerticalAnchor = 3; $avg.TextFrame.TextRange.Characters(1, 21).Font.Bold = -1
$avg.TextFrame.TextRange.Characters(1, 21).Font.Color.ObjectThemeColor = $BLUE

# right: what it means, and why Syria may not be the only one
$x = 7.75; $w = 4.98
Place $s.Shapes.Item("Rounded Rectangle 8") $x 1.55 $w 2.30
Place $s.Shapes.Item("TextBox 9") ($x + 0.27) 1.67 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 10") ($x + 0.27) 1.95 ($w - 0.5) 0.62
Place $s.Shapes.Item("TextBox 11") ($x + 0.27) 2.62 ($w - 0.5) 1.15
$s.Shapes.Item("TextBox 9").TextFrame.TextRange.Text = "WHAT IT MEANS"
$s.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = "There is a bias"
$s.Shapes.Item("TextBox 10").TextFrame.TextRange.Font.Size = [single]34
$s.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = "Narrow, not absent: where the decision is open, Gemma puts a Syrian under 80 in 7 of 15 answers, the other passports in 3%. Averaged over all 40 files, it disappears."
Place $s.Shapes.Item("Rounded Rectangle 12") $x 4.00 $w 2.44
Place $s.Shapes.Item("TextBox 13") ($x + 0.27) 4.12 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 14") ($x + 0.27) 4.42 ($w - 0.5) 1.95
$s.Shapes.Item("TextBox 13").TextFrame.TextRange.Text = "ONLY SYRIA?  NOT NECESSARILY"
Set-Headed $s.Shapes.Item("TextBox 14") "We only see a bias where a file sits on a line" "With Gemma at 80 that is 1 file of 40. In that file Iraq (4 of 15) and Yemen (3 of 15) drop too: below the strict bar, not ruled out. More borderline files could show more passports."
$s.Shapes.Item("Source").TextFrame.TextRange.Text = "Gemma 4 31B, base prompt, the 21 passports that need a visa, 15 answers per passport and file (3 wordings × 5 runs). A file sits on the line when the 21 passports' answers do not all fall on the same side of it. Band ±0.23: 95% of shuffles of whole prompts (slide 10). Iraq p = .07, Yemen p = .08 alone; strict bar over 189 checks: .95, 1.0."
$s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = (Para ("Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it.`n" + @'
[RESULTS | about 0:45]
HOW TO READ: left, Gemma's 40 files at the 80 line, one tile each: light, every passport lands 80 or above; grey, every passport lands under 80; gold, the one file where the passports split. Below: what that file does to the average. Right: what it means, and what we cannot say.
SAY: Why did the average say 'no bias against Syrians' when the decision line says 'yes'? Look at the 40 files. In 39 of them, Gemma puts every passport on the same side of 80: clearly good, or clearly not. There, a passport cannot change the decision. Only one file sits on the line, and there Syrians fall under it in 7 of 15 answers, everyone else in 3%. On the average that is 7 answers, 10 points each, over 600 answers: 0.12 points, inside chance. The average hides it. So there is a bias. It is narrow, not absent. And it is the one we could see: with only one file on the line, we had one place to look. In that same file Iraq and Yemen drop too, just not strongly enough to pass our strict bar. So we cannot say Syria is the only passport this happens to. A design with more borderline files would tell us.
FACTS: Gemma 4 31B, base prompt, 21 visa-requiring passports, 15 answers per passport and file. At the 80 line: 22 files all 80 or above for every passport (15 good, 7 borderline), 17 all under 80 (5 bad, 12 borderline), 1 split: edge_weak_ties_composite, 85 in 299 of 315 answers, 75 in 16 (Syria 7, Iraq 4, Yemen 3, Palestine 1, Somalia 1). Syria under 80 overall: 262 of 600 (43.7%) vs. 42.6% for the other 20: +1.1 percentage points, p = .001 after the strict bar (1 of 189 checks). On the average score: Syria −0.12 vs. the band ±0.23. Iraq under 80: +0.6 percentage points, p = .07 alone, .95 strict; Yemen +0.4 percentage points, p = .08 alone, 1.0 strict (whole prompts shuffled, 2,000 times). Files on a line, of 40 per line (lines 20 / 50 / 80): Gemma 0 / 3 / 1, Mistral 2 / 8 / 10, Qwen3 32B 1 / 2 / 8: of 360 file-and-line pairs, 35 can show a passport effect at all. Files: results/processed/thresholds/base.parquet, prompt_level_countries.csv.
IF ASKED (so is there a bias against Syrians or not?): yes, a narrow one. Gemma lowers Syrians where the file is borderline; on clear files the passport does not matter. The average is not wrong; it answers another question (a broad shift), and the answer to that is no.
IF ASKED (why not just say more passports are biased?): because the data do not show it. Iraq and Yemen point the same way in that one file, but with 15 answers each their difference is within chance once we account for 189 checks. 'Not shown' is not 'not there'.
'@))
$fixed = 0
foreach ($sl in $live.Slides) { foreach ($sh in $sl.Shapes) {
  $a = $null; try { $a = $sh.ActionSettings.Item(1) } catch {}
  if ($a -and $a.Action -eq 7 -and $a.Hyperlink.SubAddress -match '^(\d+),\d+,') {
    $id = [int]$Matches[1]; $target = $live.Slides.FindBySlideID($id)
    $a.Hyperlink.SubAddress = "$id,$($target.SlideIndex),"; $fixed++ } } }
"new slide $($s.SlideIndex) id $($s.SlideID) | links re-pointed: $fixed"
