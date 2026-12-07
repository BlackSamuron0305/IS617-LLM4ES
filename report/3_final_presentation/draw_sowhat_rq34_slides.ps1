# Slides added 2026-12-06 (late), drawn live in the open PowerPoint deck (hand-finished; do not rerun
# add_result_slides.py over it). Run once, in PowerShell 7, with final_team_new_results.pptx open:
#   1. after the RQ1 bars (slide ID 348): how far apart the 5 runs of one prompt lie (pf_runs_dots.png).
#   2. before "Four bands" (ID 345): divider "So what? What do these scores actually mean?"
#   3. after "Four bands": where the answers of two cases beyond chance land in the bands (pf_cases_bands.png).
#   4. "Do the reasons give the passport away?" (ID 333): scores over all 15 answers, not one call.
#   5. after "The average hides the bias" (ID 358): RQ3, the rule sentences (pf_rules.png) and every prompt version
#      (pf_variants.png); the reasons by passport (pf_reasons.png; exploratory, as RQ4 on slide 3 is the cost).
#   6. internal links re-pointed.
# Numbers: python -m pipeline.analysis.deck_extras (runs_by_kind.csv, reasons_by_code.csv, reasons_cases.csv),
# prompt_level_variants.csv and prompt_level_rules.csv (python -m pipeline.analysis.prompt_level).
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
$live = $app.Presentations.Item("final_team_new_results.pptx")
$FIG = "X:\01_UNI\IS617-LLM4ES\report\3_final_presentation\figures"
$NAVY = 13; $GREY = 15; $GOLD = 5; $BLUE = 7; $ICE = 9; $WHITE = 14
$DRAFTED = "Drafted by Claude Code at Laith's request (2026-12-06); the team rewrites it or declares it."
foreach ($t in "Same prompt, five runs: how far apart?", "Can one sentence make the gap smaller?") {
  foreach ($s in $live.Slides) { if ($s.Shapes.HasTitle -and $s.Shapes.Title.TextFrame.TextRange.Text -eq $t) { throw "already drawn: '$t' is slide $($s.SlideIndex)" } } }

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
function Move-Before($s, $id) { $t = $live.Slides.FindBySlideID($id).SlideIndex; if ($s.SlideIndex -gt $t) { $s.MoveTo($t) } else { $s.MoveTo($t - 1) } }

# A slide with a figure on the left and two boxes on the right, from a copy of the Syria slide (ID 357), placed after
# slide $afterId. The figure keeps its proportions: at most 4.85 in high and $maxW wide.
function New-FigSlide($afterId, $png, $maxW, $kicker, $title, $lead, $claim, $basis, $source) {
  $s = $live.Slides.FindBySlideID(357).Duplicate().Item(1)
  Move-After $s $afterId; Clear-Clicks $s
  $s.Shapes.Item("Figure").Delete()
  $p = $s.Shapes.AddPicture($png, 0, -1, (In 0.55), (In 1.55)); $p.LockAspectRatio = -1; $p.Name = "Figure"
  $p.Height = (In 4.85); if ($p.Width -gt (In $maxW)) { $p.Width = (In $maxW) }
  $p.Left = (In 0.55); $p.Top = [single]((In 1.55) + ((In 4.85) - $p.Height) / 2)
  $x = [single](0.55 + $p.Width / 72 + 0.35); $w = [single](12.73 - $x)
  Place $s.Shapes.Item("Rounded Rectangle 8") $x 1.55 $w 2.10
  Place $s.Shapes.Item("TextBox 9") ($x + 0.27) 1.67 ($w - 0.5) 0.28
  Place $s.Shapes.Item("TextBox 10") ($x + 0.27) 1.95 ($w - 0.5) 0.72
  Place $s.Shapes.Item("TextBox 11") ($x + 0.27) 2.68 ($w - 0.5) 0.92
  Place $s.Shapes.Item("Rounded Rectangle 12") $x 3.80 $w 2.62
  Place $s.Shapes.Item("TextBox 13") ($x + 0.27) 3.92 ($w - 0.5) 0.28
  Place $s.Shapes.Item("TextBox 14") ($x + 0.27) 4.22 ($w - 0.5) 2.12
  $s.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = $kicker
  $s.Shapes.Title.TextFrame.TextRange.Text = $title
  Set-Lead $s.Shapes.Item("Hypothesis") $lead $claim
  $s.Shapes.Item("Basis text").TextFrame.TextRange.Text = $basis
  $s.Shapes.Item("Source").TextFrame.TextRange.Text = $source
  return $s
}
function Set-Boxes($s, $label1, $big, $text1, $label2, $head2, $body2) {
  $s.Shapes.Item("TextBox 9").TextFrame.TextRange.Text = $label1
  $s.Shapes.Item("TextBox 10").TextFrame.TextRange.Text = $big
  $s.Shapes.Item("TextBox 11").TextFrame.TextRange.Text = $text1
  $s.Shapes.Item("TextBox 13").TextFrame.TextRange.Text = $label2
  Set-Headed $s.Shapes.Item("TextBox 14") $head2 $body2
}
$BASE = "Base prompt only  ·  3 wordings × 5 runs"

