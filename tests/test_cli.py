"""What the commands print, and how."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from steadyhand.cli import main

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

STEPS = """
steadyhand: 0.1
name: every kind of move
labware:
  plate: {type: Cor_96_wellplate_360ul_Fb}
  reservoir: {type: nest_1_troughplate_195000uL_Vb}
liquids:
  buffer: {in: reservoir/A1, volume: 20 mL}
  sample: {in: plate/A1, volume: 200 uL}
steps:
  - transfer: {from: plate/A1, to: plate/A2, volume: 50 uL}
  - wait: {duration: 2 min}
  - pause: Spin the plate 1 min at 1000 g and put it back.
  - magnet: {plate: plate, state: on}
  - magnet: {plate: plate, state: off}
  - transfer: {from: reservoir/A1, to: plate/A2, volume: 50 uL, mix_after: {times: 3, volume: 40 uL}}
  - transfer: {from: plate/A2, to: waste, volume: all, draw_from: 0.5 mm}
"""


def check_json(capsys: pytest.CaptureFixture[str], *args: str | Path) -> tuple[int, dict[str, Any]]:
  code = main(["check", *map(str, args), "--json"])
  out = capsys.readouterr().out
  return code, json.loads(out)  # fails unless stdout holds the JSON and nothing else


def test_check_json_prints_valid_json_and_exits_zero_for_a_passing_protocol(
  capsys: pytest.CaptureFixture[str],
) -> None:
  code, doc = check_json(capsys, EXAMPLES / "serial_dilution.yaml")
  assert code == 0
  assert doc["ok"] is True
  assert doc["name"] == "Two-fold serial dilution across a 96-well plate"
  assert (doc["transfers"], doc["mixes"], doc["tips"]) == (184, 88, 89)
  assert doc["discarded_ul"] == pytest.approx(800.0)
  assert doc["liquids"] == {
    "buffer": {"used_ul": 8800.0, "supplied_ul": 20000.0},
    "sample": {"used_ul": 800.0, "supplied_ul": 1600.0},
  }
  assert doc["problems"] == []
  assert "moves" not in doc


def test_check_json_with_moves_lists_every_move_the_steps_expand_into(capsys: pytest.CaptureFixture[str]) -> None:
  code, doc = check_json(capsys, EXAMPLES / "serial_dilution.yaml", "--moves")
  assert code == 0
  moves = doc["moves"]
  assert len(moves) == 184 + 88
  transfer = next(m for m in moves if m["kind"] == "transfer")
  assert set(transfer) == {"step", "kind", "tip", "source", "destination", "volume_ul"}
  mix = next(m for m in moves if m["kind"] == "mix")
  assert set(mix) == {"step", "kind", "tip", "well", "volume_ul", "times"}
  assert any(m["kind"] == "transfer" and m["destination"] == "waste" for m in moves)


def test_check_json_keeps_what_tells_waits_pauses_and_magnet_steps_apart(
  tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
  path = tmp_path / "steps.yaml"
  path.write_text(STEPS)
  code, doc = check_json(capsys, path, "--moves")
  assert code == 0, doc["problems"]
  waits = [m for m in doc["moves"] if m["kind"] == "wait"]
  assert waits == [
    {"step": 1, "kind": "wait", "seconds": 120.0},
    {"step": 2, "kind": "wait", "text": "Spin the plate 1 min at 1000 g and put it back."},
    {"step": 3, "kind": "wait", "magnet": "on", "plate": "plate"},
    {"step": 4, "kind": "wait", "magnet": "off", "plate": "plate"},
  ]
  assert (doc["wait_seconds"], doc["pauses"], doc["magnet_steps"], doc["magnet_plate"]) == (120.0, 1, 2, "plate")
  emptied = doc["moves"][-1]
  assert emptied["destination"] == "waste" and emptied["height_mm"] == 0.5
  assert emptied["volume_ul"] == pytest.approx(100.0)  # `volume: all` as it was resolved, not -1


def test_check_json_lists_a_declared_liquid_that_is_never_drawn_from(
  tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
  path = tmp_path / "into.yaml"
  path.write_text(STEPS.replace("from: plate/A1, to: plate/A2", "from: reservoir/A1, to: plate/A1"))
  code, doc = check_json(capsys, path)
  assert code == 0
  assert doc["liquids"]["sample"] == {"used_ul": 0.0, "supplied_ul": 200.0}


def test_check_json_prints_problems_and_exits_one_when_the_liquid_check_fails(
  tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
  path = tmp_path / "short.yaml"
  path.write_text(STEPS.replace("volume: 50 uL}", "volume: 250 uL}", 1))
  code, doc = check_json(capsys, path)
  assert code == 1
  assert doc["ok"] is False
  assert doc["problems"]
  assert all(set(p) == {"where", "message"} and all(isinstance(v, str) for v in p.values()) for p in doc["problems"])
  assert any(p["where"] == "steps[0]" for p in doc["problems"])
  assert doc["liquids"]["sample"]["supplied_ul"] == 200.0


def test_check_json_reports_an_unresolved_volume_as_null(
  tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
  path = tmp_path / "empty.yaml"
  path.write_text(STEPS.replace("from: plate/A2, to: waste", "from: plate/A3, to: waste"))
  code, doc = check_json(capsys, path, "--moves")
  assert code == 1
  assert doc["problems"][0]["where"] == "steps[6]"
  assert doc["moves"][-1]["volume_ul"] is None


@pytest.mark.parametrize(
  "content",
  [
    None,
    ":\n  [\n",
    "name: 2025-13-01",
    STEPS.replace("volume: 50 uL}", "volume: 50 parsecs}", 1),
    "folder",
    b"\xff",
  ],
  ids=["missing", "not yaml", "invalid date", "bad field", "a folder", "not text"],
)
def test_check_json_prints_read_problems_in_the_same_shape_when_the_file_cannot_be_read(
  tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str | bytes | None,
) -> None:
  path = tmp_path / "protocol.yaml"
  if content == "folder":
    path.mkdir()
  elif isinstance(content, bytes):
    path.write_bytes(content)
  elif content is not None:
    path.write_text(content)
  code, doc = check_json(capsys, path, "--moves")
  assert code == 1
  assert doc["ok"] is False and doc["name"] is None
  assert doc["problems"]
  assert all(set(p) == {"where", "message"} and all(isinstance(v, str) for v in p.values()) for p in doc["problems"])


def test_check_json_is_not_painted_even_when_colour_is_forced(
  monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
  from steadyhand._colour import Painted

  monkeypatch.setenv("FORCE_COLOR", "1")
  monkeypatch.delenv("NO_COLOR", raising=False)
  for path in (EXAMPLES / "serial_dilution.yaml", EXAMPLES / "does_not_exist.yaml"):
    main(["check", str(path), "--json"])
    assert not isinstance(sys.stdout, Painted)
    out = capsys.readouterr().out
    assert "\033[" not in out
    json.loads(out)


def test_check_without_json_prints_the_text_report(capsys: pytest.CaptureFixture[str]) -> None:
  assert main(["check", str(EXAMPLES / "serial_dilution.yaml")]) == 0
  out = capsys.readouterr().out
  assert out.startswith("steadyhand check: PASS  Two-fold serial dilution across a 96-well plate\n")
  assert "  buffer: uses 8800 uL of 20000 uL supplied\n" in out
  assert "{" not in out


def test_a_verdict_is_coloured_and_other_lines_are_left_alone():
  from steadyhand._colour import GREEN, RED, paint

  assert GREEN in paint("steadyhand check: PASS  PCR plate setup")
  assert GREEN in paint("steadyhand plan: OK  PCR plate setup")
  assert RED in paint("steadyhand rehearsal: FAIL")
  assert RED in paint("  collisions: 8")
  assert paint("  collisions: 0") == "  collisions: 0"
  assert paint("  buffer: uses 8800 uL of 20000 uL supplied") == "  buffer: uses 8800 uL of 20000 uL supplied"


def test_colour_is_only_for_a_terminal_that_wants_it(monkeypatch):
  import io

  from steadyhand._colour import wanted

  monkeypatch.delenv("FORCE_COLOR", raising=False)
  monkeypatch.delenv("NO_COLOR", raising=False)
  assert not wanted(io.StringIO())
  monkeypatch.setenv("FORCE_COLOR", "1")
  assert wanted(io.StringIO())
  monkeypatch.setenv("NO_COLOR", "1")
  assert not wanted(io.StringIO())
