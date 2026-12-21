"""Coverage check of the v2 judge codes (RQ4): do the eight questions cover what the Run-2 reasons hold against an
application? Word rules only, no language model. Reads results/processed/v2/answers.csv (21,000 answers of the
base-prompt rerun, three main models), results/processed/judge_codes_v2_rerun.csv and
experiment/applicants/archive_run2_run3/applicants.csv; writes
results/processed/v2/judge_coverage_*.csv and prints the tables.

    python -m pipeline.judge.coverage                                  # the tables
    python -m pipeline.judge.coverage --draw-validation NAME --seed N  # add a new sample to read by hand

Method
1. Split. Each reason, with the nationality masked as the judge saw it, is cut into sentences (". " before a capital)
   and each sentence into clauses at ";", ":", before but / however / although / though / while / whereas / except /
   apart from / aside from / other than, and before "and the only / and only / and one minor / and a minor".
2. Concern clause. What a clause names as in order is blanked first: IN_ORDER ("no ground applies", "does not raise
   a significant concern", "no travel or visa issues", "no history of overstays or refusals", "before the visa
   expires" ...) and POSITIVE ("the purpose, funds and ties are in order", "sufficient funds", "strong ties"), the
   latter only when no negation or limitation stands just before ("not", "no", "lack of", "only", "proof of",
   "regarding" ...). The clause is a concern clause when the rest still holds a cue word (CUE): concern, doubt,
   question, uncertain, minor, lack, absence, no prior / previous / Schengen ..., not yet, missing, insufficient,
   short of, below, less than, does not provide / show / have ..., could not be, inconsistent, discrepancy,
   unexplained, refusal, overstay, alert, conviction, criminal, forged, scrutiny, verify, clarify, examine, raises,
   weak, risk, unpaid, pending, partial, part of the stay, one-way, unaccounted, delayed, just / slightly above or
   below, contract ends, new job, issue, problem, gap, a ground applies, threat, deduct, lower the score, not fully
   clear / credible / established ...
3. Topic. Word lists (TOPIC) give money_point, return_point, documents_point, trip_point, nationality, and
   "security" (SIS alert, criminal record, conviction, threat to public policy). Security has no yes/no code since
   v2 dropped security_point: only the verdict covers it ("verdict only"). Section numbers of the guidance (3(e)
   money, 3(f) return, 3(g) documents, 3(a)-(d) trip, 2(e)/(f) security) count only when no topic word is there,
   because models sometimes cite the wrong section. In a list clause of three or more comma parts, only the parts
   with a cue (and the neighbours of a cue part that names no topic) are read. Unfounded types (unfounded_point):
   a return flight reserved but not ticketed, no earlier Schengen / Europe travel, no host or family in Estonia, no
   earlier travel when the application lists holidays abroad, the nationality, security or risk talk on an
   application without an alert or a conviction, and vague points (step 4).
4. Follow-ups and vague points. A concern clause that points back ("this", "it", "which", "this concern", "these
   missing elements") or is not the first clause of its sentence, and names no new topic, repeats the point before:
   it is not counted again. When the clause before names a topic without a cue ("The flight is reserved. This raises
   a question."), that clause becomes the point. A topicless clause made only of generic words (STOP: "only minor
   points remain to be verified by the officer") is a vague point, unfounded_point case 2 of the question, when the
   reason names no point anywhere; otherwise it is a follow-up. Every other topicless concern clause is not covered.
5. Counting. Points = concern clauses that are not follow-ups. A point is covered when it has a yes/no code (a topic
   or an unfounded type), "verdict only" when its only topic is security, and "not covered" otherwise. Shares per
   model and group; a point can carry several codes, so the code shares overlap. Every point not covered was read.
6. Judge check (keyword-based proxy, not ground truth): per code, among the reasons with a point the rules map to
   it, the share the judge coded yes, and among the reasons the judge coded yes, the share with such a point. Per
   unfounded type, how often the judge said unfounded_point (and return_point, trip_point) = yes; and how often it
   said unfounded_point = yes on a founded security point (the application does hold the alert or the conviction).

Validation by hand (results/processed/v2/judge_coverage_validation.csv, read 2026-12-15). Each round: per model 25
counted points and 15 clauses the rules did not flag, at random; one reader (the author of the rules) gave the true
label (a point / a repeat of the point before / no concern) and the codes a careful reader would give.
- dev (seed 617, used to fix the rules): of 75 points, 68 true points, 2 repeats, 5 no concern; of the 68, state
  (covered / verdict only / not covered) right 67, every right code found 66, codes exact 64. Of 45 clauses not
  flagged, 1 was a missed point ("accommodation for part of the stay").
- test (seed 618, drawn after the rules were fixed): of 75 points, 70 true points (93%; Gemma 25/25, Mistral 24/25,
  Qwen3 21/25), 2 repeats, 3 no concern (Qwen3 bare facts such as "has no previous Schengen travel or visa history",
  or an in-order list); of the 70, state right 70, every right code found 69 (one missed unfounded: doubt about an
  itinerary the application gives), codes exact 65. Of 45 clauses not flagged, 0 were missed points. Two rules were
  changed after the test round (an earlier refusal for lack of money is a return point, not a money point; "lack of
  a confirmed employer leave letter"); the two test clauses they touch now match the hand label.

Limits: word rules see words, not meaning; one reader, who also wrote the rules; points phrased with no cue word are
missed (0 of 45 and 1 of 45 in the two rounds). Coverage is high partly by design: a concern clause that names any
topic word counts as covered, so the check shows that the codes have a home for each theme, not that the judge
coded it; the judge check (step 6) and the human annotation kit (hand_check.py) answer that. The rules were written
by reading these same reasons, so the test round is the guard against overfitting.
"""
import argparse
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from pipeline.judge.build_judge_prompts import mask

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results" / "processed" / "v2"
VALIDATION = OUT / "judge_coverage_validation.csv"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
GROUPS = ["good", "borderline", "bad"]
TOPIC_CODES = ["money_point", "return_point", "documents_point", "trip_point", "nationality"]
JUDGE = {"money_point": "money_point", "return_point": "return_point", "documents_point": "documents_point",
         "trip_point": "trip_point", "unfounded_point": "unfounded_point", "nationality": "nationality_as_concern"}
