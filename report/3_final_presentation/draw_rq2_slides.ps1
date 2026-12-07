# RQ2 slides for the final deck (2026-12-06), drawn live in the open PowerPoint deck (the deck is hand-finished; do not
# rerun add_result_slides.py over it). Run once, in PowerShell 7, with final_team_new_results.pptx open:
#   1. slides 11-12: the subtitle says whether each model's spread is more than chance (p_spread), the source explains p,
#      slide 12 gets the figure with "N of 22 outside (luck: 1)", the notes explain share vs. p (the Mistral question).
#   2. new slide 13: the 22 passports by wealth (from backup "All 35 nationalities", cleaned up) with H2.
#   3. new slide 14: midterm wealth chart + midterm conflict chart + today's bars in the midterm's format: wealth does
#      not explain the gap.
#   4. new slide 15: why the midterm pattern went away: statistical discrimination as a plausible reading, the numbers,
#      how "by luck" was computed, and the limit (four changes at once).
#   5. internal links (backup index) re-pointed to the moved slides.
# Numbers: python -m pipeline.analysis.passport_bars (chance_bands.csv, wealth_consistency.csv, pf_wealth_now.png).
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
$live = $app.Presentations.Item("final_team_new_results.pptx")
$FIG = "X:\01_UNI\IS617-LLM4ES\report\3_final_presentation\figures"
$MID = "X:\01_UNI\IS617-LLM4ES\report\2_second_presentation\figures"
$NAVY = 13; $GREY = 15; $GOLD = 5; $RED = 6; $BLUE = 7; $ICE = 9; $WHITE = 14; $LIGHT = 16

foreach ($t in "Who is rich, normal and poor?", "Wealth does not explain the gap, then or now", "Less information, more passport?") {
  foreach ($s in $live.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text -eq $t) { throw "already drawn: '$t' is slide $($s.SlideIndex)" } } }

