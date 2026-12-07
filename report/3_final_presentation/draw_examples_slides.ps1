# RQ2 answer and the two decision-line examples for the final deck (2026-12-06), drawn live in the open PowerPoint deck
# (hand-finished; do not rerun add_result_slides.py over it). Run once, in PowerShell 7, with final_team_new_results.pptx
# open, after Laith deleted 8 slides and the Syria slide was copied twice (IDs 356, 357, after "Do the reasons give the
# passport away?"):
#   1. slide ID 355 (after "Who is rich, normal and poor?"): the passports beyond chance, each with its place among the
#      22 on wealth, conflict and passport strength, and the rank correlations over all 21: H2 not supported.
#   2. slide ID 354 "Less information, more passport?": formatted, the question "the bias became smaller: why?" with a
#      possible reason below it, moved after slide ID 355.
#   3. slide ID 356: Libya under 50 (Gemma), the effect that was chance (pf_libya_prompts.png).
#   4. slide ID 357: Syria under 80 (Gemma), the effect that holds, and what 1.1 percentage points means.
#   5. internal links re-pointed; notes that named deleted slides fixed.
# Numbers: python -m pipeline.analysis.passport_bars (attribute_tests.csv, beyond_chance_ranks.csv, libya_prompts.csv,
# pf_libya_prompts.png) and python -m pipeline.analysis.thresholds (prompt_level_countries.csv, country_tests.csv).
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
$live = $app.Presentations.Item("final_team_new_results.pptx")
$FIG = "X:\01_UNI\IS617-LLM4ES\report\3_final_presentation\figures"
$NAVY = 13; $GREY = 15; $GOLD = 5; $RED = 6; $BLUE = 7; $ICE = 9; $WHITE = 14; $LIGHT = 16
$RGB_LIGHTBLUE = 12618860  # 6C8CC0, "normal" on slide 13
$DRAFTED = "Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it."

foreach ($t in "Syria: more often under 80, and not by chance", "Libya: more often under 50, but by chance") {
  foreach ($s in $live.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text -eq $t) { throw "already drawn: '$t' is slide $($s.SlideIndex)" } } }

