import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from svara_schema import MOST, Phrase
from svara_schema.phrase import Kind, Owner

YAMAN = Path(__file__).resolve().parents[3] / "frontend" / "web" / "public" / "phrases" / "yaman.json"


def test_a_phrase_from_rust_comes_back_exactly() -> None:
    there = json.loads(YAMAN.read_text(encoding="utf-8"))
    assert json.loads(Phrase.model_validate(there).model_dump_json()) == there


def test_a_field_we_do_not_know_is_refused() -> None:
    there = json.loads(YAMAN.read_text(encoding="utf-8"))
    with pytest.raises(ValidationError):
        Phrase.model_validate(there | {"youtube": "x"})


def test_nothing_from_a_tab_may_leave_the_moment() -> None:
    for owner in Owner:
        assert not any(MOST[Kind.tab, owner].model_dump().values())
    assert not any(MOST[kind, Owner.other].share for kind in Kind)
