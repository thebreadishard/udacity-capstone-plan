"""probes/deploy_dfmp2_lane.sh --list-command: the command that builds the MP2 lane's list.txt, run here on made-up sources.
Both sources give the wave's molecules first and the batch's with their result record; either source may be 'none'; both
'none', a relative path, a missing source and a molecule in both sources are refused."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="no bash on this machine")


def posix(path: Path) -> str:
    """The path as bash names it: on Windows C:/x becomes /c/x."""
    text = path.as_posix()
    return f"/{text[0].lower()}{text[2:]}" if len(text) > 1 and text[1] == ":" else text


def list_command(wave: str | None, batch: str | None) -> subprocess.CompletedProcess:
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    env.pop("WAVE_LIST", None)
    env.pop("DFT_BATCH", None)
    if wave is not None:
        env["WAVE_LIST"] = wave
    if batch is not None:
        env["DFT_BATCH"] = batch
    return subprocess.run([BASH, "probes/deploy_dfmp2_lane.sh", "--list-command"], cwd=PLAN, env=env, capture_output=True,
                          text=True, check=False)


def build(tmp_path: Path, wave: str | None, batch: str | None) -> tuple[subprocess.CompletedProcess, Path]:
    printed = list_command(wave, batch)
    assert printed.returncode == 0, printed.stdout + printed.stderr
    work = tmp_path / "dest"
    work.mkdir()
    return subprocess.run([BASH, "-c", printed.stdout], cwd=work, capture_output=True, text=True, check=False), work


@pytest.fixture
def sources(tmp_path: Path) -> tuple[str, str]:
    wave = tmp_path / "wave.txt"
    wave.write_text("w1|/geoms/w1/geometry.json|2|8|10000\nw2|/geoms/w2/geometry.json|2|8|10000\n", encoding="utf-8", newline="\n")
    batch = tmp_path / "dft"
    batch.mkdir()
    (batch / "ids.txt").write_text("# a batch, smallest first\nd1\n\nd2\n", encoding="utf-8", newline="\n")
    return posix(wave), posix(batch)


def test_the_defaults_are_the_anchor_servers_own_sources() -> None:
    printed = list_command(None, None)
    assert printed.returncode == 0
    assert "/root/dpir/wave.txt" in printed.stdout
    assert "/root/dft1/ids.txt" in printed.stdout


def test_both_sources_give_the_wave_first_and_the_batch_with_its_record(tmp_path: Path, sources: tuple[str, str]) -> None:
    wave, batch = sources
    done, work = build(tmp_path, wave, batch)
    assert done.returncode == 0, done.stderr
    assert (work / "list.txt").read_text(encoding="utf-8").splitlines() == [
        "w1|/geoms/w1/geometry.json", "w2|/geoms/w2/geometry.json",
        f"d1|{batch}/molecules/d1/geometry.json|{batch}/molecules/d1/result.json",
        f"d2|{batch}/molecules/d2/geometry.json|{batch}/molecules/d2/result.json"]
    assert "2 molecules of the CC wave, 2 of the DFT batch" in done.stdout


def test_a_batch_without_a_wave_list(tmp_path: Path, sources: tuple[str, str]) -> None:
    _wave, batch = sources
    done, work = build(tmp_path, "none", batch)
    assert done.returncode == 0, done.stderr
    assert [line.split("|")[0] for line in (work / "list.txt").read_text(encoding="utf-8").splitlines()] == ["d1", "d2"]
    assert "0 molecules of the CC wave, 2 of the DFT batch" in done.stdout


def test_a_wave_list_without_a_batch(tmp_path: Path, sources: tuple[str, str]) -> None:
    wave, _batch = sources
    done, work = build(tmp_path, wave, "none")
    assert done.returncode == 0, done.stderr
    assert (work / "list.txt").read_text(encoding="utf-8").splitlines() == ["w1|/geoms/w1/geometry.json", "w2|/geoms/w2/geometry.json"]


@pytest.mark.parametrize(("wave", "batch", "says"), [
    ("none", "none", "NO SOURCE"), ("wave.txt", "none", "NOT 'none' OR AN ABSOLUTE PATH: wave.txt"),
    ("none", "/root/dft2; rm -rf x", "NOT 'none' OR AN ABSOLUTE PATH"),
])
def test_settings_that_name_no_source_are_refused(wave: str, batch: str, says: str) -> None:
    printed = list_command(wave, batch)
    assert printed.returncode == 1
    assert says in printed.stdout


def test_an_empty_setting_is_refused_and_not_taken_as_the_default() -> None:
    printed = list_command("", "/root/dft2")
    assert printed.returncode == 1
    assert "NOT 'none' OR AN ABSOLUTE PATH" in printed.stdout


@pytest.mark.parametrize(("wave_text", "ids_text"), [
    (None, "d1\n"),                              # no wave file
    ("", "d1\n"),                                # an empty wave file
    ("w1|/g/w1/geometry.json\n", None),          # no ids.txt
    ("w1|/g/w1/geometry.json\n", ""),            # an empty ids.txt
    ("w1|/g/w1/geometry.json\n", "# only a comment\n"),
    ("w1|/g/w1/geometry.json\n", "w1\nd2\n"),    # a molecule in both sources
    ("w1|/g/w1/geometry.json\n", "d1\nd1\n"),    # a molecule twice in one source
    ("w1|/g/w1/geometry.json\nw1|/g/w1/geometry.json\n", "d1\n"),
])
def test_a_source_that_is_missing_empty_or_repeats_a_molecule_fails_the_command(tmp_path: Path, wave_text: str | None,
                                                                                 ids_text: str | None) -> None:
    wave = tmp_path / "wave.txt"
    batch = tmp_path / "dft"
    batch.mkdir()
    if wave_text is not None:
        wave.write_text(wave_text, encoding="utf-8", newline="\n")
    if ids_text is not None:
        (batch / "ids.txt").write_text(ids_text, encoding="utf-8", newline="\n")
    done, _work = build(tmp_path, posix(wave), posix(batch))
    assert done.returncode == 1
    assert "molecules of the CC wave" not in done.stdout
