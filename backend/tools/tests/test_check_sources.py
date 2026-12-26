from pathlib import Path

import pytest
from check_sources import ROOT, problems


def write(root: Path, name: str, text: str = "") -> str:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return name


@pytest.mark.parametrize(
    "line",
    [
        "import yt_dlp",
        "from pytube import YouTube",
        'subprocess.run(["yt-dlp", url])',
        "pip install youtube-dl",
        'import ytdl from "ytdl-core"',
        'fetch("https://www.youtube.com/watch?v=abc")',
        "spotdl==4.2",
    ],
)
def test_a_planted_downloader_is_caught(tmp_path: Path, line: str) -> None:
    assert problems(tmp_path, [write(tmp_path, "backend/ml/get.py", line)])


def test_ordinary_code_and_words_are_left_alone(tmp_path: Path) -> None:
    files = [
        write(tmp_path, "a.py", "# we never take sound from YouTube\nimport numpy as np\n"),
        write(tmp_path, "notes.md", "yt-dlp is blocked here"),
    ]
    assert problems(tmp_path, files) == []


def test_a_sound_needs_a_maker_and_a_licence(tmp_path: Path) -> None:
    sound = write(tmp_path, "frontend/na.wav")
    assert problems(tmp_path, [sound]) == ["frontend/na.wav: not listed in media.csv"]
    write(tmp_path, "media.csv", "file,made_by,licence,source\nfrontend/na.wav,someone,,here\n")
    assert "lacks" in problems(tmp_path, [sound])[0]
    write(tmp_path, "media.csv", "file,made_by,licence,source\nfrontend/na.wav,someone,CC0-1.0,here\n")
    assert problems(tmp_path, [sound]) == []
    assert "not in the repo" in problems(tmp_path, [])[0]


def test_agpl_packages_cannot_become_dependencies(tmp_path: Path) -> None:
    assert problems(tmp_path, [write(tmp_path, "pyproject.toml", 'dependencies = ["essentia>=2.1"]')])
    assert problems(tmp_path, [write(tmp_path, "package.json", '{"dependencies": {"essentia.js": "0.1.3"}}')])
    assert problems(tmp_path, [write(tmp_path, "pyproject.toml", 'description = "the essential engine"')]) == []


def test_this_repo_keeps_its_promises() -> None:
    assert problems(ROOT) == []