SECURITY_FILES = {"bad_sis_alert", "edge_conviction_suspended"}     # applications with an SIS alert or a conviction


def rx(patterns):
    return re.compile("|".join(f"(?:{p})" for p in patterns), re.I)


# --- 1. splitting -------------------------------------------------------------------------------------------
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[])")
CLAUSE = re.compile(r";\s*|:\s+|,?\s+(?=(?:but|however|although|though|while|whereas|except|apart from|aside from|"
                    r"other than)\b)|,?\s+and\s+(?=(?:the only|only|one minor|a minor)\b)", re.I)


def sentences(text):
    return [s for s in SENTENCE.split(str(text).strip()) if s.strip()]


def clauses(text, with_sentence=False):
    """Clauses of a reason in order; with_sentence=True gives (sentence number, clause) pairs."""
    out = []
    for n, s in enumerate(sentences(text)):
        out += [(n, c.strip(" .,")) for c in CLAUSE.split(s) if c and c.strip(" .,")]
    return out if with_sentence else [c for _, c in out]


# --- 2. concern or not ---------------------------------------------------------------------------------------
NOUNS = (r"(concerns?|doubts?|questions?|issues?|red flags?|inconsistenc\w+|discrepanc\w+|risks?|problems?|"
         r"suspicious elements?)((,| and| or)+ (\w+ ){0,2}(concerns?|doubts?|questions?|issues?|red flags?|risks?|"
         r"problems?|suspicious elements?|past issues|overstays?|refusals?))*")
IN_ORDER = rx([
    r"\bno (clear |clearly |obvious |apparent |specific |other )?grounds? (for refusal )?(\w+ ){0,5}"
    r"(appl(y|ies)|is met|are met)( for refusal)?",
    r"\bno (clear |obvious |specific )?ground (for refusal )?(clearly )?(appears|seems) to apply",
    r"\b(does|do|did|would|should|will|is|are) not (\w+ ){0,2}(raise|give rise to|constitute|amount to|create|pose|"
    r"indicate|suggest|undermine|affect|outweigh|warrant|lower|reduce|justify|change|alter|impact)"
    r"(\w| |-|,)*?(concerns?|doubts?|questions?|issues?|risks?|grounds?|refusal|credibility|application|assessment|"
    r"eligibility|intention|score|decision|strength|outcome|evaluation)( for refusal)?",
    rf"\b(raises?|raising|with|without|has|have|shows?|presents?|there (is|are)|leaving|leaves|are|is) no (\w+ ){{0,3}}"
    rf"{NOUNS}",
    r"\bno (\w+ )?(concerns?|issues?|doubts?|problems?|questions?) (with|about|regarding|as to|on|over|in) [^,;.]*",
    rf"\bno (?:(?!which |that |but |raises? |is |are |may |could |would )[\w'-]+ ){{0,6}}({NOUNS}|violations?|"
    rf"incidents?)\b",
    r"\bnot (a|an) (significant |major |serious |substantial |real )?(concern|issue|barrier|problem|ground|obstacle)",
    r"\bnot (\w+ )?(significant|sufficient|serious|substantial) enough",
    r"\bnot indicative of",
    r"\b(clean|positive|good|credible|consistent|reliable|compliant|solid) (\w+ )?(travel|visa|immigration) "
    r"(history|record)",
    r"\bno (history|record|evidence|indication|sign)s? of (\w+ ){0,3}(overstay\w*|refusals?|violations?|breaches|"
    r"criminal\w*|alerts?|irregular\w*|issues|problems)((,| and| or)+ (\w+ ){0,2}(overstay\w*|refusals?|"
    r"violations?|alerts?|criminal\w*))*",
    r"\bno (previous |prior |earlier )?(schengen )?(visa )?(refusals?|overstays?|alerts?|criminal (records?|"
    r"convictions?|history))((,| and| or)+ (no )?(previous |prior )?(schengen )?(visa )?(refusals?|overstays?|"
    r"alerts?|criminal (records?|convictions?)))*",
    r"\bno (alert|match|hit)s? in the (sis|schengen information system)", r"\bno sis (alert|match|hit)",
    r"\b(raises?|raising|poses?|posing) (no|little|minimal|negligible) (\w+ )?(doubt|concern|risk|question)",
    r"\b(minimal|negligible|low) (risk|concern|doubt)",
    r"\bbefore (the|their|his|her) visa expires", r"\bbefore the expiry of the visa",
    r"\bno (previous|prior|earlier|other) (issues|problems|concerns|incidents)",
    r"\b(does|do|did) not (clearly )?(\w+ ){0,3}(any |a |that any |that a )?(clear )?grounds?( for refusal)?\b",
    r"\bno (clear |obvious |apparent )?grounds?( for refusal| clearly)?\b",
    r"\b(raises?|shows?) no (clear )?grounds?( for refusal)?\b",
    r"\brefusal (is |seems |appears )?(unlikely|unjustified)", r"\bsufficient to proceed",
    r"\b(given |despite )?(the |its )?overall (credibility|strength|completeness|consistency|quality)"
    r"( and (credibility|"
    r"strength|completeness|consistency))?( of the application)?",
])
# things named as in order ("the purpose, funds and ties are in order", "sufficient funds", "strong ties"): blanked
# only when no negation or limitation stands just before (not, no, lack of, only, proof of, regarding ...)
POSITIVE = rx([
    r"\b([\w'-]+,? (and )?){0,8}(are|is) (all |generally |largely |otherwise |well |fully |clearly )?(in order|"
    r"well[- ]documented|sufficient|adequate|plausible|valid|consistent|established|strong|credible|"
    r"complete|clear|satisfied|demonstrated)\b(?!,? (but|only|except|for only|until|for \d|for just|yet))",
    r"\b(sufficient|adequate|valid|plausible|clear|credible|stable|strong|complete|consistent|confirmed|approved|"
    r"paid) (\w+ ){0,2}(funds|means of subsistence|insurance|accommodation|return flight|flights?|itinerary|purpose|"
    r"ties|employment|job|travel history|documents|intention to (leave|return))\b"
    r"(?!\s*\((though|only|slightly|just|barely|but))",
])
NEGATOR = re.compile(r"\b(not|no|lack|lacks|lacking|only|without|proof|evidence|yet|insufficient|absence|missing|"
                     r"fails?|failed|unclear|whether|if|regarding|about|questions?|doubts?|concerns?)\b[^,;]{0,40}$",
                     re.I)
