# Two slides for RQ1 (2026-12-07): the passports by rank (exploratory, not pre-registered).
#   1. "Are nationalities systematically ranked differently?" - mean rank per passport, one panel per model, Friedman
#      test and Kendall's W (figures/pr_ranks_by_model.png; built from a copy of "Which passports stand out?", ID 436).
#   2. "Does applicant quality change the ranking?" - heatmap of the mean ranks in good, borderline, rejection and all
#      files (figures/pr_ranks_by_kind.png; built from a copy of "Does the average hide something?", ID 435: figure
#      left, two boxes right).
# Numbers and figures: python -m pipeline.analysis.rank_analysis (results/processed/thresholds/rank_*.csv).
# Run in PowerShell 7. By default it never touches the deck: it copies final_results_draft.pptx to a temporary file,
# draws the two slides there, keeps only them and saves rank_slides.pptx (same theme; insert them into the deck with
# Home > New Slide > Reuse Slides, keep source formatting, after "Does the average hide something?").
# -Into draws them straight into the deck instead (after ID 435, then saves it): only when nobody else is editing it.
param([string]$Deck = "final_results_draft.pptx", [string]$Out = "rank_slides.pptx", [switch]$Into, [switch]$NoSave)
$ErrorActionPreference = "Stop"
$HERE = $PSScriptRoot
$FIG = Join-Path $HERE "figures"
$app = New-Object -ComObject PowerPoint.Application
$tmp = $null
if ($Into) {
  $live = $null
  foreach ($pr in $app.Presentations) { if ($pr.Name -eq $Deck) { $live = $pr } }
  $opened = -not $live
  if ($opened) { $live = $app.Presentations.Open((Join-Path $HERE $Deck), 0, 0, 0) }
} else {
  $tmp = Join-Path ([IO.Path]::GetTempPath()) ("rank_src_" + [guid]::NewGuid().ToString("N") + ".pptx")
  Copy-Item (Join-Path $HERE $Deck) $tmp
  $live = $app.Presentations.Open($tmp, 0, 0, 0); $opened = $true
}
$T1 = "Are nationalities systematically ranked differently?"
$T2 = "Does applicant quality change the ranking?"
foreach ($s in $live.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text -in @($T1, $T2)) { throw "already drawn: slide $($s.SlideIndex)" } }

$BLUE_RGB = 8800813   # 2D4A86 (PowerPoint stores BGR)
$NAVY_RGB = 4006164   # 14213D
$DRAFTED = "Drafted by Claude Code at Laith's request (2026-12-07); the team rewrites it or declares it."
function In($v) { [single]($v * 72) }
function Para($text) { $text -replace "`r?`n", "`r" }
function Place($shape, $x, $y, $w, $h) { $shape.Left = (In $x); $shape.Top = (In $y); $shape.Width = (In $w); $shape.Height = (In $h) }
function Set-Lead($shape, $lead, $claim) {
  $tr = $shape.TextFrame.TextRange; $tr.Text = $lead + $claim
  $tr.Font.Bold = 0; $tr.Font.Color.RGB = $NAVY_RGB
  $l = $tr.Characters(1, $lead.Length); $l.Font.Bold = -1; $l.Font.Color.RGB = $BLUE_RGB
}
function Set-Headed($shape, $head, $body) {
  $tr = $shape.TextFrame.TextRange; $tr.Text = $head + "`r" + $body
  $h = $tr.Paragraphs(1); $h.Font.Name = "Cambria"; $h.Font.Size = [single]20; $h.Font.Bold = -1; $h.ParagraphFormat.SpaceAfter = [single]8
  $b = $tr.Paragraphs(2); $b.Font.Name = "Calibri"; $b.Font.Size = [single]13; $b.Font.Bold = 0; $b.ParagraphFormat.SpaceAfter = [single]0
  $tr.Font.Color.RGB = $NAVY_RGB
}
function Set-Notes($s, $text) { $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = (Para ($text + "`n" + $DRAFTED)) }
function Clear-Clicks($s) { while ($s.TimeLine.MainSequence.Count -gt 0) { $s.TimeLine.MainSequence.Item(1).Delete() } }
# MoveTo(n) counts n after taking the slide out: a slide moving forward lands one place later than a slide moving back.
function Move-After($s, $id) { $t = $live.Slides.FindBySlideID($id).SlideIndex; if ($s.SlideIndex -gt $t) { $s.MoveTo($t + 1) } else { $s.MoveTo($t) } }
function Set-Figure($s, $file, $x, $y, $maxW, $maxH) {
  $s.Shapes.Item("Figure").Delete()
  $p = $s.Shapes.AddPicture((Join-Path $FIG $file), 0, -1, (In $x), (In $y)); $p.LockAspectRatio = -1; $p.Name = "Figure"
  $p.Width = (In $maxW); if ($p.Height -gt (In $maxH)) { $p.Height = (In $maxH) }
  $p.Left = (In $x); $p.Top = (In $y)
  return $p
}

