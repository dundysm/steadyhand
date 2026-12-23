"""The environment kept for OT-2 protocols: where it is found, and what happens when it cannot be made."""

import subprocess
import sys

import pytest

from steadyhand import opentrons_import as oi
from steadyhand import ot2_setup as setup
from steadyhand.cli import main


@pytest.fixture
def home(monkeypatch, tmp_path):
  monkeypatch.setenv(setup.HOME, str(tmp_path / "home"))
  monkeypatch.delenv(setup.OT2_SIMULATOR, raising=False)
  return tmp_path / "home"


def made(environment):
  """An environment with nothing in its programs."""
  for name in ("python", "opentrons_simulate"):
    program = setup._program(environment, name)
    program.parent.mkdir(parents=True, exist_ok=True)
    program.write_text("")
  return setup._program(environment, "opentrons_simulate")


def test_the_environment_set_up_here_is_found_and_one_that_is_named_comes_first(home, monkeypatch):
  assert setup.simulator() == ""
  program = made(setup.folder())
  assert setup.simulator() == str(program)
  assert str(setup._program(setup.folder(), "python")) in [python for python, _ in oi._interpreters()]
  monkeypatch.setenv(setup.OT2_SIMULATOR, "/elsewhere/opentrons_simulate")
  assert setup.simulator() == "/elsewhere/opentrons_simulate"


def test_the_python_beside_the_simulator_is_found_with_the_ending_windows_gives_it(tmp_path):
  (tmp_path / "python.exe").write_text("")
  assert setup.python_beside(str(tmp_path / "opentrons_simulate.exe")) == tmp_path / "python.exe"
  assert setup.python_beside(str(tmp_path / "nowhere" / "opentrons_simulate")) is None


def test_a_setup_that_fails_leaves_nothing_behind_and_says_why(home, monkeypatch, capsys):
  monkeypatch.setattr(setup, "choose_python", lambda asked: [sys.executable])

  def run(command, doing):
    if "pip" in command:
      raise setup.SetupFailed(f"{doing} failed: no network")
    made(setup.folder())

  monkeypatch.setattr(setup, "_run", run)
  assert main(["setup-ot2"]) == 1
  said = capsys.readouterr().out
  assert "setup-ot2: FAIL" in said and "no network" in said
  assert not setup.folder().exists() and setup.simulator() == ""


def test_an_environment_already_there_is_left_alone_and_half_of_one_is_not_deleted(home, monkeypatch):
  monkeypatch.setattr(setup, "_run", lambda command, doing: pytest.fail("nothing should be run"))
  setup.folder().mkdir(parents=True)
  with pytest.raises(setup.SetupFailed, match="not finished"):
    setup.set_up()
  assert setup.folder().exists()
  program = made(setup.folder())
  assert setup.set_up() == program


def test_a_python_opentrons_cannot_use_is_refused_by_its_version(monkeypatch):
  monkeypatch.setattr(setup, "_version", lambda command: (3, 13))
  with pytest.raises(setup.SetupFailed, match="is Python 3.13"):
    setup.choose_python("python3.13")
  monkeypatch.setattr(sys, "version_info", (3, 13, 0))
  with pytest.raises(setup.SetupFailed, match="--python"):
    setup.choose_python()


def test_an_opentrons_that_does_not_load_on_this_python_says_which_python_to_use(home, monkeypatch, tmp_path):
  def run(command, **kwargs):
    said = "For further information visit https://errors.pydantic.dev/2.14/u/typed-dict-version"
    return subprocess.CompletedProcess(command, 1, "", said)

  script = tmp_path / "mine.py"
  script.write_text("")
  monkeypatch.setattr(oi, "_interpreters", lambda: [(sys.executable, "here")])
  monkeypatch.setattr(oi.subprocess, "run", run)
  with pytest.raises(oi.ImportFailed, match="Python 3.12 environment"):
    oi.analyse(script)
