"""The plan of pipeline.reproduce: every step can start, the order works, and a missing input leaves its steps out."""
from importlib.util import find_spec

from pipeline import reproduce
from pipeline.reproduce import CODES, KEY, RUN1, SIMULATIONS, STEPS


def test_steps_name_real_modules_and_earlier_steps():
    before = set()
    for name, (command, after, _) in STEPS.items():
        assert find_spec(command.split()[0]), command
        assert before.issuperset(after), f"{name} waits for a step that comes later"
        before.add(name)


def left_out(tmp_path, monkeypatch, capsys, there=(), argv=()):
    """The steps not started when only the files in `there` exist (no step is really run)."""
    for name in there:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).touch()
    monkeypatch.setattr(reproduce, "REPO", tmp_path)
    started = []
    monkeypatch.setattr(reproduce, "run", lambda name, options: started.append((name, options)) or (
        name, 0, "x.csv is not there\ndone", 0))
    reproduce.main(list(argv))
    missing = set(STEPS) - {name for name, _ in started}
    assert {name for name, options in started if options} == (set(SIMULATIONS) if argv else set())
    lines = capsys.readouterr().out.splitlines()
    assert lines.count("  x.csv is not there") == len(started) and "done" not in lines
    last = lines[-1]
    assert not missing or (last.startswith("Not written again") and all(name in last for name in missing))
    return missing


def test_missing_inputs_leave_their_steps_out(tmp_path, monkeypatch, capsys):
    run1, codes = {"run1_base", "prompt_versions", "run1_checks"}, {"reasons", "coverage"}
    assert left_out(tmp_path, monkeypatch, capsys, argv=["--quick"]) == run1 | codes | {"model_coders"}
    assert left_out(tmp_path, monkeypatch, capsys, there=[RUN1]) == codes | {"model_coders"}
    assert left_out(tmp_path, monkeypatch, capsys, there=[RUN1, CODES, KEY]) == set()