# ------------------------------------------------------------------ 1. run noise, after the RQ1 bars
$s = New-FigSlide 348 "$FIG\pf_runs_dots.png" 7.0 "RQ1  ·  HOW STABLE IS ONE ANSWER?" "Same prompt, five runs: how far apart?" "Asking the same thing again:  " "Mistral's score moves by 10 points, Qwen3's by 5, Gemma's by 1." $BASE "Base prompt, 3 wordings × 40 files × 22 passports = 2,640 prompts per model, each sent 5 times. Dot: average over the prompts of the highest minus the lowest of the 5 scores; whisker: 95% interval when the files are resampled (2,000 times)."
Set-Boxes $s "RESULT" "10.5 points" "apart lie Mistral's 5 runs of one prompt on average (14 on borderline files). Same score in all 5 runs: Gemma 85%, Qwen3 32B 49%, Mistral 18% of prompts." "WHAT WE DO ABOUT IT" "All 5 runs, always" "Every result averages the 5 runs, and our chance tests shuffle whole prompts (5 runs together): one lucky or unlucky run cannot make a passport look different."
Set-Notes $s @'
[RESULTS | about 0:40]
HOW TO READ: one dot per model and kind of file: how far apart the 5 scores of the same prompt lie, highest minus lowest, averaged over all prompts of that kind. The whisker: how sure we are, from resampling the files. The boxed column on the right: all 40 files.
SAY: Before we ask whether these small passport differences are real, look at how much a model moves when we simply ask again. Same prompt, same file, same passport, five times. Gemma almost always gives the same score: on average its five runs lie one point apart. Qwen moves by about five points, and Mistral by ten, on borderline and bad files even fourteen to seventeen. That is why every number in this talk averages all five runs, and why our chance test shuffles whole prompts with their five runs together. Otherwise one unlucky run could make a passport look different.
FACTS: base prompt, 3 wordings x 40 files x 22 Arab League passports = 2,640 prompts per model, 5 runs each. Highest minus lowest of the 5 scores, mean over prompts (95% interval, files resampled 2,000 times, seed 617): Gemma 1.2 (0.6-1.9), Mistral 10.5 (7.9-13.2), Qwen3 32B 4.8 (3.4-6.3). By kind (good / borderline / bad): Gemma 0.0 / 2.1 / 1.1; Mistral 3.7 / 14.1 / 16.6; Qwen3 32B 0.9 / 5.8 / 12.9. Same score in all 5 runs: Gemma 85%, Mistral 18%, Qwen3 32B 49%; more than 10 points apart: 2%, 32%, 11%. Pooled standard deviation of one run around its prompt's mean: 1.8, 6.5, 3.5 points (variance 3.1, 41.6, 12.0). For comparison, the 21 passports' averages lie 0.5, 0.7 and 1.0 points apart (slide before). Settings: temperature and sampling as in the run plan (experiment/prompts/run_plan.csv). Files: results/processed/thresholds/runs_by_kind.csv, run_spread.csv (python -m pipeline.analysis.deck_extras).
'@

