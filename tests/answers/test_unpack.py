import gzip

import pytest

from pipeline.answers import unpack


def test_pack_and_unpack_give_the_same_bytes_back(tmp_path):
    path = tmp_path / "run9" / "answers.csv"
    path.parent.mkdir()
    content = 'model,reason\r\ngemma,"in order, no ground"\r\nqwen,"café"\r\n'.encode()
    path.write_bytes(content)
    unpack.main(["--pack"], tmp_path, ["run9/answers.csv"])
    first = unpack.packed(path).read_bytes()
    assert first[3] == 0 and first[4:8] == bytes(4)                        # no file name and no date in the header
    unpack.main(["--pack"], tmp_path, ["run9/answers.csv"])
    assert unpack.packed(path).read_bytes() == first
    path.unlink()
    unpack.main([], tmp_path, ["run9/answers.csv"])
    assert path.read_bytes() == content
    unpack.main([], tmp_path, ["run9/answers.csv"])                          # already there: nothing to do
    assert [p.name for p in path.parent.iterdir()] == ["answers.csv", "answers.csv.gz"]


def test_a_different_file_is_not_overwritten(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    for path in (a, b):
        path.write_bytes(b"packed")
        unpack.pack(path)
    a.write_bytes(b"my own changes")
    b.unlink()
    with pytest.raises(SystemExit, match="a.csv"):
        unpack.main([], tmp_path, ["a.csv", "b.csv"])
    assert a.read_bytes() == b"my own changes"
    assert b.read_bytes() == b"packed"                                     # the others are still restored


def test_every_packed_file_of_the_repository_can_be_read():
    for name in unpack.FILES:
        if name in unpack.HELD_BACK and not unpack.packed(unpack.PROCESSED / name).exists():
            continue
        with gzip.open(unpack.packed(unpack.PROCESSED / name), "rt", encoding="utf-8", newline="") as f:
            assert "," in f.readline()


def test_only_the_judge_files_may_be_missing(tmp_path, capsys):
    unpack.main([], tmp_path, unpack.HELD_BACK)
    unpack.main(["--pack"], tmp_path, unpack.HELD_BACK)
    assert capsys.readouterr().out.count("left out") == 2 * len(unpack.HELD_BACK)
    assert not list(tmp_path.iterdir())
    with pytest.raises(FileNotFoundError):
        unpack.main([], tmp_path, ["run2/answers.csv"])


def test_run_1_keeps_the_first_wording_only(tmp_path):
    released = tmp_path / unpack.RUN1_RELEASED
    released.parent.mkdir(parents=True)
    released.write_text('wording,reason\r\n1,"a, b"\r\n2,c\r\n1,"two\nlines"\r\n', encoding="utf-8", newline="")
    unpack.main([], tmp_path, [])
    run1 = tmp_path / unpack.RUN1
    assert run1.read_bytes() == b'wording,reason\r\n1,"a, b"\r\n1,"two\nlines"\r\n'
    run1.write_bytes(b"already there")
    unpack.main([], tmp_path, [])
    assert run1.read_bytes() == b"already there"