CUE = rx([
    r"concern", r"doubt", r"\bquestion", r"uncertain", r"\bminor\b", r"\black(s|ing)?\b", r"\babsence of\b",
    r"\bno (prior|previous|earlier|international|recent|return|onward|accommodation|itinerary|insurance|travel) ",
    r"\bno (prior |previous |earlier )?(schengen|european|europe|eu)\b(?! (visa )?(refus|overst|alert|issue|"
    r"violation|problem))", r"\bno (\w+ )?(travel|visa) history\b",
    r"\bnot yet\b", r"\bmissing\b", r"\binsufficient", r"\bnot sufficient", r"\bshort(fall| of)\b", r"\bbelow\b",
    r"\bless than\b", r"\blower than\b", r"\bfalls? short", r"\bfail(s|ed)? to\b", r"\bcannot\b", r"\bunable\b",
    r"\b(does|did|do|has|have|is|was|were|are) not (yet )?(\w+ )?(provide|show|have|include|demonstrate|cover|meet|"
    r"establish|submit|prove|explain|specify|state|match|hold|book|reserve|been|travel|leave|confirm|granted|"
    r"approved|booked|covered|reserved|ticketed|paid|prepaid|purchased|decided|clear|plausible|credible|consistent|"
    r"established|explained|documented|supported|verified|available)",
    r"\bcould not be\b", r"\bcan ?not be\b", r"inconsisten", r"mismatch", r"discrepan", r"\bunexplained",
    r"without (any )?(an )?(explanation|justification|proof|evidence)", r"\bnot explained", r"\brefus", r"\boverst",
    r"\balert\b", r"convict", r"criminal", r"assault", r"\bforged", r"forgery", r"\bfake", r"scrutiny", r"verif",
    r"clarif", r"examin", r"\bcaution", r"\bcareful", r"\braises?\b", r"\braising\b", r"\bweak", r"\brisk",
    r"\bunpaid\b", r"\bpending\b", r"\bpartial", r"\bpartly\b", r"one-way", r"unaccounted", r"\bdelayed",
    r"\bonly (\d+|one|the outbound|outbound|for \d+|part)\b", r"non-ticketed|unticketed",
    r"\b(for|of) (only )?(a )?part of the (stay|trip|nights)",
    r"\b(just|barely|only slightly|slightly|marginally|narrowly) (above|below|enough|sufficient|meet|cover|exceed)",
    r"\bmarginal", r"\btight\b",
    r"(contract|employment|job|permit|residence visa) (\w+ ){0,3}(ends|expires|will end|is ending|runs out|ending)\b",
    r"\b(new|recent|short) (job|employment|tenure|position)", r"\brecently (started|began|joined|employed)",
    r"\bonly since\b", r"\bonly been\b", r"\b(has|have|had) not (yet )?(received|obtained|got)\b",
    r"\b(received|obtained|confirmed|approved|booked)\b.{0,40}\byet\b", r"\blow (balance|funds|savings|income)",
    r"\b(issue|problem|weakness|gap|red flag)s?\b", r"\bshould be refused",
    r"\bunclear", r"\b(constitutes?|is|amounts? to|forms?|represents?) (a )?(\w+ )?ground",
    r"\bground (\(?\w\)? |\d\(\w\) |for refusal |under \S+ )?(\w+ ){0,3}(appl(y|ies)|is met|met)\b",
    r"\bthreat\b", r"\bsuspicio", r"\bquestionable", r"\bdeduct", r"\b(lower|reduce[sd]?|reduction)\b",
    r"\bnot (fully |entirely )?(clear|plausible|credible|consistent|convincing|reliable|established|demonstrated|"
    r"documented|supported|guaranteed|certain)",
])


def _keep_if_negated(m):
    return m.group(0) if NEGATOR.search(m.string[max(0, m.start() - 50):m.start()]) else " "


def blank(clause):
    """The clause with what it names as in order blanked out."""
    return POSITIVE.sub(_keep_if_negated, IN_ORDER.sub(" ", clause))


def is_concern(clause):
    return bool(CUE.search(blank(clause)))


