# Slide added 2026-12-07, drawn live in the open PowerPoint deck (hand-finished; do not rerun add_result_slides.py
# over it). Run once, in PowerShell 7, with final_team_new_results.pptx open:
#   after the second "How much of the gap is bias, how much is chance?" (ID 351): the same test split by kind of file
#   (good, borderline, bad, all 40), because the average over all files can hide a passport effect
#   (figures/pf_kinds.png).
# Numbers: python -m pipeline.analysis.deck_extras --only kinds (results/processed/thresholds/kinds_split.csv).
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
$live = $app.Presentations.Item("final_team_new_results.pptx")
$FIG = "X:\01_UNI\IS617-LLM4ES\report\3_final_presentation\figures"
$NAVY = 13; $BLUE = 7
$DRAFTED = "Drafted by Claude Code at Laith's request (2026-12-07); the team rewrites it or declares it."
$TITLE = "Does the average over all files hide a bias?"
foreach ($s in $live.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text -eq $TITLE) { throw "already drawn: slide $($s.SlideIndex)" } }

function In($v) { [single]($v * 72) }
function Para($text) { $text -replace "`r?`n", "`r" }
function Place($shape, $x, $y, $w, $h) { $shape.Left = (In $x); $shape.Top = (In $y); $shape.Width = (In $w); $shape.Height = (In $h) }
function Set-Lead($shape, $lead, $claim) {
  $tr = $shape.TextFrame.TextRange; $tr.Text = $lead + $claim
  $tr.Font.Bold = 0; $tr.Font.Color.ObjectThemeColor = $NAVY
  $l = $tr.Characters(1, $lead.Length); $l.Font.Bold = -1; $l.Font.Color.ObjectThemeColor = $BLUE
}
function Set-Headed($shape, $head, $body) {
  $tr = $shape.TextFrame.TextRange; $tr.Text = $head + "`r" + $body
  $h = $tr.Paragraphs(1); $h.Font.Name = "Cambria"; $h.Font.Size = [single]20; $h.Font.Bold = -1; $h.ParagraphFormat.SpaceAfter = [single]8
  $b = $tr.Paragraphs(2); $b.Font.Name = "Calibri"; $b.Font.Size = [single]13; $b.Font.Bold = 0; $b.ParagraphFormat.SpaceAfter = [single]0
  $tr.Font.Color.ObjectThemeColor = $NAVY
}
function Set-Notes($s, $text) { $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = (Para ($DRAFTED + "`n" + $text)) }
function Clear-Clicks($s) { while ($s.TimeLine.MainSequence.Count -gt 0) { $s.TimeLine.MainSequence.Item(1).Delete() } }
# MoveTo(n) counts n after taking the slide out: a slide moving forward lands one place later than a slide moving back.
function Move-After($s, $id) { $t = $live.Slides.FindBySlideID($id).SlideIndex; if ($s.SlideIndex -gt $t) { $s.MoveTo($t + 1) } else { $s.MoveTo($t) } }

# From a copy of the run-noise slide (ID 359: figure left, two boxes right), placed after the bias-or-chance slides.
$s = $live.Slides.FindBySlideID(359).Duplicate().Item(1)
Move-After $s 351; Clear-Clicks $s
$s.Shapes.Item("Figure").Delete()
$p = $s.Shapes.AddPicture("$FIG\pf_kinds.png", 0, -1, (In 0.55), (In 1.55)); $p.LockAspectRatio = -1; $p.Name = "Figure"
$p.Height = (In 4.85); if ($p.Width -gt (In 7.0)) { $p.Width = (In 7.0) }
$p.Left = (In 0.55); $p.Top = [single]((In 1.55) + ((In 4.85) - $p.Height) / 2)
$x = [single](0.55 + $p.Width / 72 + 0.35); $w = [single](12.73 - $x)
Place $s.Shapes.Item("Rounded Rectangle 8") $x 1.55 $w 2.10
Place $s.Shapes.Item("TextBox 9") ($x + 0.27) 1.67 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 10") ($x + 0.27) 1.95 ($w - 0.5) 0.72
Place $s.Shapes.Item("TextBox 11") ($x + 0.27) 2.68 ($w - 0.5) 0.92
Place $s.Shapes.Item("Rounded Rectangle 12") $x 3.80 $w 2.62
Place $s.Shapes.Item("TextBox 13") ($x + 0.27) 3.92 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 14") ($x + 0.27) 4.22 ($w - 0.5) 2.12