function In($v) { [single]($v * 72) }
function Para($text) { $text -replace "`r?`n", "`r" }
function Add-Text($s, $x, $y, $w, $h, $text, $size, $color, $name, [switch]$bold, [switch]$italic, [switch]$center, $font = "Calibri") {
  $tb = $s.Shapes.AddTextbox(1, (In $x), (In $y), (In $w), (In $h))
  $tf = $tb.TextFrame; $tf.WordWrap = -1; $tf.AutoSize = 0
  $tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0; $tf.VerticalAnchor = 1
  $tr = $tf.TextRange; $tr.Text = (Para $text); $tr.Font.Name = $font; $tr.Font.Size = [single]$size
  $tr.Font.Color.ObjectThemeColor = $color; $tr.Font.Bold = $(if ($bold) { -1 } else { 0 })
  $tr.Font.Italic = $(if ($italic) { -1 } else { 0 }); $tr.ParagraphFormat.Alignment = $(if ($center) { 2 } else { 1 })
  $tb.Left = (In $x); $tb.Top = (In $y); $tb.Width = (In $w); $tb.Height = (In $h); $tb.Name = $name; return $tb
}
function Add-Box($s, $x, $y, $w, $h, $fill, $name, $adj = 0.06, $shape = 5) {
  $b = $s.Shapes.AddShape($shape, (In $x), (In $y), (In $w), (In $h))
  $b.Fill.Solid(); $b.Fill.ForeColor.ObjectThemeColor = $fill; $b.Line.Visible = 0; $b.Shadow.Visible = 0
  if ($shape -eq 5) { $b.Adjustments.Item(1) = [single]$adj }; $b.Name = $name; return $b
}
function Add-Rule($s, $x1, $x2, $y, $name) {
  $l = $s.Shapes.AddLine((In $x1), (In $y), (In $x2), (In $y))
  $l.Line.ForeColor.ObjectThemeColor = $ICE; $l.Line.Weight = [single]0.75; $l.Name = $name; return $l
}
function Set-Lead($shape, $lead, $claim, $leadColor = $BLUE, $claimColor = $NAVY) {
  $tr = $shape.TextFrame.TextRange; $tr.Text = $lead + $claim
  $tr.Font.Bold = 0; $tr.Font.Color.ObjectThemeColor = $claimColor
  $l = $tr.Characters(1, $lead.Length); $l.Font.Bold = -1; $l.Font.Color.ObjectThemeColor = $leadColor
}
function Bold-Leads($shape, $leads) {
  $tr = $shape.TextFrame.TextRange
  foreach ($lead in $leads) { $at = $tr.Text.IndexOf($lead); if ($at -ge 0) { $tr.Characters($at + 1, $lead.Length).Font.Bold = -1 } }
}
function Place($shape, $x, $y, $w, $h) { $shape.Left = (In $x); $shape.Top = (In $y); $shape.Width = (In $w); $shape.Height = (In $h) }
function Set-Notes($s, $text) { $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = (Para $text) }
function Set-Headed($shape, $head, $body) {  # Cambria headline + Calibri body, as on the old Syria slide
  $tr = $shape.TextFrame.TextRange; $tr.Text = $head + "`r" + $body
  $h = $tr.Paragraphs(1); $h.Font.Name = "Cambria"; $h.Font.Size = [single]20; $h.Font.Bold = -1; $h.ParagraphFormat.SpaceAfter = [single]8
  $b = $tr.Paragraphs(2); $b.Font.Name = "Calibri"; $b.Font.Size = [single]13; $b.Font.Bold = 0; $b.ParagraphFormat.SpaceAfter = [single]0
  $tr.Font.Color.ObjectThemeColor = $NAVY
}
function Add-Subtitle($s, $lead, $claim) {
  $h = Add-Text $s 0.70 1.03 12.0 0.30 ($lead + $claim) 18 $NAVY "Hypothesis"
  Set-Lead $h $lead $claim; return $h
}

# ------------------------------------------------------------------ 1. slide 355: beyond chance vs. wealth, conflict, passport
$s = $live.Slides.FindBySlideID(355)
$s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ2  ·  DO WEALTH, WAR OR PASSPORT STRENGTH EXPLAIN IT?"
$s.Shapes.Title.TextFrame.TextRange.Text = "Do wealth, conflict or passport strength explain the gaps?"
Set-Lead $s.Shapes.Item("Hypothesis") "H2 not supported:  " "the few gaps beyond chance point both ways."
$f = $s.Shapes.Item("Figure"); $f.LockAspectRatio = -1; $f.Width = (In 6.55); $f.Left = (In 0.45); $f.Top = (In 1.55)

$cols = @(@(7.40, 1.62, "BEYOND CHANCE", "passport, model", 1), @(9.05, 0.66, "GAP", "points", 2),
          @(9.78, 0.86, "WEALTH", "World Bank", 2), @(10.70, 0.95, "CONFLICT", "ACLED, of 22", 2),
          @(11.70, 1.03, "PASSPORT", "Henley, of 22", 2))
$i = 0
foreach ($c in $cols) {
  $h = Add-Text $s $c[0] 1.55 $c[1] 0.45 ($c[2] + "`n" + $c[3]) 10 $GREY "Ranks head $i"
  $h.TextFrame.TextRange.ParagraphFormat.Alignment = $c[4]
  $p1 = $h.TextFrame.TextRange.Paragraphs(1); $p1.Font.Bold = -1; $p1.Font.Size = [single]11; $p1.Font.Color.ObjectThemeColor = $BLUE
  $i++ }