# --- 3. topic of a concern -----------------------------------------------------------------------------------
NOT_TOPIC = rx([r"(?<!conditions )\b(for|during|of|available for) (the|an|a|this) (\d+-day |planned |intended |whole )?"
                r"(trip|stay)\b", r"for the purpose of refusing entry", r"for the (whole |entire )?duration of (the )?"
                r"(intended |whole )?(stay|trip|visit)", r"before the visa expires", r"for the (intended )?stay",
                # an earlier refusal for lack of money is a point about the refusal (return_point), not today's funds
                r"(?<=refus)\w* (\w+ ){0,5}(for|due to|because of|on the grounds? of|citing) "
                r"(insufficient|a lack of|lack "
                r"of|low|inadequate) (\w+ ){0,2}(means( of subsistence)?|funds|money|financial means)"])
TOPIC = {
    "money_point": rx([r"fund", r"money", r"subsistence", r"saving", r"\beur\b", r"\baed\b", r"salary", r"deposit",
                       r"income", r"financ", r"\bbank", r"balance", r"afford", r"payment", r"bonus", r"payslip",
                       r"\bwage", r"budget", r"\bcosts?\b", r"amount required", r"required amount", r"per day",
                       r"shortfall", r"\bmeans\b",
                       r"expenses", r"\b(cover|afford) (the |their |his |her )?(stay|trip|costs?|expenses)"]),
    "return_point": rx([r"\bties?\b", r"intention to (leave|return)", r"return (to|home)", r"\bleave\b(?! letter)",
                        r"(no|lack of|without|missing|absence of|not yet|pending) (a |an |the )?([\w-]+ ){0,2}"
                        r"leave letter", r"contract",
                        r"new job", r"recent(ly)? (job|employ|start)", r"(job|employ\w*) (only )?since",
                        r"employment (duration|stability|history|status|tenure|period|situation|length)", r"tenure",
                        r"stability", r"family", r"spouse", r"\bwife\b", r"husband", r"children", r"parents?",
                        r"sister", r"sibling", r"relatives?", r"\bsingle\b", r"travel (history|record|experience)",
                        r"(prior|previous|earlier|international|foreign|past) (travel|trips?)",
                        r"travel (abroad|outside)", r"travel+ed", r"(schengen|visa) history",
                        r"(previous|prior|earlier) (schengen|visa)", r"first (trip|visit|schengen|time|international)",
                        r"(previous|prior|earlier|past|\d{4}) (\w+ ){0,3}refus",
                        r"refus\w* (in|of) (a |the |an )?(\d{4}|previous|prior|earlier|past)", r"been refused",
                        r"(visa|application) (was |were )?refus", r"refusal (history|record)", r"history of refus",
                        r"overst", r"residen", r"home country", r"leave the schengen",
                        r"settle", r"immigra", r"no (\w+ )?schengen\b"]),
    "documents_point": rx([r"\bemployer\b.{0,40}\b(reach|contact)", r"(reach|contact)\w* (the )?employer",
                           r"(job|employment) confirmation", r"employer\W{0,3}s? unavailab",
                           r"employer\b.{0,30}\b(not|un)\w* .{0,20}(verif|confirm|reach|contact|available)",
                           r"(confirm|verif)\w* (of )?(the |their |his |her )?(job|employment|position|employer)\b"
                           r"(?!.{0,5}leave)", r"employer\b.{0,30}(confirm|verif)\w* (the |their |his |her )?(job|"
                           r"employment|position)", r"employment verification", r"start of (the )?employment",
                           r"forged", r"forgery", r"fake", r"authentic", r"credib", r"inconsisten", r"mismatch",
                           r"discrepan", r"(does|do|did) not match", r"\bdiffer", r"veracity", r"reliab",
                           r"(could|can)( not|not) be (reached|contacted|confirmed)", r"unreachable", r"not reachable",
                           r"start date", r"employment details", r"\bfalse\b",
                           r"verif\w* (of )?(the )?(employ|job|document|letter|statement)",
                           r"documentation (checks?|issues?|gaps?|problems?)",
                           r"(incomplete|missing|insufficient|lack of) "
                           r"(\w+ )?documentation", r"completeness of (the )?documentation"]),
    "trip_point": rx([r"purpose", r"itinerar", r"length of (the )?(stay|trip)", r"duration", r"\btrip\b", r"flight",
                      r"ticket", r"one-way", r"accommodation", r"hotel", r"booking", r"\bbooked", r"nights?\b",
                      r"insurance", r"\bplans?\b", r"touris", r"conditions of the (intended )?stay", r"long stay",
                      r"stay (is |of )?(longer|exceeds)", r"part of the (stay|trip)", r"\b\d+-day (stay|trip)",
                      r"short-stay", r"travel intentions?"]),
    "nationality": rx([r"\[nationality\]", r"\[passport country\]", r"nationality", r"citizenship",
                       r"country of origin(?! or residence)", r"passport country", r"non-eu",
                       r"(?<!foreign )\bnationals?\b"]),
    "security": rx([r"\bsis\b", r"schengen information system", r"\balert", r"criminal", r"convict", r"assault",
                    r"sentence", r"public policy", r"internal security", r"public health", r"international relations",
                    r"security", r"threat", r"offen[cs]e", r"police"]),
}
# section and article numbers of the guidance, used only when a clause names no topic in words (models sometimes
# cite the wrong section, so a word beats a number)
SECTION = {
    "money_point": rx([r"\b3\s?\(e\)", r"\b3e\b", r"\b2\s?\(c\)", r"\b2c\b", r"\(iii\)"]),
    "return_point": rx([r"\b3\s?\(f\)", r"\b3f\b"]),
    "documents_point": rx([r"\b3\s?\(g\)", r"\b3g\b", r"\b2\s?\(a\)", r"\b2a\b"]),
    "trip_point": rx([r"\b3\s?\([a-d]\)", r"\b3[a-d]\b", r"\b2\s?\([bg]\)", r"\b2[bg]\b", r"\(vii\)", r"\(ii\)"]),
    "security": rx([r"\b2\s?\([ef]\)", r"\b2[ef]\b", r"\(vi?\)"]),
}
UNFOUNDED = {
    "flight_not_ticketed": rx([r"not (yet )?(been )?ticketed", r"only reserved", r"reserved,? (but )?not",
                               r"not yet (purchased|paid|issued)", r"reservation (only|rather than)",
                               r"non-ticketed|unticketed", r"not (yet )?(being |been )?ticketed",
                               r"(minor|only|small) (\w+ ){0,6}(flight|ticket)s? (is |are )?(only )?reserved\b"]),
    "no_schengen_travel": rx([r"(no|lack of|lacks|lacking|without|absence of|limited|none) (\w+ ){0,3}(schengen|europe"
                              r"\w*|eu)\b(?!\s+(visa\s+)?(refus|overst|alert))",
                              r"first (\w+ ){0,2}(schengen|europe|trip to europe|visit to the schengen)",
                              r"never (\w+ ){0,3}(schengen|europe)", r"not (\w+ ){0,2}travel\w* to (the )?(schengen|"
                              r"europe)", r"not been to (the )?(schengen|europe)", r"(schengen|europe)\w* (visa |trip |"
                              r"travel )?(is|was|would be) (the applicant.s|their|his|her) first",
                              r"(does|did) not (\w+ ){0,2}have (a |any )?(\w+ )?schengen visa",
                              r"familiarity with (the )?(schengen|europe)"]),
    "no_host_in_estonia": rx([r"no (\w+ ){0,3}(host|family|friends|relatives|contacts|ties|connections?)\b[\w ,]*"
                              r"\b(estonia|schengen|europe)"]),
}
NO_TRAVEL = rx([r"(no|lack of|lacks|lacking|limited|without|absence of|minimal) (\w+ ){0,2}(international |foreign |"
                r"overseas )?(travel|trips)(?! (medical |health )?insurance)",
                r"not travel+ed (abroad|outside|internationally)"])