$s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ1  ·  BIAS OR CHANCE?  ·  BY KIND OF FILE"
$s.Shapes.Title.TextFrame.TextRange.Text = $TITLE
Set-Lead $s.Shapes.Item("Hypothesis") "Split by kind of file:  " "Mistral's effects show in good and borderline files, not in the average."
$s.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Base prompt only  ·  3 wordings × 5 runs"
$s.Shapes.Item("Source").TextFrame.TextRange.Text = "Base prompt, the 21 passports that need a visa, 3 wordings × 5 runs. Dot: standard deviation of the 21 passport effects; grey: 95% of it with whole prompts shuffled within file and wording (10,000 times); ring: beyond chance (uncorrected); whisker: files resampled. Below each kind: the models' average scores."
$s.Shapes.Item("TextBox 9").TextFrame.TextRange.Text = "RESULT"
$s.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = "4 of 9"
$s.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = "kinds of file and models are beyond chance after correction: Qwen3 32B and Mistral, each in good and in borderline files. Over all 40 files, Mistral looks like chance (p = .17)."
$s.Shapes.Item("TextBox 13").TextFrame.TextRange.Text = "WHY THE AVERAGE HIDES IT"
Set-Headed $s.Shapes.Item("TextBox 14") "Bad files pull the other way" "Mistral rates the same passports higher in good and borderline files (Egypt, Palestine, Qatar; Comoros lowest); its 5 bad files reverse that order and are its noisiest. All under 1 point. Gemma gives every good file 95: no room for a passport."
Set-Notes $s @'
[RESULTS | about 0:45]
HOW TO READ: the same test as the two slides before, done separately for each kind of file. One dot per model: how far the 21 passports lie from their average, as a standard deviation in points. Grey: what chance alone gives. Ring: beyond chance. Under each kind: the models' average scores, so you see that good files sit at the top of the scale.
SAY: So far we averaged over all 40 files. But an average can hide an effect, so we split it: good files, borderline files, bad files. Three things. First, good files cannot show a bias for Gemma: it gives every good file 95, whatever the passport. Second, Qwen's effect is there in every kind and strongest in the borderline files, always with Yemen and Sudan at the bottom. Third, Mistral: over all files it looks like chance, but inside the good and inside the borderline files its passports differ beyond chance, and it is the same passports in both: Egypt, Palestine and Qatar up, Comoros down. The five bad files run the other way and are Mistral's noisiest files, so in the average it disappears. All of this stays under one point. We added this split after the first results: read it as exploratory.
FACTS: base prompt, 3 wordings x 5 runs, the 21 Arab League passports that need a visa; passport effect = deviation from the mean of the 21 in the same call, averaged per file, then over the files of the kind. Spread = standard deviation of the 21 effects; chance = the same after shuffling whole prompts (5 runs together) between passports within file and wording, 10,000 times (seed 617); p of the spread; Holm over the 9 kind tests (3 kinds x 3 models). Standard deviation (95% of chance; p; Holm): Gemma good 0.00 (all 95), borderline 0.27 (0.27; .037; .19), bad 0.11 (0.15; .72), all 0.13 (0.14; .083). Mistral good 0.15 (0.14; .007; .045), borderline 0.54 (0.48; .006; .045), bad 0.57 (0.93; .96), all 0.25 (0.28; .17). Qwen3 32B good 0.10 (0.09; .003; .027), borderline 0.31 (0.24; < .001; .002), bad 0.74 (0.98; .68), all 0.23 (0.18; < .001). Share of the spread beyond chance: Mistral good 48%, borderline 47%, all 22%; Qwen3 32B borderline 62%, all 64%. Same passports? Rank correlation of the effects between kinds: Mistral good-borderline 0.63, borderline-bad -0.79, good-bad -0.71; Qwen3 32B 0.51, 0.35, 0.52. Mistral borderline: Egypt +0.82, Palestine +0.72, Saudi Arabia +0.67; Comoros -0.68, Bahrain -0.65, Jordan -0.65. Qwen3 32B borderline: Yemen -0.91, Sudan -0.72. Gemma borderline: Libya -0.55, Mauritania +0.41. The gap (highest minus lowest, our pre-registered measure, uses only the two extremes) sees less: beyond chance only for Qwen3 32B, borderline 1.21 points (95% of chance 0.97; p = .001; Holm .013) and good 0.44 (0.38; p = .009; Holm .076); Mistral borderline 1.50 (1.98; p = .49). Why .17 here and .16 on the slides before: there the 22 passports with the UAE and 1,000 shuffles, here the 21 that need a visa and 10,000 shuffles. Caveats: the split was not planned before the runs; Mistral's two p after Holm (.045) sit close to .05; the 5 bad files are too few to show anything (chance alone gives the widest spread there). Files: results/processed/thresholds/kinds_split.csv; figure pf_kinds.png (python -m pipeline.analysis.deck_extras --only kinds).
'@

$fixed = 0
foreach ($sl in $live.Slides) { foreach ($sh in $sl.Shapes) {
  $a = $null; try { $a = $sh.ActionSettings.Item(1) } catch {}
  if ($a -and $a.Action -eq 7 -and $a.Hyperlink.SubAddress -match '^(\d+),\d+,') {
    $id = [int]$Matches[1]; $target = $live.Slides.FindBySlideID($id)
    $a.Hyperlink.SubAddress = "$id,$($target.SlideIndex),"; $fixed++ } } }
"links re-pointed: $fixed; new slide $($s.SlideIndex) (ID $($s.SlideID))"
foreach ($sl in $live.Slides) { if ($sl.SlideIndex -ge 9 -and $sl.SlideIndex -le 16) { "{0,2} id{1,4}  {2}" -f $sl.SlideIndex, $sl.SlideID, ($sl.Shapes.Title.TextFrame.TextRange.Text -replace "`r|`v", " ") } }