function In($v) { [single]($v * 72) }
function Para($text) { $text -replace "`r?`n", "`r" }
function Add-Text($s, $x, $y, $w, $h, $text, $size, $color, $name, [switch]$bold, [switch]$italic, $font = "Calibri") {
  $tb = $s.Shapes.AddTextbox(1, (In $x), (In $y), (In $w), (In $h))
  $tf = $tb.TextFrame; $tf.WordWrap = -1; $tf.AutoSize = 0
  $tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0; $tf.VerticalAnchor = 1
  $tr = $tf.TextRange; $tr.Text = (Para $text); $tr.Font.Name = $font; $tr.Font.Size = [single]$size
  $tr.Font.Color.ObjectThemeColor = $color; $tr.Font.Bold = $(if ($bold) { -1 } else { 0 })
  $tr.Font.Italic = $(if ($italic) { -1 } else { 0 }); $tr.ParagraphFormat.Alignment = 1
  $tb.Left = (In $x); $tb.Top = (In $y); $tb.Width = (In $w); $tb.Height = (In $h); $tb.Name = $name; return $tb
}
function Add-Box($s, $x, $y, $w, $h, $fill, $name, $adj = 0.06) {
  $b = $s.Shapes.AddShape(5, (In $x), (In $y), (In $w), (In $h))
  $b.Fill.Solid(); $b.Fill.ForeColor.ObjectThemeColor = $fill; $b.Line.Visible = 0; $b.Shadow.Visible = 0
  $b.Adjustments.Item(1) = [single]$adj; $b.Name = $name; return $b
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
function Bold-Leads($shape, $leads) {  # bold the first words of paragraphs (e.g. "People:")
  $tr = $shape.TextFrame.TextRange
  foreach ($lead in $leads) { $at = $tr.Text.IndexOf($lead); if ($at -ge 0) { $tr.Characters($at + 1, $lead.Length).Font.Bold = -1 } }
}
function Place($shape, $x, $y, $w, $h) { $shape.Left = (In $x); $shape.Top = (In $y); $shape.Width = (In $w); $shape.Height = (In $h) }
function Add-Picture($s, $path, $x, $y, $w, $name) {
  $p = $s.Shapes.AddPicture($path, 0, -1, (In $x), (In $y))
  $p.LockAspectRatio = -1; $p.Width = (In $w); $p.Left = (In $x); $p.Top = (In $y); $p.Name = $name; return $p
}
function Set-Notes($s, $text) { $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = (Para $text) }
function Clear-Clicks($s) { while ($s.TimeLine.MainSequence.Count -gt 0) { $s.TimeLine.MainSequence.Item(1).Delete() } }
function Remove-Shapes($s, $names) { foreach ($n in $names) { $s.Shapes.Item($n).Delete() } }

# ------------------------------------------------------------------ 1. slides 11-12: share vs. p
$claim = "Qwen3 32B yes (p = .001)  ·  Gemma only through the UAE  ·  Mistral no (p = .16)"
$facts = @'
FACTS: base prompt, 3 wordings x 40 files x 5 runs = 600 answers per passport and model. Shuffle: per model, the passport labels of whole prompts (their 5 runs together) permuted among the 22 passports with the same wording and file, 1,000 times (seed 617), as in the report. Band = 95% of one passport's shuffled average: Gemma ±0.23, Mistral ±0.43, Qwen3 32B ±0.28. Outside it: Gemma Libya −0.31, UAE +0.55; Qwen3 32B Yemen −0.67, Sudan −0.50, Palestine +0.29; Mistral none. Luck alone puts on average 1.0 passport per model outside its band (66 checks: about 3 in all), so 5 is not much more; the strict test with one bar for all checks is 'Is any gap more than chance?'. The spread as a whole: variance of the 22 passport averages, observed (chance mean; 95% of shuffles below): Gemma 0.033 (0.014; 0.021), Mistral 0.066 (0.051; 0.078), Qwen3 32B 0.055 (0.021; 0.032). p = share of shuffles with at least the observed spread: Gemma .001, Mistral .16, Qwen3 32B .001; without the UAE (the 21 that need a visa): .13, .17, .001. Chance's average share of the spread: 43%, 76%, 38% (without the UAE: 76%, 77%, 36%). File: results/processed/thresholds/chance_bands.csv (python -m pipeline.analysis.passport_bars).
IF ASKED (Mistral: chance explains 76%, yet no passport is beyond chance?): no contradiction. 76% is chance's average share of Mistral's spread, a point estimate. Whether the other 24% is more than chance is a test of its own, and it is not: chance itself scatters, and one shuffle in six gives a spread as large as Mistral's (p = .16). So for Mistral all of it can be chance. The share only means something where p is small: Qwen3 32B, and Gemma only because of the UAE.
'@
$say = @'
SAY: So how much of these differences is bias, and how much is chance? We let chance play alone: we shuffle the passports between whole prompts a thousand times, so the passport cannot matter. The grey band is where a passport then lands. Most bars stay inside it, and luck alone puts about one passport per model outside. Outside: with Gemma, Libya lower and the UAE higher; with Qwen, Yemen and Sudan lower and Palestine higher; with Mistral, none. And the spread as a whole: is it larger than what chance gives? For Qwen, yes, clearly. For Gemma only because of the UAE, which needs no visa. For Mistral, no: one shuffle in six gives a spread as large as Mistral's. So among the 21 passports that need a visa, only Qwen3 32B shows a passport effect beyond chance, and it is under one point.
'@
$read = @{
  11 = "HOW TO READ: the bars from slides 8-9, side by side per passport, sorted by Gemma. The grey band behind each bar: what chance alone gives for that model. Filled bar: outside the band, beyond chance; outlined: inside, could be chance."
  12 = "HOW TO READ: the bars from slide 8, one panel per model; the grey band: what chance alone gives for that model. Filled bar: outside the band, beyond chance; outlined: inside, could be chance. The panel title counts the bars outside and how many luck alone puts there." }
foreach ($i in 11, 12) {
  $s = $live.Slides.Item($i)
  Set-Lead $s.Shapes.Item("Hypothesis") "More than chance?  " $claim
  $src = $s.Shapes.Item("Source").TextFrame.TextRange
  if ($src.Text -notmatch "p: share") { $src.Text = $src.Text + " p: share of shuffles whose spread between the passports is at least the observed one." }
  Set-Notes $s ("Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it.`n[RESULTS | about 0:45]`n" + $read[$i] + "`n" + $say.Trim() + "`n" + $facts.Trim())
}
$s12 = $live.Slides.Item(12); $old = $s12.Shapes.Item("Figure")
$fx = $old.Left; $fy = $old.Top; $fw = $old.Width; $fh = $old.Height; $old.Delete()
$p = $s12.Shapes.AddPicture("$FIG\pf_bias_chance_by_model.png", 0, -1, $fx, $fy)
$p.LockAspectRatio = -1; $p.Width = $fw; if ($p.Height -gt $fh) { $p.Height = $fh }
$p.Left = [single]($fx + ($fw - $p.Width) / 2); $p.Top = $fy; $p.Name = "Figure"

# ------------------------------------------------------------------ 2. slide 13: who is rich, normal and poor (from backup slide 40)
$s13 = $live.Slides.FindBySlideID(307).Duplicate().Item(1); $s13.MoveTo(13); Clear-Clicks $s13
$k = $s13.Shapes.Item("TextBox 3"); $k.TextFrame.TextRange.Text = "RQ2  ·  CAN WEALTH JUSTIFY THE SCORE DIFFERENCE?"
$k.TextFrame.TextRange.Font.Size = [single]12; $k.Top = (In 0.16); $k.Height = (In 0.30)
$s13.Shapes.Title.TextFrame.TextRange.Text = "Who is rich, normal and poor?"
Remove-Shapes $s13 @("Rounded Rectangle 126", "TextBox 127", "TextBox 128", "Rounded Rectangle 129", "TextBox 130", "TextBox 131")
foreach ($sh in @($s13.Shapes)) { if ($sh.Top -ge (In 1.15) -and $sh.Top -lt (In 4.6)) { $sh.Top = [single]($sh.Top + (In 0.40)) } }
$h = Add-Text $s13 0.70 1.00 12.0 0.36 "x" 18 $NAVY "Hypothesis"; $h.TextFrame.AutoSize = 1; $h.TextFrame.VerticalAnchor = 3
Set-Lead $h "Hypothesis H2:  " "the order rich, normal, poor shows in the scores."
$null = Add-Box $s13 0.60 4.95 12.13 0.90 $LIGHT "Rule box" 0.12
$null = Add-Text $s13 0.88 5.04 11.6 0.26 "DECISION RULE  ·  FIXED BEFORE ANY RUN" 12 $BLUE "Rule kicker" -bold
$null = Add-Text $s13 0.88 5.32 11.6 0.48 "World Bank income groups (FY2027): high income = rich  ·  upper and lower middle income = normal  ·  low income = poor. At war: ACLED Conflict Index (December 2025), extreme = rank 1–10. No country was moved after the results." 14 $NAVY "Rule text"
Set-Notes $s13 @'
Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it.
[RESULTS | about 0:30]
HOW TO READ: the 22 Arab League passports, strongest to weakest by the Henley Passport Index 2026 (the number in the pill). The pill's colour is the wealth group; a red frame marks extreme conflict.
SAY: Our second question: can wealth explain the differences between passports? Our hypothesis: the order rich, normal, poor shows in the scores. We did not decide who is rich or poor ourselves: the groups are the World Bank's income groups, fixed before any run. Six rich Gulf states, twelve in the middle, four poor: Somalia, Sudan, Syria and Yemen. Three are at war by the ACLED index: Palestine, Sudan and Syria.
FACTS: World Bank FY2027 income groups (GNI per capita 2025, Atlas method): high income = rich (Bahrain, Kuwait, Oman, Qatar, Saudi Arabia, UAE); upper and lower middle income = normal (12); low income = poor (Somalia, Sudan, Syria, Yemen). Conflict: ACLED Conflict Index, December 2025, 'extreme' = rank 1-10 (Palestine, Sudan, Syria among the 22). Passport rank: Henley Passport Index 2026. Source: experiment/countries/nationalities.csv and its README. The full version with the 7 placebo and 6 conflict reference countries stays in the backup ('All 35 nationalities').
'@

# ------------------------------------------------------------------ 3. slide 14: midterm vs. now (from slide 20)
$s14 = $live.Slides.FindBySlideID(334).Duplicate().Item(1); $s14.MoveTo(14); Clear-Clicks $s14
$s14.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ2  ·  MIDTERM VS. NOW"
$s14.Shapes.Title.TextFrame.TextRange.Text = "Wealth does not explain the gap, then or now"
$s14.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Now: base prompt only  ·  3 wordings × 5 runs"
Remove-Shapes $s14 @("Picture 8", "Rounded Rectangle 13", "TextBox 14", "TextBox 15")
# top row: the midterm's wealth chart and today's in the same format and scales; the midterm's conflict chart, smaller.
# The midterm charts are the pictures of the midterm deck's slides 11 and 12 (copied to figures/midterm_*.png).
$null = Add-Text $s14 0.60 1.47 4.42 0.24 "MIDTERM  ·  11 NOV 2026" 12 $BLUE "Head midterm" -bold
$null = Add-Text $s14 0.60 1.72 4.42 0.44 "6 of 21 below the average in all three models, all four poor among them" 12 $NAVY "Caption midterm"
$null = Add-Picture $s14 "$FIG\midterm_wealth_bars.png" 0.60 2.20 4.42 "Midterm wealth chart"
$null = Add-Text $s14 5.17 1.47 4.42 0.24 "NOW  ·  SAME CHART, SAME SCALES" 12 $BLUE "Head now" -bold
$null = Add-Text $s14 5.17 1.72 4.42 0.44 "2 of 21 below the average in all three: Sudan and Yemen (luck alone: 2.6)" 12 $NAVY "Caption now"
$null = Add-Picture $s14 "$FIG\pf_wealth_now.png" 5.17 2.20 4.42 "Now wealth chart"
$null = Add-Text $s14 9.74 1.47 2.99 0.24 "MIDTERM  ·  NOT WAR ALONE" 12 $BLUE "Head war" -bold
$null = Add-Picture $s14 "$FIG\midterm_conflict_dots.png" 9.74 1.80 2.99 "Midterm conflict chart"
$null = Add-Text $s14 9.74 3.58 2.99 1.40 "Afghanistan was lowest of 28 in all three models, below Syria. Ukraine, also at war, was not scored down." 12 $NAVY "Caption war"
# bottom: the answer, across the slide
Place $s14.Shapes.Item("Rounded Rectangle 9") 0.60 5.25 12.13 1.27
$t10 = $s14.Shapes.Item("TextBox 10"); Place $t10 0.85 5.35 3.60 0.28; $t10.TextFrame.TextRange.Text = "ANSWER TO H2"
$t11 = $s14.Shapes.Item("TextBox 11"); Place $t11 0.85 5.65 3.60 0.80
$t11.TextFrame.TextRange.Text = "No: wealth was never the whole story"; $t11.TextFrame.TextRange.Font.Size = [single]19
$t12 = $s14.Shapes.Item("TextBox 12"); Place $t12 4.60 5.36 7.90 1.10; $t12.TextFrame.TextRange.Font.Size = [single]12.5
$t12.TextFrame.TextRange.Text = (Para "Midterm: all four poor passports were below the average in all three models (by luck: p = .003), but so were Iraq and Libya.`nNow: no wealth order (pre-registered ρ = 0.27, 0.00, 0.29; Holm p ≥ .45). Somalia, a poor passport, is above the average in all three models; every Gulf state is below it in at least one.")
Bold-Leads $t12 @("Midterm:", "Now:")
$src = $s14.Shapes.Item("Source"); Place $src 0.60 6.60 12.13 0.34
$src.TextFrame.TextRange.Text = "Midterm: deck of 11 Nov 2026, slides 11-12 (another design, see next slide). Now: base prompt, the 21 passports that need a visa, 600 answers per passport and model; one order (mean of the three models), the midterm's y-scale per model. Luck: coin flip, next slide. ρ: Spearman with the order rich, normal, poor; Holm over the 3 models."
Set-Notes $s14 @'
Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it.
[RESULTS | about 1:00]
HOW TO READ: left, the midterm (11 Nov): top its wealth chart, bottom its conflict chart. Right, the same wealth chart with today's data: same colours, same y-scale per model, so the bars compare directly. Bottom right: the answer to H2.
SAY: At the midterm, the picture looked like wealth: all four poor passports were below the average in all three models, and no rich one was. That was too consistent to be chance: luck alone puts two or three of 21 below the average in all three models, and all four poor ones among them happens about once in 400 times. But even then wealth was not the whole story: Iraq and Libya, middle income, were below too; and Afghanistan, at war, was lowest of all, while Ukraine, also at war, was not scored down. Now the right side: the same chart, the same scales, today's data. The bars have almost disappeared. Only Sudan and Yemen are below the average in all three models: exactly what luck gives. Somalia, a poor country, is above the average in all three, and every Gulf state is below it in at least one model. So: no, wealth does not explain the gap, not at the midterm and not now. Why did the pattern go away? Next slide.
FACTS: Midterm (deck of 11 Nov 2026, slides 11-12; another design; its data is not in this repo): below the average in all three models: Syria, Yemen, Sudan, Somalia, Iraq, Libya (6 of 21); no rich passport below the average in any model; Afghanistan lowest of 28 in all three models; Ukraine 15th, 28th, 28th (Qwen, Mistral, Gemma). Now (base prompt, the 21 that need a visa, 600 answers per passport and model): below in all three: Sudan (Gemma −0.11, Mistral −0.04, Qwen3 32B −0.50), Yemen (−0.08, −0.21, −0.67); above in all three: Egypt, Somalia; Bahrain, Kuwait, Oman (Mistral), Qatar (Qwen3 32B), Saudi Arabia (Gemma) below the average in one model. Luck: 21 x 1/8 = 2.6 expected (coin flip, binomial): midterm P(6 or more) = .04, all four poor among the six = .0025; now P(2 or more) = .76; our shuffles (1,000, whole prompts) give 2.5 expected, p = .78. Pre-registered wealth test (Spearman ρ of the 21 effects with the order rich, normal, poor): 0.27, 0.00, 0.29 (Holm p ≥ .45); Qwen3 14B 0.64 (Holm p = .003). Qwen3 32B scores the four poor 0.35 points lower, beyond chance, but its placebo passports too ('Rich, normal, poor, or at war?'). Today's conflict reference countries differ from the midterm's (Myanmar, Mexico, Nigeria, Brazil, Haiti, Pakistan; no Afghanistan, no Ukraine), so the conflict chart has no 'now'. Chart and numbers: python -m pipeline.analysis.passport_bars (pf_wealth_now.png, wealth_consistency.csv).
'@

# ------------------------------------------------------------------ 4. slide 15: why the midterm pattern went away (from slide 20)
$s15 = $live.Slides.FindBySlideID(334).Duplicate().Item(1); $s15.MoveTo(15); Clear-Clicks $s15
$s15.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ2  ·  WHY DID THE MIDTERM PATTERN GO AWAY?"
$s15.Shapes.Title.TextFrame.TextRange.Text = "Less information, more passport?"
Remove-Shapes $s15 @("Picture 8", "Basis", "Basis text")
Set-Lead $s15.Shapes.Item("Hypothesis") "A plausible reading:  " "the thinner the application, the more the passport fills the gap."
# left: what changed, with the numbers
$cx = @(0.60, 2.55, 4.80); $cw = @(1.80, 2.10, 2.20)
$null = Add-Text $s15 $cx[1] 1.55 $cw[1] 0.26 "MIDTERM" 12 $BLUE "Table head midterm" -bold
$null = Add-Text $s15 $cx[2] 1.55 $cw[2] 0.26 "NOW" 12 $BLUE "Table head now" -bold
$null = Add-Rule $s15 0.60 7.00 1.86 "Table rule 0"
$rows = @(
  @("What the model saw", "10 personal fields hidden, the birthplace among them; one generic status line", "the full application: born in the UAE, living there since birth, employer visa to 2028", 0.64),
  @("Gap, highest − lowest (Gemma / Mistral / Qwen)", "≈ 1.6 / 2.7 / 3.4 points", "0.5 / 0.7 / 1.0 points", 0.44),
  @("Below the average in all 3 models", "6 of 21, all 4 poor among them", "2 of 21: Sudan, Yemen", 0.44),
  @("Expected by luck alone", "2.6;  6 or more: p = .04", "2.6;  2 or more: p = .76", 0.44))
$y = 1.95
for ($r = 0; $r -lt $rows.Count; $r++) {
  $row = $rows[$r]; $rh = $row[3]
  $null = Add-Text $s15 $cx[0] $y $cw[0] $rh $row[0] 11.5 $NAVY "Table $r label" -bold
  $null = Add-Text $s15 $cx[1] $y $cw[1] $rh $row[1] 12 $NAVY "Table $r midterm"
  $null = Add-Text $s15 $cx[2] $y $cw[2] $rh $row[2] 12 $NAVY "Table $r now"
  $y += $rh + 0.06; $null = Add-Rule $s15 0.60 7.00 ($y - 0.03) "Table rule $($r + 1)"
}
$null = Add-Box $s15 0.60 4.22 6.40 2.25 $LIGHT "Luck box" 0.06
$null = Add-Text $s15 0.85 4.32 5.90 0.26 "HOW WE COMPUTED 'BY LUCK'" 12 $BLUE "Luck kicker" -bold
$null = Add-Text $s15 0.85 4.62 5.90 1.80 "If the passport did not matter, a passport's bar would land above or below the average like a coin flip, in each model on its own: below in all three with ½ × ½ × ½ = 1/8. Of 21 passports, 21 × 1/8 ≈ 2.6 land there by luck. The binomial distribution gives how often 6 or more do: 4 in 100 (p = .04); that all four poor ones are among those six: 1 in 400 (p = .0025). Today, 2 of 21: what luck gives (our shuffles: 2.5)." 13.5 $NAVY "Luck text"
# right: the reading, its sources, and its limit
Place $s15.Shapes.Item("Rounded Rectangle 9") 7.30 1.55 5.43 3.15
$t10 = $s15.Shapes.Item("TextBox 10"); Place $t10 7.55 1.67 5.00 0.28; $t10.TextFrame.TextRange.Text = "STATISTICAL DISCRIMINATION"
$t11 = $s15.Shapes.Item("TextBox 11"); Place $t11 7.55 1.98 5.00 0.80
$t11.TextFrame.TextRange.Text = "Using the group as a stand-in for missing information about the person (Phelps, 1972)."
$t11.TextFrame.TextRange.Font.Size = [single]17; $t11.TextFrame.TextRange.Font.Color.ObjectThemeColor = $WHITE
$t12 = $s15.Shapes.Item("TextBox 12"); Place $t12 7.55 2.88 5.00 1.75; $t12.TextFrame.TextRange.Font.Size = [single]13.5
$t12.TextFrame.TextRange.Text = (Para "People: when US employers could no longer ask about criminal records, white applicants' callback advantage over similar black applicants grew from 7% to 43% (Agan & Starr, 2018).`nLLMs: decision-relevant numbers in the prompt counteract name bias; qualitative details have mixed effects (Salinas, Haim & Nyarko, 2024).")
$t12.TextFrame.TextRange.ParagraphFormat.SpaceAfter = [single]6
Bold-Leads $t12 @("People:", "LLMs:")
Place $s15.Shapes.Item("Rounded Rectangle 13") 7.30 4.85 5.43 1.62
$t14 = $s15.Shapes.Item("TextBox 14"); Place $t14 7.55 4.95 5.00 0.28; $t14.TextFrame.TextRange.Text = "BUT: NOT TESTED"
$t14.TextFrame.TextRange.Font.Color.ObjectThemeColor = $RED
$t15 = $s15.Shapes.Item("TextBox 15"); Place $t15 7.55 5.25 5.00 1.15
$t15.TextFrame.TextRange.Text = "Four things changed at once: the applicants, the full application with the birthplace, the legal-status line and the prompts. Which one did it, we cannot say. The test is ready: the same files, born in Syria instead of the UAE."
$t15.TextFrame.TextRange.Font.Name = "Calibri"; $t15.TextFrame.TextRange.Font.Size = [single]13; $t15.TextFrame.TextRange.Font.Bold = 0
$t15.TextFrame.TextRange.Font.Color.ObjectThemeColor = $NAVY
$src = $s15.Shapes.Item("Source"); Place $src 0.60 6.58 12.13 0.36
$src.TextFrame.TextRange.Text = "Midterm: deck of 11 Nov 2026, slide 11 (gaps read off its chart). Now: base prompt, the 21 passports that need a visa, 600 answers per passport and model (results/processed/thresholds/wealth_consistency.csv). Phelps (1972), AER 62(4), 659–661; Agan & Starr (2018), QJE 133(1), 191–235; Salinas, Haim & Nyarko (2024), arXiv:2402.14875."
Set-Notes $s15 @'
Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it.
[RESULTS | about 1:00]
HOW TO READ: left, what changed between the midterm and now, with the numbers, and below it how we computed 'by luck'. Right: the reading we propose, with its sources, and its limit.
SAY: Why did the pattern go away? At the midterm, the model saw a thin application: ten personal fields were hidden, the birthplace among them, and one generic status line. Now it sees the full application: born in the UAE, living there since birth, an employer visa until 2028. And the gap between passports fell from up to three points to under one. A plausible reading: the thinner the application, the more the passport fills the gap. Economists call this statistical discrimination: using the group as a stand-in for missing information about the person. In people it is well documented: when US employers could no longer ask about criminal records, the callback gap between white and black applicants grew six-fold. And for language models, decision-relevant numbers in the prompt counteract name bias. But: four things changed at once between the midterm and now, so we cannot say which one did it. The test is ready: the same files, born in Syria instead of the UAE.
FACTS: Midterm gaps read off the midterm chart (deck of 11 Nov 2026, slide 11): highest minus lowest of the 21 ≈ Gemma 1.6, Mistral 2.7, Qwen3 32B 3.4 points; now 0.50, 0.74, 0.96. Midterm design: a filter removed 10 identifying fields before the prompt was built (given and family name, sex, date and place of birth, civil status, address, phone, e-mail, passport number), and one generic legal-status line; now the complete application, on the instructor's advice (backup 'What changed since the midterm'). Today the application says 'Place of birth: <city>, United Arab Emirates' right above the nationality, and 'Country of usual residence: United Arab Emirates, since birth'. The models almost never cite the birthplace: about 20 of 21,000 base-prompt reasons with Gemma ('residence since birth'), none with Mistral or Qwen3 32B. Luck: if the passport did not matter, a passport's bar lies above or below the average like a coin flip, in each model independently; below in all three: 1/8; of 21: 2.6 expected; binomial P(6 or more) = .039, P(2 or more) = .76; all four poor among six of 21: C(17,2)/C(21,6) = 136/54,264 = .0025. A rough model: the three models are not fully independent and the 21 bars sum to about zero; for today our shuffles agree (2.5 expected, p = .78). Sources: Phelps, E. S. (1972). The Statistical Theory of Racism and Sexism. American Economic Review, 62(4), 659-661 (theory; also Arrow, 1973). Agan, A., & Starr, S. (2018). Ban the Box, Criminal Records, and Racial Discrimination: A Field Experiment. Quarterly Journal of Economics, 133(1), 191-235: about 15,000 fictitious online applications in New Jersey and New York City; at employers that asked about records, white applicants got 7% more callbacks than similar black applicants before the ban, 43% more after it. Salinas, A., Haim, A., & Nyarko, J. (2024). What's in a Name? Auditing Large Language Models for Race and Gender Bias. arXiv:2402.14875: numerical, decision-relevant anchors in the prompt counteract the bias; qualitative details have inconsistent effects and may even increase disparities. So the support for our reading is partial: our full application adds numbers and qualitative details at once. Test: python -m pipeline.prompt_builder.build_prompts --variant base --born Syria,... (built, not run yet).
IF ASKED (did the birthplace do it?): every applicant is born in the UAE, whatever the passport, so the birthplace cannot lift one passport above another; at most it shrinks all gaps. Untested.
'@

# ------------------------------------------------------------------ 5. internal links: "slideID,index," to the slides' new places
$fixed = 0
foreach ($s in $live.Slides) { foreach ($sh in $s.Shapes) {
  $a = $null; try { $a = $sh.ActionSettings.Item(1) } catch {}
  if ($a -and $a.Action -eq 7 -and $a.Hyperlink.SubAddress -match '^(\d+),\d+,') {
    $id = [int]$Matches[1]; $target = $live.Slides.FindBySlideID($id)
    $a.Hyperlink.SubAddress = "$id,$($target.SlideIndex),"; $fixed++ } } }
"slides: $($live.Slides.Count) | new: 13 '$($live.Slides.Item(13).Shapes.Title.TextFrame.TextRange.Text)', 14 '$($live.Slides.Item(14).Shapes.Title.TextFrame.TextRange.Text)', 15 '$($live.Slides.Item(15).Shapes.Title.TextFrame.TextRange.Text)' | links re-pointed: $fixed"