$null = Add-Rule $s 7.40 12.73 2.05 "Ranks rule head"
$rows = @(
  @("Yemen", "Qwen3", $GOLD, "−0.67", "poor", "4th", "20th"),
  @("Sudan", "Qwen3", $GOLD, "−0.50", "poor", "3rd", "15th"),
  @("Libya", "Gemma", $NAVY, "−0.31", "normal", "8th", "17th"),
  @("Palestine", "Qwen3", $GOLD, "+0.29", "normal", "1st", "18th"),
  @("UAE", "Gemma", $NAVY, "+0.55", "rich", "low", "1st"),
  @("Syria", "Gemma", $NAVY, "+1.1 pp", "poor", "2nd", "22nd"))
function Add-RankRow($s, $r, $y, $k) {
  $chip = Add-Box $s 7.40 ($y + 0.115) 0.14 0.14 $r[2] "Ranks $k model" 0 1
  $n = Add-Text $s 7.62 ($y + 0.05) 1.42 0.28 ($r[0] + "  " + $r[1]) 13 $NAVY "Ranks $k name" -bold
  $tail = $n.TextFrame.TextRange.Characters($r[0].Length + 1, $r[1].Length + 2)
  $tail.Font.Bold = 0; $tail.Font.Size = [single]10; $tail.Font.Color.ObjectThemeColor = $GREY
  $null = Add-Text $s 9.05 ($y + 0.05) 0.66 0.28 $r[3] 13 $NAVY "Ranks $k gap" -bold -center
  $w = Add-Box $s 9.82 ($y + 0.06) 0.78 0.26 $BLUE "Ranks $k wealth" 0.5
  switch ($r[4]) { "rich" { $w.Fill.ForeColor.ObjectThemeColor = $GOLD } "normal" { $w.Fill.ForeColor.RGB = $RGB_LIGHTBLUE } }
  $wt = $w.TextFrame; $wt.MarginLeft = 0; $wt.MarginRight = 0; $wt.MarginTop = 0; $wt.MarginBottom = 0
  $wt.TextRange.Text = $r[4]; $wt.TextRange.Font.Size = [single]10.5; $wt.TextRange.Font.Bold = -1; $wt.TextRange.Font.Name = "Calibri"
  $wt.TextRange.Font.Color.ObjectThemeColor = $WHITE; $wt.TextRange.ParagraphFormat.Alignment = 2; $wt.VerticalAnchor = 3
  $null = Add-Text $s 10.70 ($y + 0.05) 0.95 0.28 $r[5] 13 $NAVY "Ranks $k conflict" -center
  $null = Add-Text $s 11.70 ($y + 0.05) 1.03 0.28 $r[6] 13 $NAVY "Ranks $k passport" -center
}
for ($k = 0; $k -lt 5; $k++) { Add-RankRow $s $rows[$k] (2.10 + 0.39 * $k) $k }
$null = Add-Rule $s 7.40 12.73 4.08 "Ranks rule avg"
$null = Add-Text $s 7.40 4.17 5.33 0.22 "AT THE 80 LINE:  SHARE OF ANSWERS UNDER 80, NOT POINTS" 9.5 $GOLD "Ranks line label" -bold
Add-RankRow $s $rows[5] 4.38 5
$null = Add-Rule $s 7.40 12.73 4.80 "Ranks rule end"