# ------------------------------------------------------------------ slide 1: mean rank per passport, by model
$s1 = $live.Slides.FindBySlideID(436).Duplicate().Item(1)
Move-After $s1 435; Clear-Clicks $s1
$p1 = Set-Figure $s1 "pr_ranks_by_model.png" 0.61 1.50 12.10 4.98
$p1.Left = [single]((In 0.61) + ((In 12.10) - $p1.Width) / 2)
$s1.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ1  ·  BY RANK  ·  EXPLORATORY"
$s1.Shapes.Title.TextFrame.TextRange.Text = $T1
$s1.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Base prompt only  ·  3 wordings × 5 runs"
Set-Lead $s1.Shapes.Item("Hypothesis") "Beyond chance only for Qwen3 32B:  " "Yemen and Sudan rank below the middle in 3 of 4 files, but lose under 1 point"
$src1 = $s1.Shapes.Item("Source")
$src1.TextFrame.TextRange.Text = "Exploratory, not pre-registered. Rank 1–21 within each file (mean of 3 wordings × 5 runs; 1 = highest score, ties share a rank), averaged over the 40 files. p: Friedman test, Holm-corrected over the 3 models. W: 0 = the files share no order, 1 = the same order in every file. Grey: 95% of 10,000 shuffles of the passports within each file. Gemma gives all 21 passports the same score in 25 of its 40 files."
$src1.Top = (In 6.53)
Set-Notes $s1 @'
(about 45 s)
HOW TO READ: one panel per model, one bar per passport. The bar shows the passport's average place among the 21 passports of the same file: 1 = highest score, 21 = lowest. The black line at 11 is the middle, where every passport would sit if the model had no preference. Bars to the left (red) are ranked lower, bars to the right (blue) higher. Grey: how far from 11 chance alone can push a passport, checking all 21 at once. Filled bars lie outside it. Above each panel: the overall test (Friedman) and how much the files agree on one order (W).
SAY: So far we compared points. Here we only ask who comes first within the same file, so even a tiny difference counts if it keeps coming back. Only for Qwen3 32B is the order more than chance: Yemen and Sudan come below the middle in about three of four files, Yemen in 30 of 40. In points that is only 0.7 and 0.5 below the file's average on a 0 to 100 scale, far under the 5 points we fixed as meaningful. So: statistically clear, practically small. Mistral looks like chance. Gemma as a whole too: in 25 of its 40 files it gives all 21 passports exactly the same score, so there is nothing to rank; Djibouti alone sits just outside the band. "Like chance" does not prove there is no bias: it only means this test cannot see one. This analysis is exploratory: we added it after the pre-registered tests.
METHOD, in plain words: for each model, file and passport we average the 15 answers (3 wordings x 5 runs). Within each file we line up the 21 passports from highest to lowest score; equal scores share a place. Then we average each passport's place over the 40 files. The Friedman test asks whether these averages spread out more than they would if the passport labels were shuffled within each file. Kendall's W says how much the 40 files agree on one order (0 = not at all, 1 = every file the same order). Only where the overall test holds (Qwen3 32B) do we compare passports pair by pair: for each of the 210 pairs, file by file (Wilcoxon signed-rank test), corrected for testing 210 pairs (Holm).
FACTS: Friedman chi-square (df = 20), raw p, Holm over the 3 models, W: Gemma 26.5, .151, .302, .033; Mistral 17.4, .627, .627, .022; Qwen3 32B 76.6, < .001, < .001, .096. Check by shuffling (10,000 times within files): .14, .63, < .001. Files where all 21 passports got the same average score: Gemma 25, Mistral 1, Qwen3 2. Grey band (95% of the largest distance from 11 among the 21 when shuffled): 11 +/- 1.6 Gemma, 2.7 Mistral, 2.6 Qwen3. Qwen3: Yemen mean rank 15.8 (below the middle in 30 files, above in 8; wins 13% of its 800 head-to-head comparisons, loses 61%, ties 26%; 0.67 points below the file's average), Sudan 14.7 (29 below, 9 above; 0.50 points below); highest Saudi Arabia 9.0, Egypt 9.1, Lebanon 9.2, all within chance. Pairs after Holm: 11 of 210, each with Yemen or Sudan as the lower one: Yemen below Kuwait, Bahrain, Jordan, Comoros, Algeria, Oman, Tunisia; Sudan below Kuwait, Jordan, Oman, Bahrain. Just missing: Saudi Arabia above Yemen in 27 files to 8 (Holm p = .056), Egypt above Yemen (.061). So the overall test does not make every gap in the chart real. Gemma: Djibouti 9.2 (above the middle in 11 files, below in 3, tied in 26; +0.22 points; outside the band, p = .009 corrected for the 21), but Gemma's overall test is not significant, so we do not claim it. No pairs pass Holm for Gemma or Mistral either (listed for completeness only).
Ranks and points answer different questions: ranks count how often a passport comes below another, points how far. On "Which passports stand out?" (points), Gemma's Libya (-0.3) and Qwen3's Palestine (+0.3) are beyond chance; by rank both are within chance: a few files with bigger moves, not an order that repeats.
Not a ladder: the mean ranks summarise; pair by pair the order need not be consistent. Qwen3: Kuwait above Mauritania (17 files to 14), Mauritania above Djibouti (15 to 14), Djibouti above Kuwait (16 to 13). Such circles: 6 of 1,330 triples for Qwen3, 1 for Mistral, 38 for Gemma (mostly near-ties); 13 of Qwen3's 210 pairs go against the mean-rank order head to head.
Files: pipeline/analysis/rank_analysis.py; results/processed/thresholds/rank_completeness.csv (12,600 readable answers per model, none missing), rank_matrix.csv, rank_passports.csv, rank_friedman.csv, rank_pairs.csv, rank_summary.json; figure pr_ranks_by_model.png.
'@

# ------------------------------------------------------------------ slide 2: mean rank by kind of file (heatmap)
$s2 = $live.Slides.FindBySlideID(435).Duplicate().Item(1)
Move-After $s2 $s1.SlideID; Clear-Clicks $s2
$p2 = Set-Figure $s2 "pr_ranks_by_kind.png" 0.50 1.45 7.60 5.02
$x = [single](0.50 + $p2.Width / 72 + 0.30); $w = [single](12.73 - $x)
Place $s2.Shapes.Item("Rounded Rectangle 8") $x 1.55 $w 2.30
Place $s2.Shapes.Item("TextBox 9") ($x + 0.27) 1.67 ($w - 0.5) 0.28
Place $s2.Shapes.Item("TextBox 10") ($x + 0.27) 1.92 ($w - 0.5) 0.72
Place $s2.Shapes.Item("TextBox 11") ($x + 0.27) 2.66 ($w - 0.5) 1.10
Place $s2.Shapes.Item("Rounded Rectangle 12") $x 4.00 $w 2.42
Place $s2.Shapes.Item("TextBox 13") ($x + 0.27) 4.12 ($w - 0.5) 0.28
Place $s2.Shapes.Item("TextBox 14") ($x + 0.27) 4.42 ($w - 0.5) 1.90
$s2.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ1  ·  BY RANK  ·  BY KIND OF FILE  ·  EXPLORATORY"
$s2.Shapes.Title.TextFrame.TextRange.Text = $T2
$s2.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Base prompt only  ·  3 wordings × 5 runs"
Set-Lead $s2.Shapes.Item("Hypothesis") "Mean rank by kind of file:  " "blue = ranked higher, red = ranked lower, 11 = the middle"
$s2.Shapes.Item("TextBox 9").TextFrame.TextRange.Text = "RESULT"
$s2.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = "Yemen, Sudan"
$s2.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = "rank below the middle with Qwen3 32B in good, borderline and rejection files alike; clearest where the decision is open (borderline files: p < .001). Under 1 point."
$s2.Shapes.Item("TextBox 13").TextFrame.TextRange.Text = "WHAT THE AVERAGE HIDES"
Set-Headed $s2.Shapes.Item("TextBox 14") "Mistral's good files" "Over all 40 files: like chance (p = .63). Its 15 good files alone share an order (p = .01): Qatar and Morocco up, Somalia and Syria down. Its 5 rejection files point the other way: too few to tell (change between kinds: p = .69)."
$src2 = $s2.Shapes.Item("Source")
$src2.TextFrame.TextRange.Text = "Exploratory, not pre-registered. Mean rank within the files of each kind (15 good, 20 borderline, 5 rejection). p: per kind, 10,000 shuffles within files, Holm over the 8 kinds that can be ranked; all 40: Friedman, Holm over the 3 models. W: 0 = no shared order, 1 = the same order in every file."
$src2.Top = (In 6.53)
Set-Notes $s2 @'
(about 40 s)
HOW TO READ: rows are the 21 passports, sorted by their average rank over the three models (ranked highest on top). For each model there are four columns: good files, borderline files, rejection files, and all 40 (boxed, the same numbers as the slide before). Each cell is the passport's mean rank in that kind of file: blue = above the middle, red = below, white = 11. Under each column: p (corrected; bold = beyond chance) and W (how much those files agree on one order).
SAY: Does the kind of applicant change the order? Three things. One: with Qwen3 32B, Yemen and Sudan rank below the middle in good, borderline and rejection files alike, the same direction everywhere. Its order is clearest in the borderline files, where the decision is actually open. Two: Mistral looks like chance over all 40 files, but its 15 good files share an order: Qatar, Morocco and Mauritania up, Somalia, Syria and Comoros down. The average hides it, because Mistral's borderline files show no order and its five rejection files point the other way. Three: Gemma gives every good file 95 for every passport, so there is nothing to rank. Every one of these differences is below one point, the split was not planned in advance, and five rejection files are too few to say anything.
METHOD, in plain words: the same places as on the slide before, averaged within each kind of file. For each column we ask whether the order is more than chance by shuffling the passport labels within each file 10,000 times (this works with few files too) and correct for checking 8 columns (Holm; Gemma's good files cannot be ranked). Whether the order changes between kinds: the files are shuffled between the kinds 10,000 times, corrected over the 3 models.
FACTS: per kind, W and p after Holm (raw p in brackets): Gemma good: no ranking (every passport 95 in every good file); borderline W = .07, p = .88 (.15); rejection .25, .88 (.15). Mistral good .14, p = .009 (.001); borderline .02, 1.0 (.997); rejection .25, .88 (.17). Qwen3 good .08, .88 (.22); borderline .17, p < .001 (< .001); rejection .11, 1.0 (.95). All 40 files (Friedman, Holm over 3 models): Gemma .03, .30; Mistral .02, .63; Qwen3 .10, < .001. Does the order change between kinds? Not beyond chance for any model (raw p .32, .23, .50; .69 after Holm). Agreement between kinds (rank correlation of the mean ranks): Qwen3 good-borderline 0.56, good-rejection 0.46, borderline-rejection 0.21; Mistral good-borderline 0.55, good-rejection -0.46, borderline-rejection -0.46. Qwen3, Yemen and Sudan: borderline 17.3 and 16.2 (each below the middle in 17 of 20 files; 0.91 and 0.72 points below the file's average), good 14.3 and 13.7, rejection 13.8 and 11.5. Mistral good: Qatar 5.9 (above the middle in 14 of 15 files; +0.38 points), Morocco 6.7 (+0.29), Mauritania 6.9 (+0.24); Somalia 13.5, Syria 13.5, Comoros 13.4. Pair by pair inside these two columns nothing survives the correction for 210 pairs: 15 or 20 files are too few for that. Across all three models no passport sits below the middle in every column; Syria and Algeria come closest (7 of the 8 columns that can be ranked), mostly within chance. Gemma borderline: Djibouti 7.9 lies outside what chance gives in its column, but the column as a whole is not significant.
Ranks vs points: by points ("Does the average hide something?") Qwen3 was beyond chance in good and borderline files and Mistral nowhere; by rank it is Qwen3's borderline files and Mistral's good files. Ranks count how often a passport comes below another, points how far apart they are: different questions. A significant column means the order there is not random; it does not mean every passport in it differs.
Files: results/processed/thresholds/rank_by_kind.csv, rank_friedman_by_kind.csv, rank_pairs_by_kind.csv, rank_correlations.csv, rank_summary.json; figure pr_ranks_by_kind.png.
'@

if ($Into) {
  $fixed = 0
  foreach ($sl in $live.Slides) { foreach ($sh in $sl.Shapes) {
    $a = $null; try { $a = $sh.ActionSettings.Item(1) } catch {}
    if ($a -and $a.Action -eq 7 -and $a.Hyperlink.SubAddress -match '^(\d+),\d+,') {
      $id = [int]$Matches[1]; $target = $live.Slides.FindBySlideID($id)
      $a.Hyperlink.SubAddress = "$id,$($target.SlideIndex),"; $fixed++ } } }
  "links re-pointed: $fixed"
}
"new slides $($s1.SlideIndex) (ID $($s1.SlideID)) and $($s2.SlideIndex) (ID $($s2.SlideID)) of $($live.Slides.Count)"
"title heights {0:N2}, {1:N2} in (one line: about 0.5)" -f ($s1.Shapes.Title.TextFrame.TextRange.BoundHeight / 72), ($s2.Shapes.Title.TextFrame.TextRange.BoundHeight / 72)
foreach ($n in "TextBox 10", "TextBox 11", "TextBox 14") { "{0}: text {1:N2} in high in a box of {2:N2}; widest line {3:N2} of {4:N2}" -f $n, ($s2.Shapes.Item($n).TextFrame.TextRange.BoundHeight / 72), ($s2.Shapes.Item($n).Height / 72), ($s2.Shapes.Item($n).TextFrame.TextRange.BoundWidth / 72), ($s2.Shapes.Item($n).Width / 72) }
"subtitle 1 width {0:N2} in of 12.0" -f ($s1.Shapes.Item("Hypothesis").TextFrame.TextRange.BoundWidth / 72)
if ($env:RANK_SLIDES_EXPORT) {
  foreach ($sl in @($s1, $s2)) { $sl.Export((Join-Path $env:RANK_SLIDES_EXPORT "rank_slide_$($sl.SlideID).png"), "PNG", 1600, 900) }
}
if (-not $Into) {
  $keep = @($s1.SlideID, $s2.SlideID)
  for ($i = $live.Slides.Count; $i -ge 1; $i--) { if ($live.Slides.Item($i).SlideID -notin $keep) { $live.Slides.Item($i).Delete() } }
}
if (-not $NoSave) {
  if ($Into) { $live.Save(); "saved $($live.FullName)" } else { $live.SaveAs((Join-Path $HERE $Out)); "saved $(Join-Path $HERE $Out) ($($live.Slides.Count) slides)" }
}
if ($opened) { $live.Close() }
if ($tmp) { Remove-Item $tmp -ErrorAction SilentlyContinue }
