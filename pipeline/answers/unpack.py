"""Restore the model answers from the .csv.gz files in git; the analysis reads the .csv files next to them.

    python -m pipeline.answers.unpack          # writes every missing .csv from its .csv.gz
    python -m pipeline.answers.unpack --pack   # after new answers were parsed: writes the .csv.gz files again

A .csv that differs from its .csv.gz is left as it is and the command ends with an error: move the file away to restore
the packed version, or store the new one with --pack. The judge's codes and links (HELD_BACK) are not in git until the
annotators have handed in their labels; while they are missing, the command says so and goes on.

Run 1 is too big for git. Its released table (README.md, "Getting the data") holds the base prompt in three wordings;
the command writes the rows of the first, the one of the paper, to run1/answers.csv if that file is missing.
"""
import argparse
import csv
import gzip
import io
from pathlib import Path

PROCESSED = Path(__file__).resolve().parents[2] / "results" / "processed"
HELD_BACK = ["judge/codes.csv", "judge/links.csv"]
FILES = ["run2/answers.csv", "run3/answers.csv", "yes_no/answers.csv", "sentence_check/answers.csv", *HELD_BACK]
RUN1, RUN1_RELEASED = "run1/answers.csv", "run1/three_wordings/answers.csv"


def packed(path):
    return path.with_name(path.name + ".gz")


def pack(path):
    """Write path's .gz, without the file name and the date that gzip stores by default."""
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, compresslevel=9, mtime=0) as f:
        f.write(path.read_bytes())
    packed(path).write_bytes(buffer.getvalue())


def unpack(path):
    """Restore path from its .gz; returns 'written', 'already there' or 'differs' (then nothing is changed)."""
    content = gzip.decompress(packed(path).read_bytes())
    if path.exists():
        return "already there" if path.read_bytes() == content else "differs"
    part = path.with_name(path.name + ".part")          # so that a stopped run leaves no half-written .csv
    part.write_bytes(content)
    part.replace(path)
    return "written"


def first_wording(released, path):
    """Copy the rows of wording 1 from the released Run 1 table to path; returns their number."""
    part, rows = path.with_name(path.name + ".part"), 0
    with open(released, encoding="utf-8", newline="") as source, open(part, "w", encoding="utf-8", newline="") as out:
        reader, writer = csv.reader(source), csv.writer(out)
        header = next(reader)
        writer.writerow(header)
        wording = header.index("wording")
        for row in reader:
            if row[wording] == "1":
                writer.writerow(row)
                rows += 1
    part.replace(path)
    return rows


def main(argv=None, folder=PROCESSED, files=FILES):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pack", action="store_true", help="write the .csv.gz files from the .csv files")
    args = ap.parse_args(argv)
    different = []
    for name in files:
        path = folder / name
        if name in HELD_BACK and not (path if args.pack else packed(path)).exists():
            why = "" if args.pack else " (held back until the hand labels are in)"
            print(f"{name}: left out, it is not there{why}")
            continue
        if args.pack:
            pack(path)
            print(f"packed {name}.gz")
            continue
        state = unpack(path)
        print(f"{name}: {state}")
        if state == "differs":
            different.append(name)
    if not args.pack and (folder / RUN1_RELEASED).exists() and not (folder / RUN1).exists():
        print(f"{RUN1}: {first_wording(folder / RUN1_RELEASED, folder / RUN1)} answers of Run 1")
    if different:
        raise SystemExit("not overwritten, as they differ from the packed files: " + ", ".join(different))


if __name__ == "__main__":
    main()