$box = Add-Box $s 0.60 5.07 12.13 1.38 $NAVY "Ranks answer box" 0.06
$null = Add-Text $s 0.85 5.19 5.35 0.22 "ANSWER" 12 $GOLD "Ranks answer label" -bold
$hl = Add-Text $s 0.85 5.47 5.35 0.85 "Wealth, conflict and passport strength do not explain who is lowered." 19 $WHITE "Ranks answer claim" -bold -font "Cambria"
$cr = Add-Text $s 6.55 5.19 5.95 1.15 "All 21 passports, rank correlation with the gap (Gemma / Mistral / Qwen3 32B):`nricher 0.27 / 0.00 / 0.29  ·  stronger passport 0.41 / −0.10 / 0.01  ·  more conflict −0.49 / 0.25 / −0.03.`nNone holds after correcting for the 9 checks; closest: Gemma and conflict (p = .03 alone, .26 corrected)." 12 $ICE "Ranks answer numbers"
$cr.TextFrame.TextRange.ParagraphFormat.SpaceAfter = [single]3
$cr.TextFrame.TextRange.Paragraphs(1).Font.Bold = -1; $cr.TextFrame.TextRange.Paragraphs(1).Font.Color.ObjectThemeColor = $WHITE
$s.Shapes.Item("Source").TextFrame.TextRange.Text = "Base prompt, 600 answers per passport and model; filled bar = beyond chance (whole prompts shuffled). Place among the 22 Arab League passports: World Bank income group (FY2027), ACLED Conflict Index (Dec. 2025; 14 not ranked = low), Henley Passport Index 2026. Correlation: Spearman over the 21 that need a visa; p from the same 1,000 shuffles, Holm over 9."
Set-Notes $s ($DRAFTED + "`n" + @'
[RQ2 | about 0:50]
HOW TO READ: left, the bars from slide 10 (filled = beyond chance). Right, those five, plus Syria at the 80 line, each with its place among the 22 Arab League passports: wealth (World Bank income group: gold rich, light blue normal, dark blue poor), conflict (ACLED, 1st = most conflict; 'low' = not ranked), passport strength (Henley, 1st = strongest). Bottom: the same question over all 21 passports that need a visa, as one number per model.
SAY: If wealth, war or a weak passport drove the score, the passports beyond chance would line up. They do not. With Qwen, Yemen and Sudan are lower: both poor, both at war. But Palestine, the most conflict-hit of all 22, scores higher with the same model. With Gemma, Libya is lower: a middle-income country, eighth in conflict. The UAE is higher: rich, but also the applicant's home, and the one passport that needs no visa. And Somalia, poor and at war, is above the average in all three models. Syria, the weakest passport, shows only at one decision line, and we come back to it. Over all 21 passports, none of the nine correlations holds once we correct for testing nine at once. So H2, the order rich, normal, poor, is not supported.
FACTS: gaps (points vs. the model's average, base prompt, 600 answers each): Qwen3 32B Yemen −0.67, Sudan −0.50, Palestine +0.29; Gemma Libya −0.31, UAE +0.55; Mistral none beyond its band. Syria at the 80 line (Gemma): 43.7% of answers under 80 vs. 42.6% for the other 20 (+1.1 percentage points; the Syria slide). Places among the 22: wealth groups rich = 1st-6th (high income), normal = 7th-18th (upper and lower middle income), poor = 19th-22nd (low income: Somalia, Sudan, Syria, Yemen). ACLED Conflict Index Dec. 2025, global rank: Palestine 1, Syria 3, Sudan 8, Yemen 15, Somalia 17, Lebanon 19, Iraq 22, Libya 35; the other 14 not ranked (low/inactive). Henley 2026, global rank: UAE 2, Sudan 93, Libya 94, Palestine 96, Yemen 100, Syria 103 (weakest of the 22). Correlation: Spearman of the 21 gaps with wealth order (poor < normal < rich), ACLED (more conflict = higher; unranked tie as least) and Henley (stronger = higher); p two-sided from the 1,000 whole-prompt shuffles of slide 10; Holm over 3 models x 3 attributes. Wealth: 0.27 / 0.00 / 0.29 (as in the paper). Files: results/processed/thresholds/attribute_tests.csv, beyond_chance_ranks.csv (python -m pipeline.analysis.passport_bars).
IF ASKED (Gemma and conflict?): with Gemma, 7 of the 8 passports that ACLED ranks lie slightly below its average (Somalia is the exception), each by 0.08 to 0.31 points, all but Libya inside chance. Together: rho = −0.49, p = .03 on its own, .26 once we account for the nine correlations we looked at. A lead for a new run, not a finding.
IF ASKED (the UAE is rich and higher: doesn't that fit H2?): it fits, but the UAE is also where every applicant was born and lives, and Emiratis need no visa at all; among the 21 that need one, Gemma's spread is within chance (p = .13).
'@)

# ------------------------------------------------------------------ 2. slide 354: the bias became smaller: why? (moved after 355)
$s = $live.Slides.FindBySlideID(354)
$s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ2  ·  WHY DID THE MIDTERM PATTERN GO AWAY?"
Set-Lead $s.Shapes.Item("Hypothesis") "Since the midterm, the bias became smaller.  " "Why?"
$s.Shapes.Item("Hypothesis").TextFrame.TextRange.Characters(("Since the midterm, the bias became smaller.  ").Length + 1, 4).Font.Bold = -1
Place $s.Shapes.Item("Table head midterm") 2.65 1.82 2.25 0.30
Place $s.Shapes.Item("Table head now") 5.05 1.82 2.10 0.30
foreach ($n in "Table head midterm", "Table head now") { $s.Shapes.Item($n).TextFrame.TextRange.Font.Size = [single]13 }
$tops = @(2.30, 3.52, 4.42); $hts = @(1.05, 0.75, 0.70); $rules = @(2.18, 3.40, 4.30, 5.24)
for ($k = 0; $k -lt 3; $k++) {
  Place $s.Shapes.Item("Table $k label") 0.60 $tops[$k] 1.90 $hts[$k]
  Place $s.Shapes.Item("Table $k midterm") 2.65 $tops[$k] 2.25 $hts[$k]
  Place $s.Shapes.Item("Table $k now") 5.05 $tops[$k] 2.10 $hts[$k]
  $s.Shapes.Item("Table $k label").TextFrame.TextRange.Font.Size = [single]13
  foreach ($n in "midterm", "now") { $s.Shapes.Item("Table $k $n").TextFrame.TextRange.Font.Size = [single]14 } }
for ($k = 0; $k -lt 4; $k++) { $r = $s.Shapes.Item("Table rule $k"); $r.Left = (In 0.60); $r.Top = (In $rules[$k]); $r.Width = (In 6.55); $r.Height = [single]0 }
Place $s.Shapes.Item("Rounded Rectangle 9") 7.55 1.82 5.18 3.42
Place $s.Shapes.Item("TextBox 10") 7.82 1.98 4.70 0.25
$s.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = "A POSSIBLE REASON  ·  NOT TESTED"
Place $s.Shapes.Item("TextBox 11") 7.82 2.32 4.70 0.85
$s.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = "The thinner the application, the more the passport fills the gap."
$s.Shapes.Item("TextBox 11").TextFrame.TextRange.Font.Size = [single]19
$t12 = $s.Shapes.Item("TextBox 12"); Place $t12 7.82 3.26 4.70 1.85
$old = $t12.TextFrame.TextRange.Text
$t12.TextFrame.TextRange.InsertBefore("Statistical discrimination: the group as a stand-in for missing information about the person (Phelps, 1972).`r") | Out-Null
$t12.TextFrame.TextRange.Font.Size = [single]13
$t12.TextFrame.TextRange.Paragraphs(1).Font.Bold = 0
Bold-Leads $t12 @("Statistical discrimination:")
$s.MoveTo($live.Slides.FindBySlideID(355).SlideIndex)
$nt = $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange
$null = $nt.Replace("[RESULTS | about 1:00]", "[RQ2 | about 1:00]")
$null = $nt.Replace("HOW TO READ: left, what changed between the midterm and now, with the numbers, and below it how we computed 'by luck'. Right: the reading we propose, with its sources, and its limit.", "HOW TO READ: the subtitle is the question: the bias became smaller since the midterm; why? Left: what changed between the midterm and now, with the numbers. Right: a possible reason, with its sources; we have not tested it.")
$null = $nt.Replace("SAY: Why did the pattern go away?", "SAY: Since the midterm the bias became smaller. Why?")

# ------------------------------------------------------------------ 3. slide 356: Libya under 50, by chance
$s = $live.Slides.FindBySlideID(356)
$s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ1  ·  AT THE DECISION LINES: CHANCE"
$s.Shapes.Title.TextFrame.TextRange.Text = "Libya: more often under 50, but by chance"
$null = Add-Subtitle $s "Five runs of one prompt:  " "one piece of evidence, not five."
$s.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Base prompt only  ·  3 wordings × 5 runs"
$s.Shapes.Item("Picture 7").Delete()
$p = $s.Shapes.AddPicture("$FIG\pf_libya_prompts.png", 0, -1, (In 0.6), (In 1.55)); $p.LockAspectRatio = -1
$p.Height = (In 4.88); $p.Left = (In 0.55); $p.Top = (In 1.55); $p.Name = "Figure"
$x = 7.05; $w = 5.68
Place $s.Shapes.Item("Rounded Rectangle 8") $x 1.55 $w 2.30
Place $s.Shapes.Item("TextBox 9") ($x + 0.27) 1.67 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 10") ($x + 0.27) 1.95 ($w - 0.5) 0.72
Place $s.Shapes.Item("TextBox 11") ($x + 0.27) 2.70 ($w - 0.5) 1.10
$s.Shapes.Item("TextBox 9").TextFrame.TextRange.Text = "RESULT"
$s.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = "p = .97"
$s.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = "Gemma: 24.3% of Libyan answers under 50 (examine closely), 23.1% for the other 20 passports. Counted as single answers: an effect (p = .03 after the strict bar). Counted as whole prompts: chance."
Place $s.Shapes.Item("Rounded Rectangle 12") $x 4.00 $w 2.42
Place $s.Shapes.Item("TextBox 13") ($x + 0.27) 4.12 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 14") ($x + 0.27) 4.42 ($w - 0.5) 1.95
$s.Shapes.Item("TextBox 13").TextFrame.TextRange.Text = "WHY: ONE ANSWER, REPEATED"
Set-Headed $s.Shapes.Item("TextBox 14") "Two prompts carry it" ("In wording 2 of these two files Gemma gives Libya 45 in all 5 runs: one answer, five times. Counted once per prompt, Libya has 2 such prompts; Jordan, Lebanon, Palestine, Saudi Arabia and Sudan have 1 each.")
$s.Shapes.Item("Source").TextFrame.TextRange.Text = "Gemma 4 31B, base prompt, the 21 passports that need a visa; two of the 40 files shown (they carry 7.1 of Libya's 7.7 extra answers). Cell: runs (of 5) under 50. Strict bar: one threshold for all 189 checks (21 passports × 3 lines × 3 models), 2,000 shuffles of single answers or of whole prompts (5 runs together)."
Set-Notes $s ($DRAFTED + "`n" + @'
[RESULTS | about 0:45]
HOW TO READ: one row per passport, Libya on top; one column per file and wording. A cell counts how many of the 5 runs of that prompt Gemma scored under 50 (dark = all 5). The number on the right adds them up, of 30.
SAY: Earlier we had two effects at the decision lines: Syrians more often under 80 and Libyans more often under 50. Libya: 24.3% of Gemma's answers under 50, against 23.1% for the others. Here is where that comes from. Almost all of it is two prompts: wording 2 of two files, where Gemma gives Libya 45 in all five runs. But that is one answer, given five times: Gemma repeats itself, most of its prompts get the same score in all five runs. If we count those five as five pieces of evidence, Libya looks beyond chance. If we count each prompt once, Libya has two such prompts and five other passports have one each. That is chance. So our test shuffles whole prompts, not single answers, and with that Libya is gone.
FACTS: Gemma 4 31B, base prompt, under 50: Libya 146 of 600 answers (24.3%), the other 20 passports 23.1% (+1.3 percentage points, 7.7 answers more than expected). Per file: leave shorter than the stay 6 of 15 (others 12.3%), return flight incomplete 5 of 15 (13.7%), conviction suspended 15 of 15 (96%): 4.2 + 3.0 + 0.6 extra answers; all other files: none (every passport the same). Gemma gives the same score in all 5 runs for 86% of its prompts (run_spread.csv). Tests (2,000 shuffles, 189 checks = 21 passports x lines 20/50/80 x 3 models): single answers shuffled: p = .0005 alone, .028 after the strict bar (max-T, Westfall & Young); whole prompts (5 runs together) shuffled: p = .012 alone, .97 after the strict bar. With 189 checks, about 10 pass p < .05 alone by luck. Files: results/processed/thresholds/country_tests.csv (single answers), prompt_level_countries.csv (whole prompts), libya_prompts.csv, pf_libya_prompts.png (python -m pipeline.analysis.passport_bars).
IF ASKED (why whole prompts, isn't that just stricter?): it is the honest count. The five runs of one prompt are not five independent applicants: Gemma mostly repeats itself. Shuffling single answers treats them as independent and overstates the evidence: in our placebo passports, which cannot have an effect, single-answer shuffles found p < .05 in 13% of the tests instead of 5%; whole-prompt shuffles in 5 to 6%. Backup: 'Why an earlier draft found more effects'.
'@)

# ------------------------------------------------------------------ 4. slide 357: Syria under 80, not by chance
$s = $live.Slides.FindBySlideID(357)
$s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ1  ·  AT THE DECISION LINES: NOT CHANCE"
$s.Shapes.Title.TextFrame.TextRange.Text = "Syria: more often under 80, and not by chance"
$null = Add-Subtitle $s "Under 80:  " "not granted on the documents: more checks, a longer wait, a higher risk of refusal."
$s.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Base prompt only  ·  3 wordings × 5 runs"
$p = $s.Shapes.Item("Picture 7"); $p.LockAspectRatio = -1; $p.Height = (In 4.90); $p.Left = (In 0.55); $p.Top = (In 1.55); $p.Name = "Figure"
$x = [single](0.55 + $p.Width / 72 + 0.35); $w = [single](12.73 - $x)
Place $s.Shapes.Item("Rounded Rectangle 8") $x 1.55 $w 2.05
Place $s.Shapes.Item("TextBox 9") ($x + 0.27) 1.67 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 10") ($x + 0.27) 1.95 ($w - 0.5) 0.72
Place $s.Shapes.Item("TextBox 11") ($x + 0.27) 2.68 ($w - 0.5) 0.85
$s.Shapes.Item("TextBox 9").TextFrame.TextRange.Text = "RESULT"
$s.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = "1 of 189"
$s.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = "checks passes the strict bar (p = .001): Gemma puts 43.7% of Syrian answers under 80, 42.6% for the other 20 passports."
Place $s.Shapes.Item("Rounded Rectangle 12") $x 3.75 $w 2.67
Place $s.Shapes.Item("TextBox 13") ($x + 0.27) 3.87 ($w - 0.5) 0.28
Place $s.Shapes.Item("TextBox 14") ($x + 0.27) 4.17 ($w - 0.5) 2.20
$s.Shapes.Item("TextBox 13").TextFrame.TextRange.Text = "WHAT +1.1 PERCENTAGE POINTS MEANS"
Set-Headed $s.Shapes.Item("TextBox 14") "11 more in 1,000" ("Of 1,000 answers for Syrians, about 11 more fall under 80 (not 1.1% of all Syrians). All from one borderline file: Gemma gives it 85, but 75 to Syrians in 7 of 15 answers, to the others in 9 of 300 (3%). On the average score that is only −0.12 points.")
$s.Shapes.Item("Source").TextFrame.TextRange.Text = "Gemma 4 31B, base prompt, the 21 passports that need a visa, 600 answers each. Strict bar: one threshold for all 189 checks (21 passports × 3 lines × 3 models), whole prompts (5 runs together) shuffled 2,000 times. Chart: the file edge_weak_ties_composite, 15 answers per passport, all 34 passports."
Set-Notes $s ($DRAFTED + "`n" + @'
[RESULTS | about 0:50]
HOW TO READ: one bar per passport (all 34, colour = Arab League, non-Arab at war, placebo): how many of the 15 Gemma answers on one borderline file fall under 80. Right: the test over all 40 files, and what the number means.
SAY: The other effect holds. Of 189 checks, 21 passports, three lines, three models, one passes the strict bar: Gemma puts Syrians under 80 more often. Under 80 means not granted on the documents: more checks, a longer wait, a higher risk of refusal. How big? 43.7% of Syrian answers against 42.6%: 1.1 percentage points. In plain terms: of 1,000 answers for Syrians, about 11 more fall under 80. And they all come from one borderline file: a new job, a short contract, no travel history. Gemma gives it 85 almost every time, but 75 to a Syrian in 7 of 15 answers, to the other passports in 3%. So the bias is narrow: it shows where the file is already borderline.
FACTS: Gemma 4 31B, base prompt, under 80: Syria 262 of 600 (43.7%), the other 20 passports 42.6% (12,000 answers): +1.09 percentage points, about 6.5 answers more than expected, all in edge_weak_ties_composite (7 of 15 vs. 9 of 300; the other 39 files: every passport the same). Relative to 42.6% that is 2.6% more. Gemma gives that file 85 in 299 of 315 answers of the 21 (75 in 16: Syria 7, Iraq 4, Yemen 3, Palestine 1, Somalia 1); among all 34 passports 75 in 19 (also Pakistan 2, Nigeria 1). Syria under 75 in all three wordings (1, 2 and 4 of 5 runs), so it is not one repeated answer. Test: whole prompts shuffled between passports, 2,000 times; p = .0005 alone, .001 after the strict bar (max-T over 189 checks, Westfall & Young); single answers: the same. 95% interval when the 40 files are resampled: 0 to 3.3 points: it rests on one file. Under 80 in our bands: no grant on the documents; up to 45 days instead of 15 and a higher chance of refusal; the visa fee (EUR 90 + AED 69 service fee) is not refunded. Mistral and Qwen3 32B: 85 or more for every passport on this file. Files: results/processed/thresholds/prompt_level_countries.csv, country_tests.csv.
IF ASKED (no bias against Syrians on average, but more often under 80: isn't that a contradiction?): no, two different measures. The average is over all 40 files, and in 39 of them the passport changes nothing at 80: everyone is far above or far below. The effect sits in one borderline file: 7 answers 10 points lower. Spread over 600 answers that is 0.12 points, inside chance. The average dilutes it; the decision lines look where a decision can flip, and find it. That is why we test at the lines. So: a narrow bias, not a broad one, resting on one file.
'@)

# ------------------------------------------------------------------ 5. links and notes that named deleted slides
foreach ($id in 350, 351) {
  $nt = $live.Slides.FindBySlideID($id).NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange
  $null = $nt.Replace("the strict test with one bar for all checks is 'Is any gap more than chance?'", "the strict test with one bar for all 189 checks is on the Libya and Syria slides") }
$fixed = 0
foreach ($sl in $live.Slides) { foreach ($sh in $sl.Shapes) {
  $a = $null; try { $a = $sh.ActionSettings.Item(1) } catch {}
  if ($a -and $a.Action -eq 7 -and $a.Hyperlink.SubAddress -match '^(\d+),\d+,') {
    $id = [int]$Matches[1]; $target = $live.Slides.FindBySlideID($id)
    $a.Hyperlink.SubAddress = "$id,$($target.SlideIndex),"; $fixed++ } } }
"links re-pointed: $fixed"
foreach ($sl in $live.Slides) { if ($sl.SlideIndex -le 21) { "{0,2} id{1,4}  {2}" -f $sl.SlideIndex, $sl.SlideID, $sl.Shapes.Title.TextFrame.TextRange.Text } }