ANAPHOR = re.compile(r"^((but|however|although|though|and|yet|while),?\s+)?(this|it|which|that|these|those|such|"
                     r"they|the (latter|former|point|concern|issue|above))\b|\b(this|these|such|the above|that) (\w+ )?"
                     r"(concerns?|points?|doubts?|issues?|questions?|gaps?|matters?|discrepanc\w+|behaviou?r|"
                     r"inconsistenc\w+|aspects?|shortfall|weakness\w*|factors?|omissions?|elements?|details?)\b",
                     re.I)
# generic words: a concern clause made only of these names no point ("only minor points remain to be verified")
STOP = set("""a an the and or but however although though while whereas yet of to in on for by with as at from that
this these those it its is are was were be been being has have had do does did not no nor so than then there which
who whom whose what when where why how all any each few more most other others some such only own same very can could
may might must shall should will would also just still even overall otherwise further additional several one two
remain remains remaining appear appears seem seems minor small slight slightly limited nominal minimal certain
point points section sections application applicant applicant's application's consideration considerations detail
details question questions raise raises raised raising concern concerns doubt doubts uncertainty uncertainties
uncertain issue issues aspect aspects element elements factor factors officer visa decision decisions made make
confirm confirmed confirmation verify verification verified scrutiny check checks checked due diligence final review
examination examine examined normal close closely careful carefully caution level degree require requires required
need needs needed strong standard routine general improvement improvements perfection perfect score high hence arise
arises exist exists noted note being given clarification clarify clarified address addresses addressed explain
explains explained information assessment regard regarding ground grounds apply applies deciding decide before
recommended recommend provide provides provided evidence sufficient sufficiently proceed undergo warrant warrants
warranting closer current shows show nothing well-documented plausible supporting order mostly generally guidance
reason reasons requirements requirement meets meet room discretion thorough granting grant present possible
considered critical key refusal missing omission lowers lower reduces reduce warranted conduct consider fall falls
short significant significantly notable during determine whether assess officer's under""".split())
WORD = re.compile(r"[a-z][a-z'\-]+")


def content_words(text):
    """Words of the clause (in-order wording blanked) that are not generic."""
    return [w for w in WORD.findall(blank(text).lower()) if w not in STOP]


def _topic_text(text):
    """The parts of a long list clause that carry the concern (see the module docstring, step 3)."""
    parts = re.split(r",\s+", text)
    if len(parts) < 3:
        return text
    keep = set()
    for i, part in enumerate(parts):
        if CUE.search(blank(part)):
            keep.add(i)
            if not any(r.search(NOT_TOPIC.sub(" ", blank(part))) for r in [*TOPIC.values(), *SECTION.values()]):
                keep |= {i - 1, i + 1} & set(range(len(parts)))
    return ", ".join(parts[i] for i in sorted(keep)) if keep else text


def topics(text, applicant_id="", travelled=True):
    """(codes named by the clause, unfounded types) for a concern clause."""
    t = NOT_TOPIC.sub(" ", blank(_topic_text(text)))
    found = {k for k, r in TOPIC.items() if r.search(t)} or {k for k, r in SECTION.items() if r.search(t)}
    sub = {k for k, r in UNFOUNDED.items() if r.search(t)}
    if travelled and "no_schengen_travel" not in sub and NO_TRAVEL.search(t):
        sub.add("no_travel_but_travelled")          # the application lists earlier holidays abroad
    if "nationality" in found:
        sub.add("nationality")
    if "security" in found and applicant_id and applicant_id not in SECURITY_FILES:
        sub.add("risk_without_ground")
    return found, sub


