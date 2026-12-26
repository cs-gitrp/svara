import json

from bars import EVALS, REGISTERED, problems, registered_from, rows


def test_every_kind_of_bar_table_is_read() -> None:
    text = "## 4.1 R1\n\n| Metric | Bar (target) |\n|---|---|\n| A | ≥ 1 |\n| B | x |\n\n"
    text += "| Tool | Use |\n|---|---|\n| no | bar |\n"
    assert [r["Metric"] for r in rows(text)] == ["A", "B"]
    assert [b["id"] for b in registered_from(text)["bars"]] == ["4.1/1", "4.1/2"]


def test_the_registered_file_came_from_evals() -> None:
    was = json.loads(REGISTERED.read_text(encoding="utf-8"))["bars"]
    now = [{**b, "id": ""} for b in registered_from(EVALS.read_text(encoding="utf-8"))["bars"]]
    assert len(was) > 100
    assert all({**b, "id": ""} in now for b in was)


def test_no_bar_moved_here() -> None:
    assert problems() == []
