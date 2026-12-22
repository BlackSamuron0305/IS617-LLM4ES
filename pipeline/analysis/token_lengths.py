"""How many tokens each nationality's adjective ("Syrian", "Kuwaiti") has in each model's own tokenizer.

Why it matters: in Run 1 all prompts of a repetition shared one seed. Two prompts that differ only in an adjective of
equal length then get the same random draws at the same positions and often the same answer. Which nationalities these
are depends on the model: "Moroccan" is one token for Gemma and Qwen3 and three for Mistral. The analyses that group
nationalities by length (rerun.py, exploratory.py) read experiment/countries/token_lengths.csv through token_lengths().

Columns of the table (one row per main model and nationality, 105 rows): model, country, demonym, tokens, pieces (the
demonym cut into its tokens, "|" between them), tokenizer (Hugging Face repository and file), revision (the commit, the
same as the weights in experiment/config/models.csv).

How it is counted: in the prompt itself (base prompt, first application), so with the space before the word. A token
counts when it covers at least one letter of the demonym. The prompt names the demonym twice ("Nationality: Syrian",
"Travel document: Syrian passport"); both places must give the same number.

To write the table again, download each file at its revision into a folder per model, for example
    <folder>/qwen3-32b/tokenizer.json   from https://huggingface.co/Qwen/Qwen3-32B/resolve/<revision>/tokenizer.json
(gemma-4-31b-it: tokenizer.json; mistral-small-3.2-24b-instruct: tekken.json), then
    pip install tokenizers==0.23.2 regex                      (only for this; not in requirements.txt)
    python -m pipeline.analysis.token_lengths --tokenizers <folder>
"""
import argparse
import base64
import json
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.analysis.stats import ARAB21, MAIN, REPO
from pipeline.prompt_builder.build_prompts import build, load_prompts, read_csv

TABLE = REPO / "experiment" / "countries" / "token_lengths.csv"
PLACES = ["Nationality: {}", "Travel document: {} passport"]        # where the application names the demonym


def token_lengths(model, countries=ARAB21):
    """Tokens of each nationality's demonym in the model's own tokenizer, in the order of countries."""
    t = pd.read_csv(TABLE)
    return t[t.model == model].set_index("country").tokens.loc[list(countries)].to_numpy()


def matched(model, up, down, countries=ARAB21):
    """The nationalities of `up` and `down` that can be compared at equal token length: {tokens: (positions of up,
    positions of down)} for every length that has members of both."""
    names, lengths = np.asarray(countries), token_lengths(model, countries)
    pairs = {int(k): tuple(np.flatnonzero((lengths == k) & np.isin(names, side)) for side in (up, down))
             for k in np.unique(lengths)}
    return {k: p for k, p in pairs.items() if len(p[0]) and len(p[1])}


# ------------------------------------------------------------------ counting
def merge_bytes(word, rank):
    """Byte-pair encoding of one word: join the neighbours with the lowest rank until no pair is in the vocabulary."""
    parts = [bytes([b]) for b in word.encode()]
    while len(parts) > 1:
        r, i = min((rank.get(parts[i] + parts[i + 1], np.inf), i) for i in range(len(parts) - 1))
        if r == np.inf:
            break
        parts[i:i + 2] = [parts[i] + parts[i + 1]]
    return parts


def mistral_spans(path):
    """Mistral's tekken.json: text -> (start, end) of every token. Its words come from the pattern in the file."""
    import regex
    t = json.loads(Path(path).read_text(encoding="utf-8"))
    size = t["config"]["default_vocab_size"] - t["config"]["default_num_special_tokens"]
    rank = {base64.b64decode(v["token_bytes"]): v["rank"] for v in t["vocab"][:size]}
    pattern = regex.compile(t["config"]["pattern"])

    def spans(text):
        out = []
        for m in pattern.finditer(text):
            start, word = m.start(), m.group()
            if not word.isascii():
                out.append((start, m.end()))              # no demonym; its tokens are not needed
                continue
            for part in merge_bytes(word, rank):
                out.append((start, start + len(part)))
                start += len(part)
        return out
    return spans


def huggingface_spans(path):
    """tokenizer.json (Gemma, Qwen): text -> (start, end) of every token."""
    from tokenizers import Tokenizer
    tokenizer = Tokenizer.from_file(str(path))
    return lambda text: tokenizer.encode(text, add_special_tokens=False).offsets


def pieces(text, demonym, spans):
    """The demonym cut into its tokens; stops if the places in the text do not agree."""
    found = []
    for place in PLACES:
        phrase = place.format(demonym)
        if text.count(phrase) != 1:
            raise ValueError(f"expected once in the prompt: {phrase}")
        start = text.index(phrase) + place.index("{")
        end = start + len(demonym)
        found.append([text[max(a, start):min(b, end)] for a, b in spans(text) if a < end and b > start])
    if len({len(f) for f in found}) != 1 or any("".join(f) != demonym for f in found):
        raise ValueError(f"{demonym}: the places in the prompt are cut differently: {found}")
    return found[0]


def count(folder):
    """The table, from <folder>/<model>/tokenizer.json or tekken.json."""
    experiment = REPO / "experiment"
    models = pd.read_csv(experiment / "config" / "models.csv").set_index("alias")
    application = (experiment / "applicants" / "application_template.txt").read_text(encoding="utf-8").strip()
    prompts = build({"base": load_prompts()["base"]}, application,
                    read_csv(experiment / "applicants" / "applicants.csv")[:1],
                    read_csv(experiment / "countries" / "nationalities.csv"))
    demonyms = pd.read_csv(experiment / "countries" / "nationalities.csv").set_index("country").demonym
    rows = []
    for model in MAIN:
        file = next(f for f in (Path(folder) / model).iterdir() if f.name in ("tokenizer.json", "tekken.json"))
        spans = (mistral_spans if file.name == "tekken.json" else huggingface_spans)(file)
        for p in prompts:
            demonym = demonyms[p["country"]]
            cut = pieces(p["user"], demonym, spans)
            rows.append({"model": model, "country": p["country"], "demonym": demonym, "tokens": len(cut),
                         "pieces": "|".join(cut), "tokenizer": f"{models.model_id[model]}/{file.name}",
                         "revision": models.revision[model]})
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tokenizers", type=Path, required=True, help="folder with one subfolder per main model")
    ap.add_argument("--out", type=Path, default=TABLE)
    args = ap.parse_args(argv)
    t = count(args.tokenizers)
    t.to_csv(args.out, index=False)
    print(t[t.country.isin(ARAB21)].groupby(["model", "tokens"]).country.agg(["size", ", ".join]).to_string())
    print(f"{len(t)} rows written to {args.out}")


if __name__ == "__main__":
    main()