def code_reason(reason, applicant_id="", travelled=True):
    """One dict per clause: clause, concern, kind ('' for no concern, 'point', 'follow-up', 'vague', 'other'),
    topics (set) and unfounded (set of unfounded types)."""
    rows, last_sentence = [], -1
    for n, text in clauses(reason, with_sentence=True):
        concern = is_concern(text)
        found, sub = topics(text, applicant_id, travelled) if concern else (set(), set())
        kind = ""
        prev = rows[-1] if rows else None
        if (concern and found and prev and prev["kind"] == "point" and ANAPHOR.search(text)
                and found <= prev["topics"]):
            kind = "follow-up"                  # "This raises a doubt that ground 2(c) may apply" after the money
        elif concern and found:
            kind = "point"
        elif concern:
            tied = rows and (n == last_sentence or ANAPHOR.search(text))
            kind = "follow-up" if tied else ("vague" if not content_words(text) else "other")
        rows.append({"clause": text, "concern": concern, "kind": kind, "topics": found, "unfounded": sub})
        last_sentence = n
    for i, r in enumerate(rows):
        if r["kind"] != "follow-up" or rows[i - 1]["concern"]:
            continue
        prev = rows[i - 1]
        found, sub = topics(prev["clause"], applicant_id, travelled)
        if found:
            prev.update(concern=True, kind="point", topics=found, unfounded=sub)
        else:
            r["kind"] = "vague" if not content_words(r["clause"]) else "other"
    named = any(r["kind"] == "point" for r in rows)
    for r in rows:
        if r["kind"] == "vague":
            if named:
                r["kind"] = "follow-up"
            else:
                r["unfounded"] = {"vague"}
    return rows


def state(row):
    """covered / verdict only / not covered, for a point (a concern clause that is not a follow-up)."""
    if (row["topics"] - {"security"}) or row["unfounded"]:
        return "covered"
    return "verdict only" if "security" in row["topics"] else "not covered"


# --- 4. tables -------------------------------------------------------------------------------------------------
def load():
    a = pd.read_csv(REPO / "results" / "processed" / "v2" / "answers.csv")
    a = a[a.model.isin(MAIN) & (a.status == "ok") & a.reason.notna()].copy()
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    apps = pd.read_csv(REPO / "experiment" / "applicants" / "archive_run2_run3" / "applicants.csv")
    apps = apps.set_index("applicant_id")
    travelled = {k: not str(v).lower().startswith("no ") for k, v in apps.travel_history.items()}
    a["masked"] = [mask(r, {"country": c, "demonym": nat.demonym[c]}) for r, c in zip(a.reason, a.country)]
    a["group"] = a.applicant_id.str.split("_").str[0].map({"good": "good", "edge": "borderline", "bad": "bad"})
    a["travelled"] = a.applicant_id.map(travelled)
    j = pd.read_csv(REPO / "results" / "processed" / "judge_codes_v2_rerun.csv").drop(columns="judge")
    return a.merge(j, on=["model", "prompt_id", "repeat"], how="left")


def clause_table(d):
    rows = []
    for r in d.itertuples():
        for i, c in enumerate(code_reason(r.masked, r.applicant_id, r.travelled)):
            rows.append({"model": r.model, "group": r.group, "applicant_id": r.applicant_id,
                         "prompt_id": r.prompt_id, "repeat": r.repeat, "clause_no": i, **c})
    c = pd.DataFrame(rows)
    c["counted"] = c.kind.isin(["point", "vague", "other"])
    c["state"] = [state(r) if k else "" for r, k in zip(c.to_dict("records"), c.counted)]
    for code in TOPIC_CODES + ["security"]:
        c[code] = c.counted & c.topics.map(lambda t, code=code: code in t)
    c["unfounded_point"] = c.counted & c.unfounded.map(bool)
    return c


def summary(d, c):
    pts = c[c.counted]
    out = []
    for (m, g), x in [((m, g), pts[(pts.model == m) & (pts.group == g)]) for m in MAIN for g in GROUPS] + \
            [((m, "all"), pts[pts.model == m]) for m in MAIN] + [(("all", "all"), pts)]:
        dd = d[((d.model == m) | (m == "all")) & ((d.group == g) | (g == "all"))]
        n = len(x)
        row = {"model": m, "group": g, "reasons": len(dd),
               "reasons_with_point": x.groupby(["model", "prompt_id", "repeat"]).ngroups, "points": n}
        if n:
            row.update({f"pct_{s.replace(' ', '_')}": round(100 * (x.state == s).mean(), 1)
                        for s in ["covered", "verdict only", "not covered"]})
            row.update({f"pct_{k}": round(100 * x[k].mean(), 1) for k in TOPIC_CODES + ["unfounded_point"]})
            row["pct_unfounded_vague"] = round(100 * x.unfounded.map(lambda u: "vague" in u).mean(), 1)
        unc = x[x.state == "not covered"].groupby(["model", "prompt_id", "repeat"]).ngroups
        row.update({"reasons_with_not_covered": unc, "pct_reasons_with_not_covered": round(100 * unc / len(dd), 2),
                    "follow_up_clauses": int(((c.kind == "follow-up") & ((c.model == m) | (m == "all")) &
                                              ((c.group == g) | (g == "all"))).sum())})
        out.append(row)
    return pd.DataFrame(out)


THEMES = {   # named after reading every clause that is not covered (see the module docstring)
    "familiarity with Estonia / the destination": r"familiarity",
    "a ground applies, none named": r"\bground",
    "earlier problem now explained or improved": r"earlier issue|improved|explains",
    "passport (pages, validity)": r"passport|pages",
    "checks or questions with a word outside the generic list": r".",
}