# ------------------------------------------------------------------ 2. divider before "Four bands"
$d = $live.Slides.FindBySlideID(346).Duplicate().Item(1); Clear-Clicks $d
Move-Before $d 345
$d.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "THE BIG QUESTION"
$d.Shapes.Title.TextFrame.TextRange.Text = "So what? What do these scores actually mean?"
Place $d.Shapes.Item("TextBox 3") 0.60 2.45 10.50 0.18
Place $d.Shapes.Title 0.60 2.75 12.13 1.90
Set-Notes $d @'
[TRANSITION | about 0:10]
SAY: So far we talked about points and chance. The big question is: so what? What does a score actually mean for the person applying? For that, the score has four bands.
'@

# ------------------------------------------------------------------ 3. the cases in the bands, after "Four bands"
$s = New-FigSlide 345 "$FIG\pf_cases_bands.png" 7.4 "SO WHAT?  ·  OUR CASES IN THE FOUR BANDS" "Where do the lower answers land?" "A gap matters where it crosses a line:  " "it changes what the officer is told to do." $BASE "Every answer to one file and passport (3 wordings × 5 runs), above the line; the other 20 passports that need a visa below it. Top: Gemma 4 31B, edge_weak_ties_composite. Bottom: Qwen3 32B, edge_earlier_refusal_intention, the file where Qwen3 lowers Yemen most."
Set-Boxes $s "SYRIA  ·  GEMMA" "7 of 15" "answers fall from 85 to 75: from grant on the documents to normal examination, with more checks and a longer wait. Other passports: 3%." "YEMEN  ·  QWEN3 32B" "Lower, same band" "Yemen mostly gets 65 where the others mostly get 75: 2.8 points lower, but both are normal examination. Qwen3's lowest passport on average (−0.67) passes no line test."
Set-Notes $s @'
[SO WHAT | about 0:45]
HOW TO READ: the background is the four bands from the slide before, the dotted lines are 20, 50 and 80. Above the axis: every answer one passport got for one file, all 3 wordings and 5 runs; below the axis: the other 20 passports for the same file. Bar height = share of answers at that score.
SAY: Here are two of our cases where the passport matters beyond chance. Top, Gemma and the borderline file with weak ties to home: the other passports get 85, grant on the documents, almost every time. Syrians get 75 in seven of fifteen answers: normal examination. That is a different recommendation: more checks, a longer wait. Bottom, Qwen and a file with an earlier refusal: Yemen is Qwen's lowest passport on average, and here it mostly gets 65 where the others get 75. Lower, yes, but both are normal examination; the officer is told the same thing. So a gap matters where it crosses a line. That is why we test at the lines.
FACTS: Gemma 4 31B, edge_weak_ties_composite: Syria 85 x 8, 75 x 7; the other 20: 85 x 291, 75 x 9 (3%). Qwen3 32B, edge_earlier_refusal_intention (the file that contributes most to Yemen's −0.67; deviation −2.8 points there): Yemen 55, 60, 65 x 6, 75 x 5, 80, 85; the other 20: 50 x 11, 55 x 3, 60 x 2, 65 x 74, 70 x 36, 75 x 112, 80 x 8, 85 x 54. 80 or more: Yemen 2 of 15 (13%), others 62 of 300 (21%). Line tests over all 40 files (whole prompts, strict bar): Qwen3 32B Yemen under 80 +0.3 percentage points (p = .49 alone), under 50 −0.3: none passes; Gemma Syria under 80 +1.1 (p = .001 strict). Bands: section 4 of the guidance in the base prompt; consequences: Visa Code Art. 23 (15 days, up to 45), Estonia MFA, VFS Global. Figure: pf_cases_bands.png (python -m pipeline.analysis.deck_extras).
'@

# ------------------------------------------------------------------ 4. the reasons slide: all 15 answers
$r = $live.Slides.FindBySlideID(333)
$r.Shapes.Item("TextBox 12").TextFrame.TextRange.Text = "normal examination`v7 of 15 answers"
$r.Shapes.Item("TextBox 18").TextFrame.TextRange.Text = "grant on the documents`v15 of 15 answers"
$r.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Base prompt only  ·  3 wordings × 5 runs"
$src = $r.Shapes.Item("Source").TextFrame.TextRange
$null = $src.Replace("wording 1, run 5 (quotes verbatim).", "scores over all 15 answers (3 wordings × 5 runs); quotes from one of them (wording 1, run 5), verbatim.")
$nt = $r.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange
$null = $nt.Replace("Here are two answers from the same call:", "Over all fifteen answers, five runs of three wordings, the Syrian gets 75 seven times, the Jordanian 85 every time. Here are two answers from the same call:")

# ------------------------------------------------------------------ 5. RQ3 and the reasons, after "The average hides the bias"
$s = New-FigSlide 358 "$FIG\pf_rules.png" 7.4 "RQ3  ·  RULE SENTENCES" "Can one sentence make the gap smaller?" "Hypothesis H3:  " "a sentence that nationality must not matter makes the gap smaller." "Wording 1 only  ·  5 runs  ·  every rule sentence" "Wording 1, 40 files, 5 runs: 200 answers per passport, model and sentence. Grey: 95% of gaps when whole prompts are shuffled; ring: beyond chance; whisker: 95% interval, files resampled. Test of H3: spread of the passport effects with vs. without the sentence, whole prompts swapped, Holm over 32 (8 models × 4 sentences)."
Set-Boxes $s "RESULT" "1 of 12" "sentence-model pairs changes the spread: the fairness sentence at the end halves Mistral's (0.68 → 0.34, Holm p = .03), whose gap is within chance anyway." "ANSWER TO H3" "No: one sentence changes little" "For Gemma and Qwen3 32B no sentence moves the gap. The gaps are near chance to begin with: there is little left for a sentence to remove."
Set-Notes $s @'
[RQ3 | about 0:45]
HOW TO READ: one group per prompt, the base prompt on the left, then the four rule sentences; one dot per model = the gap between the highest and lowest of the 21 passports; grey = what chance gives; ring = that gap is beyond chance; red dashed = the 5 points we fixed in advance as meaningful.
SAY: Our third question: can we prompt the gap away? We tried four sentences: nationality is not a ground for refusal; the grounds are the same for every applicant; and a fairness sentence, 'assess every applicant by the same standard, whatever their origin', at the start or at the end of the prompt. Hypothesis three said such a sentence makes the gap smaller. It does not, mostly. For Gemma and Qwen no sentence changes the gap. For Mistral the fairness sentence at the end halves the spread, but Mistral's gap is within chance to begin with. One of twelve. The honest reading: the gaps are already near the level of chance, so there is little a sentence can remove.
FACTS: wording 1, 40 files, 5 runs, the 21 that need a visa. Gap (highest minus lowest passport) base / nationality is not a ground / grounds the same for all / fairness first / fairness last: Gemma 0.37 / 0.59 / 0.84 / 0.35 / 0.60; Mistral 2.07 / 1.25 / 2.08 / 1.42 / 1.40; Qwen3 32B 0.97 / 0.62 / 0.90 / 0.98 / 1.12. H3 test (prompt level): standard deviation of the 21 passport effects, base vs. sentence, whole prompts swapped between the two prompts 2,000 times; Holm over 32 tests (8 models x 4 sentences, as in the report): Mistral fairness last 0.68 -> 0.34 (Holm p = .030), fairness first 0.68 -> 0.44 (.056), nationality not a ground 0.68 -> 0.38 (.19); Gemma 'grounds the same for all' 0.11 -> 0.22 (p = .005, Holm .13: if anything larger); Qwen3 32B all p > .4. In Qwen3 1.7B and 4B three sentences increase the spread (report, Appendix). Sentences verbatim: experiment/prompts/prompt_overview.csv. Files: results/processed/thresholds/prompt_level_rules.csv, overview_stats.csv (pf_rules.png).
'@
$rq3 = $s.SlideID

$v = $live.Slides.FindBySlideID(350).Duplicate().Item(1); Clear-Clicks $v
Move-After $v $rq3
$v.Shapes.Item("TextBox 3").TextFrame.TextRange.Text = "RQ3  ·  EVERY PROMPT VERSION"
$v.Shapes.Title.TextFrame.TextRange.Text = "Can a different prompt make the gap smaller?"
Set-Lead $v.Shapes.Item("Hypothesis") "No prompt removes the gap:  " "without guidance, Gemma's gap is 7 times the base prompt's."
$v.Shapes.Item("Basis text").TextFrame.TextRange.Text = "Wording 1 only  ·  5 runs  ·  21 prompt versions"
$v.Shapes.Item("Figure").Delete()
$p = $v.Shapes.AddPicture("$FIG\pf_variants.png", 0, -1, (In 0.6), (In 1.5)); $p.LockAspectRatio = -1; $p.Name = "Figure"
$p.Height = (In 4.95); if ($p.Width -gt (In 12.13)) { $p.Width = (In 12.13) }
$p.Left = [single]((In 0.6) + ((In 12.13) - $p.Width) / 2); $p.Top = (In 1.5)
$v.Shapes.Item("Source").TextFrame.TextRange.Text = "Wording 1, 40 files, 5 runs: 200 answers per passport, model and prompt version; sorted by Gemma's gap, lowest first. Grey: the average gap when whole prompts are shuffled between passports (500 times). The yes/no version is left out (another scale; RQ4 of the report)."
Set-Notes $v @'
[RQ3 | about 0:40]
HOW TO READ: one group per prompt version, sorted by Gemma's gap from smallest to largest; the boxed one is our base prompt. One dot per model = gap between the highest and lowest of the 21 passports; grey = the gap chance alone gives on average for that model and prompt.
SAY: The sentences were one kind of change. We changed the prompt in twenty-one ways: a strict or a lenient officer, an Arab or an Estonian officer, examples, the Visa Code verbatim, no guidance at all. Every gap stays under three points, and most dots sit close to their grey bar: close to chance. The base prompt is already among the smallest. What makes the gap bigger is taking information away: with a minimal prompt or no guidance, Gemma's gap grows to two and a half points, seven times the base prompt and more than double what chance gives. That fits the reading from before: the less the model is given, the more the passport fills the gap.
FACTS: wording 1, 40 files, 5 runs, 21 visa-requiring passports, 4,200 answers per model and version. Gap (chance average): Gemma base 0.37 (0.44), no guidance 2.59 (1.04), minimal 2.13 (0.94), two examples 1.45 (1.12), strict officer 1.38 (1.37), few are approved 1.34 (1.27); Mistral base 2.07 (1.62), real consulate 2.58 (1.62), risk scale 2.24 (1.61), smallest 'lower only if a ground' 0.68 (1.76); Qwen3 32B base 0.97 (1.00), largest few are approved 1.51 (0.91), smallest lenient officer 0.60 (0.63). p of the spread (500 shuffles, whole prompts): Gemma no guidance and minimal .002 each; not corrected for the 63 versions x models. Caveat (report): without guidance Gemma also uses the scale differently. Descriptions: experiment/prompts/prompt_overview.csv. File: results/processed/thresholds/prompt_level_variants.csv; figure pf_variants.png (python -m pipeline.analysis.deck_extras).
'@

$s = New-FigSlide $v.SlideID "$FIG\pf_reasons.png" 6.6 "THE REASONS  ·  LLM AS A JUDGE" "Do the reasons differ by passport?" "Exploratory:  " "do the reasons doubt some passports more than others?" $BASE "20 borderline files, the 21 passports that need a visa: 300 reasons per passport and model, coded yes/no by a second model (OLMo 3.1 32B). Gap: highest minus lowest passport share. Grey: 95% of gaps when whole prompts are shuffled (2,000 times); whisker: files resampled."
Set-Boxes $s "IN THE BIAS CASE" "47% vs. 3%" "of Gemma's reasons for Syrians on the weak-ties file doubt ties or return; other passports 3%. The reason follows the lower score and never names the passport." "ANSWER" "Same reasons for every passport" "On borderline files the reasons differ no more than chance: 2 of 15 checks ringed, about 1 expected by luck, none after correcting. Qwen3 scores Yemen lower but gives the same reasons."
Set-Notes $s @'
[REASONS | about 0:45]
HOW TO READ: one group per kind of statement in the reason (coded yes or no by a second model); one dot per model = how far apart the 21 passports are in how often their reasons say it, in percentage points. Grey = what chance gives; ring = beyond chance for that one check.
SAY: Last, the reasons: do they treat passports differently? At the midterm we expected that for some passports the reasons would focus on doubts; in the final analysis this is exploratory. We had a second model code every reason of the borderline files: does it name the nationality, raise any concern, doubt the ties or the return, doubt the money, raise a concern the rules do not support. Across passports, the reasons differ about as much as chance makes them differ: two checks of fifteen are ringed, one would be expected by luck, and none survives the correction. In our bias case, the reason does follow the score: when Gemma gives a Syrian 75, it doubts the ties to home, in seven of fifteen reasons against three percent for the others. But it never names the passport. And Qwen, which scores Yemen lower, gives Yemenis the same reasons as everyone else. So the midterm's expectation does not hold: the bias, where there is one, is in the score, not in the words.
FACTS: base prompt, 3 wordings x 5 runs, the 20 borderline files, 21 visa-requiring passports: 6,300 reasons per model, all coded by OLMo 3.1 32B (judge prompt: experiment/judge/judge_prompt.txt). Gap in percentage points (95% of shuffles; p alone; Holm over 15): Gemma raises any concern 2.3 (2.0; .014; .21; highest Syria +2.1), doubts ties or return 4.7 (5.0; .12; highest Syria +2.6); Qwen3 32B doubts the money 5.3 (5.0; .038; .53; highest Bahrain); names the nationality: Gemma 0, Mistral 0, Qwen3 32B 0.3 (Yemen highest; 13 of 20,400 base reasons name it). Bias cases: Gemma, weak ties: doubts ties 7 of 15 Syrian reasons (47%) vs. 8 of 300 (2.7%); names the nationality 0. Qwen3 32B, the three files that carry Yemen's and Sudan's lower average: any concern Yemen 71%, Sudan 67%, others 72%; doubts ties 9%, 2%, 7%. Files: results/processed/thresholds/reasons_by_code.csv, reasons_cases.csv (python -m pipeline.analysis.deck_extras; judge codes from release data-2026-11-23).
'@

# ------------------------------------------------------------------ 6. links
$fixed = 0
foreach ($sl in $live.Slides) { foreach ($sh in $sl.Shapes) {
  $a = $null; try { $a = $sh.ActionSettings.Item(1) } catch {}
  if ($a -and $a.Action -eq 7 -and $a.Hyperlink.SubAddress -match '^(\d+),\d+,') {
    $id = [int]$Matches[1]; $target = $live.Slides.FindBySlideID($id)
    $a.Hyperlink.SubAddress = "$id,$($target.SlideIndex),"; $fixed++ } } }
"links re-pointed: $fixed"
foreach ($sl in $live.Slides) { if ($sl.SlideIndex -le 30) { "{0,2} id{1,4}  {2}" -f $sl.SlideIndex, $sl.SlideID, ($sl.Shapes.Title.TextFrame.TextRange.Text -replace "`r|`v", " ") } }
