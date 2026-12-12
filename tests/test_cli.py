"""What the commands print, and how."""

import json
import subprocess

import pytest

from steadyhand._colour import GREEN, RED, paint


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


def test_json_flag_with_passing_check():
  result = subprocess.run(
    ["steadyhand", "check", "examples/serial_dilution.yaml", "--json"],
    capture_output=True, text=True, cwd="/home/user/issue-factory/repos/steadyhand-1",
  )
  assert result.returncode == 0
  data = json.loads(result.stdout)
  assert data["ok"] is True
  assert data["name"] == "Two-fold serial dilution across a 96-well plate"
  assert "summary" in data
  assert "liquid_usage" in data
  assert "problems" in data


def test_json_flag_with_failing_check():
  result = subprocess.run(
    ["steadyhand", "check", "/tmp/bad_protocol.yaml", "--json"],
    capture_output=True, text=True,
  )
  assert result.returncode == 1
  data = json.loads(result.stdout)
  assert data["ok"] is False
  assert data["name"] == "Bad protocol"
  assert len(data["problems"]) > 0
  assert "where" in data["problems"][0]
  assert "message" in data["problems"][0]


def test_json_flag_with_missing_file():
  result = subprocess.run(
    ["steadyhand", "check", "/tmp/definitely_missing_file_xyz.yaml", "--json"],
    capture_output=True, text=True,
  )
  assert result.returncode == 1
  data = json.loads(result.stdout)
  assert data["ok"] is False
  assert "problems" in data
  problem_messages = [p["message"] for p in data["problems"]]
  assert any("cannot find" in m for m in problem_messages)


def test_json_flag_with_moves():
  result = subprocess.run(
    ["steadyhand", "check", "examples/serial_dilution.yaml", "--json", "--moves"],
    capture_output=True, text=True,
    cwd="/home/user/issue-factory/repos/steadyhand-1",
  )
  assert result.returncode == 0
  data = json.loads(result.stdout)
  assert data["ok"] is True
  assert len(data["moves"]) > 0
  move = data["moves"][0]
  assert "step" in move
  assert "kind" in move
  assert "volume" in move


def test_without_json_output_is_unchanged():
  result_text = subprocess.run(
    ["steadyhand", "check", "examples/serial_dilution.yaml"],
    capture_output=True, text=True,
    cwd="/home/user/issue-factory/repos/steadyhand-1",
  )
  result_json = subprocess.run(
    ["steadyhand", "check", "examples/serial_dilution.yaml", "--json"],
    capture_output=True, text=True,
    cwd="/home/user/issue-factory/repos/steadyhand-1",
  )
  # Without --json, the output should contain the text report format
  assert "steadyhand check:" in result_text.stdout
  # With --json, it should be valid JSON
  data = json.loads(result_json.stdout)
  assert data["ok"] is True