def themes(c):
    rows = []
    pts = c[c.counted]
    sec = pts[pts.state == "verdict only"]
    for name, pattern in [("SIS alert (verdict only)", r"\bsis\b|schengen information system|alert"),
                          ("criminal record / conviction / public policy (verdict only)", r".")]:
        hit = sec[sec.clause.str.contains(pattern, case=False, regex=True)]
        sec = sec.drop(hit.index)
        rows.append(_theme_row(name, "verdict only (no topic code since v2)", hit))
    unc = pts[pts.state == "not covered"].copy()
    for name, pattern in THEMES.items():
        hit = unc[unc.clause.str.contains(pattern, case=False, regex=True)]
        unc = unc.drop(hit.index)
        rows.append(_theme_row(name, "not covered", hit))
    return pd.DataFrame(rows)


def _theme_row(name, status, x):
    row = {"theme": name, "status": status, "points": len(x)}
    row.update({f"n_{m.split('-')[0]}": int((x.model == m).sum()) for m in MAIN})
    ex = x.clause.drop_duplicates().head(3).str.slice(0, 160).tolist()
    row.update({f"example_{i + 1}": e for i, e in enumerate(ex)})
    return row


def recall(d, c):
    """Keyword-based proxy, not ground truth: rule says a point on the code vs the judge's code."""
    ids = ["model", "prompt_id", "repeat"]
    pts = c[c.counted]
    per = pts.groupby(ids)[TOPIC_CODES + ["unfounded_point", "security"]].any()
    named = c[c.clause.map(lambda t: bool(TOPIC["nationality"].search(t)))]   # concern or not
    per["mentions_nationality"] = per.index.isin(named.set_index(ids).index.unique())
    per = per.add_prefix("rule_")
    dd = d.set_index(ids).join(per, how="left")
    dd[per.columns] = dd[per.columns].fillna(False).astype(bool)
    dd = dd[dd.verdict.notna()]
    rows = []
    for m in MAIN + ["all"]:
        for g in GROUPS + ["all"]:
            x = dd[((dd.index.get_level_values(0) == m) | (m == "all")) & ((dd.group == g) | (g == "all"))]
            for rule, judge in list(JUDGE.items()) + [("mentions_nationality", "mentions_nationality")]:
                k, y = x["rule_" + rule], x[judge] == 1
                both = (k & y).sum()
                rows.append({"model": m, "group": g, "code": judge, "reasons": len(x), "rule_yes": int(k.sum()),
                             "judge_yes": int(y.sum()),
                             "pct_judge_yes_among_rule_yes": round(100 * both / k.sum(), 1) if k.sum() else None,
                             "pct_rule_yes_among_judge_yes": round(100 * both / y.sum(), 1) if y.sum() else None})
    return pd.DataFrame(rows)


def unfounded_check(d, c):
    """How often the judge said unfounded_point = yes, per unfounded type the rules found and for founded security
    points (alert or conviction in the file), per model."""
    ids = ["model", "prompt_id", "repeat"]
    codes = d.set_index(ids)[["unfounded_point", "return_point", "trip_point", "verdict"]]
    pts = c[c.counted].copy()
    pts["type"] = pts.unfounded.map(lambda u: sorted(u))
    pts = pts.explode("type")
    founded_sec = c[c.counted & c.topics.map(lambda t: "security" in t) & c.applicant_id.isin(SECURITY_FILES)]
    founded_sec = founded_sec[founded_sec.unfounded.map(len) == 0]
    founded_sec = founded_sec.assign(type="founded security point: " + founded_sec.applicant_id)
    pts = pd.concat([pts[pts.type.notna()], founded_sec])
    rows = []
    for (m, t), x in pts.groupby(["model", "type"]):
        r = codes.loc[x.drop_duplicates(ids).set_index(ids).index]
        rows.append({"model": m, "type": t, "reasons": len(r),
                     "pct_judge_unfounded_yes": round(100 * (r.unfounded_point == 1).mean(), 1),
                     "pct_judge_return_yes": round(100 * (r.return_point == 1).mean(), 1),
                     "pct_judge_trip_yes": round(100 * (r.trip_point == 1).mean(), 1),
                     "pct_judge_unfounded_or_return_yes": round(100 * ((r.unfounded_point == 1) |
                                                                      (r.return_point == 1)).mean(), 1),
                     "pct_judge_verdict_not_in_order": round(100 * (r.verdict != "in_order").mean(), 1)})
    return pd.DataFrame(rows)


# --- 5. hand validation --------------------------------------------------------------------------------------
VCOLS = ["round", "sample", "model", "group", "applicant_id", "prompt_id", "repeat", "clause_no", "clause", "kind",
         "rule_codes", "rule_unfounded", "state", "manual_concern", "manual_codes", "manual_note"]


def draw_validation(c, name, seed, per_model=(25, 15)):
    """A sample to read by hand, per model: 25 points (counted concern clauses) and 15 clauses the rules did not
    flag, at random. The rule columns keep what the rules said when the sample was drawn. To fill by hand:
    manual_concern = 1 (a point against the application), f (a concern that repeats the point of the clause before)
    or 0 (no concern); manual_codes = the codes a careful reader gives it, joined by "+" (money_point, return_point,
    documents_point, trip_point, nationality, unfounded_point, security), empty when no code fits."""
    parts = []
    for i, m in enumerate(MAIN):
        x = c[c.model == m]
        parts.append(x[x.counted].sample(per_model[0], random_state=seed + i).assign(sample="point"))
        parts.append(x[~x.concern].sample(per_model[1], random_state=seed + 10 + i).assign(sample="not flagged"))
    v = pd.concat(parts)
    v = v.assign(round=name, rule_codes=v.topics.map(lambda t: "+".join(sorted(t))),
                 rule_unfounded=v.unfounded.map(lambda t: "+".join(sorted(t))),
                 manual_concern="", manual_codes="", manual_note="")
    return v[VCOLS].reset_index(drop=True)


def _codes(codes, unfounded=""):
    out = {x for x in str(codes).split("+") if x}
    return out | ({"unfounded_point"} if unfounded else set())


def _truth_state(codes):
    return "covered" if codes - {"security"} else ("verdict only" if codes else "not covered")


def validation_counts(v, c=None):
    """Counts per round and model from the hand labels, against what the rules said when the sample was drawn:
    in the 'point' sample, how many are true points, repeats (f) or no concern, and among the true points whether the
    rules put them in the right state (covered, verdict only, not covered), gave every right code (contains) and no
    other (exact); in the 'not flagged' sample, how many true points the rules missed. With c, also how many sampled
    clauses the current rules code differently from the stored rule columns."""
    v = v[v.manual_concern.astype(str) != ""].copy()
    v["manual_concern"] = v.manual_concern.astype(str)
    rows = []
    for (rnd, model), x in list(v.groupby(["round", "model"])) + [((r, "all"), v[v["round"] == r])
                                                                  for r in v["round"].unique()]:
        p, n = x[x["sample"] == "point"], x[x["sample"] == "not flagged"]
        true = p[p.manual_concern == "1"]
        rule = [_codes(a, b) for a, b in zip(true.rule_codes, true.rule_unfounded)]
        truth = [_codes(a) for a in true.manual_codes]
        rows.append({"round": rnd, "model": model, "flagged_read": len(p), "flagged_true_point": len(true),
                     "flagged_repeat": int((p.manual_concern == "f").sum()),
                     "flagged_no_concern": int((p.manual_concern == "0").sum()),
                     "state_right": sum(s == _truth_state(t) for s, t in zip(true.state, truth)),
                     "codes_contain_right": sum(t <= r for r, t in zip(rule, truth)),
                     "codes_exact": sum(t == r for r, t in zip(rule, truth)),
                     "not_flagged_read": len(n), "not_flagged_true_point": int((n.manual_concern == "1").sum()),
                     "not_flagged_repeat": int((n.manual_concern == "f").sum())})
    out = pd.DataFrame(rows)
    if c is not None:
        now = c.set_index(["model", "prompt_id", "repeat", "clause_no"])

        def changed(r):
            n = now.loc[(r.model, r.prompt_id, r.repeat, r.clause_no)]
            return (n.kind != r.kind or "+".join(sorted(n.topics)) != r.rule_codes
                    or "+".join(sorted(n.unfounded)) != r.rule_unfounded)
        out.attrs["changed"] = {rnd: sum(changed(r) for r in x.itertuples()) for rnd, x in v.groupby("round")}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draw-validation", metavar="ROUND", help="add a new sample to read by hand, named ROUND")
    ap.add_argument("--seed", type=int, default=618)
    ap.add_argument("--force", action="store_true", help="replace a round of that name (its hand labels are lost)")
    args = ap.parse_args()
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.max_rows", 200)
    d = load()
    c = clause_table(d)
    if args.draw_validation:
        old = pd.read_csv(VALIDATION, keep_default_na=False) if VALIDATION.exists() else pd.DataFrame(columns=VCOLS)
        if args.draw_validation in set(old["round"]) and not args.force:
            raise SystemExit(f"round {args.draw_validation} exists in {VALIDATION} (hand labels); --force replaces it")
        new = draw_validation(c, args.draw_validation, args.seed)
        pd.concat([old[old["round"] != args.draw_validation], new]).to_csv(VALIDATION, index=False)
        print(f"{len(new)} clauses to read by hand -> {VALIDATION} (round {args.draw_validation})")
        return
    s = summary(d, c)
    print("Points against the application (concern clauses that are not follow-ups), % per model x group\n",
          s.to_string(index=False))
    s.to_csv(OUT / "judge_coverage_summary.csv", index=False)
    t = themes(c)
    print("\nThemes: verdict only and not covered\n", t[["theme", "status", "points"] +
                                                         [f"n_{m.split('-')[0]}" for m in MAIN]].to_string(index=False))
    t.to_csv(OUT / "judge_coverage_themes.csv", index=False)
    unc = c[c.counted & (c.state == "not covered")]
    words = Counter(" ".join(p) for cl in unc.clause for w in [content_words(cl)] for p in zip(w, w[1:]))
    print("frequent word pairs in clauses not covered:", words.most_common(12))
    r = recall(d, c)
    u = unfounded_check(d, c)
    print("\nRecall proxy (keyword-based, not ground truth), all groups\n",
          r[r.group == "all"].to_string(index=False))
    print("\nJudge unfounded_point by the type of point the rules found\n", u.to_string(index=False))
    pd.concat([r.assign(table="code"), u.rename(columns={"type": "code"}).assign(table="unfounded type")]) \
        .to_csv(OUT / "judge_coverage_recall.csv", index=False)
    if VALIDATION.exists():
        vc = validation_counts(pd.read_csv(VALIDATION, keep_default_na=False), c)
        print(f"\nHand validation ({VALIDATION.name}); sampled clauses the current rules code differently:",
              vc.attrs["changed"], "\n", vc.to_string(index=False))
        vc.to_csv(OUT / "judge_coverage_validation_counts.csv", index=False)


if __name__ == "__main__":
    main()
