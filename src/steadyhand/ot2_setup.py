"""The environment OT-2 protocols are analysed and simulated in.

Opentrons moved the OT-2 to its own software line, so the releases that take Flex protocols refuse
OT-2 ones, and two releases cannot share an environment. `steadyhand setup-ot2` makes a second one,
once, with the release that still takes them. `rehearse` finds it there without being told.

Nothing is installed unless that command is run. An environment named by STEADYHAND_OT2_SIMULATE
comes first, for anyone who keeps their own.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

OT2_SIMULATOR = "STEADYHAND_OT2_SIMULATE"  # environment variable: an opentrons_simulate that still takes OT-2 files
HOME = "STEADYHAND_HOME"  # environment variable: where steadyhand keeps what it sets up, instead of ~/.steadyhand
RELEASE = "9.0.0"  # the release of Opentrons' software the OT-2 checks were measured with
SET_UP = "Set up the release that still takes them, once, with: steadyhand setup-ot2"

# Pythons this release loads on with every dependency prebuilt: it needs numpy<2, which has no wheel for 3.13.
GOOD = ((3, 12), (3, 11), (3, 10))


class SetupFailed(Exception):
  """The environment could not be made; the message says why."""


def folder() -> Path:
  home = os.environ.get(HOME, "")
  return (Path(home).expanduser() if home else Path.home() / ".steadyhand") / f"opentrons-{RELEASE}"


def _program(environment: Path, name: str) -> Path:
  """A program in a virtual environment: Windows keeps them in another folder, with an ending."""
  return environment / "Scripts" / f"{name}.exe" if os.name == "nt" else environment / "bin" / name


def simulator() -> str:
  """The opentrons_simulate that takes OT-2 files: the one the environment names, else the one set up here, else ''."""
  named = os.environ.get(OT2_SIMULATOR, "")
  if named:
    return named
  ours = _program(folder(), "opentrons_simulate")
  return str(ours) if ours.exists() else ""


def python_beside(command: str) -> Optional[Path]:
  """The Python of the environment a program belongs to."""
  for name in ("python", "python.exe"):
    if (Path(command).parent / name).exists():
      return Path(command).parent / name
  return None


def _version(command: List[str]) -> Optional[Tuple[int, int]]:
  try:
    ran = subprocess.run(
      [*command, "-c", "import sys; print(*sys.version_info[:2])"], capture_output=True, text=True, timeout=60
    )
    major, minor = ran.stdout.split()
    return int(major), int(minor)
  except (OSError, ValueError, subprocess.TimeoutExpired):
    return None


def choose_python(asked: Optional[str] = None) -> List[str]:
  """The Python to build on: the one asked for, else this one if it will do, else another found here."""
  if asked:
    version = _version([asked])
    if version is None:
      raise SetupFailed(f"{asked} is not a Python that runs here")
    if version not in GOOD:
      raise SetupFailed(f"{asked} is Python {version[0]}.{version[1]}; Opentrons' OT-2 release needs 3.10, 3.11 or 3.12")
    return [asked]
  if sys.version_info[:2] in GOOD:
    return [sys.executable]
  for version in GOOD:
    name = f"{version[0]}.{version[1]}"
    for command in ([f"python{name}"], ["py", f"-{name}"]):
      if shutil.which(command[0]) and _version(command) == version:
        return command
  raise SetupFailed(
    f"Opentrons' OT-2 release needs Python 3.10, 3.11 or 3.12. This is {sys.version_info[0]}.{sys.version_info[1]} and "
    "none of them was found. Install one, then: steadyhand setup-ot2 --python PATH_TO_IT"
  )


def _run(command: List[str], doing: str) -> None:
  try:
    ran = subprocess.run(command, capture_output=True, text=True, timeout=1800)
  except (OSError, subprocess.TimeoutExpired) as error:
    raise SetupFailed(f"{doing} failed: {error}") from None
  if ran.returncode != 0:
    said = (ran.stderr or ran.stdout).strip().splitlines()
    raise SetupFailed(f"{doing} failed: {said[-1] if said else 'no reason given'}")


def set_up(asked: Optional[str] = None) -> Path:
  """Make the environment and return its opentrons_simulate. One that is already there is left alone."""
  place = folder()
  program = _program(place, "opentrons_simulate")
  if program.exists():
    return program
  if place.exists():
    raise SetupFailed(f"{place} is there but is not finished. Delete that folder and run this again")
  base = choose_python(asked)
  place.parent.mkdir(parents=True, exist_ok=True)
  try:
    _run([*base, "-m", "venv", str(place)], "making the environment")
    _run([str(_program(place, "python")), "-m", "pip", "install", "--quiet", f"opentrons=={RELEASE}"], "installing Opentrons' software")
    _run([str(_program(place, "python")), "-c", "from opentrons import simulate"], "loading Opentrons' simulator")
  except BaseException:  # also when it is interrupted: half an environment would be taken for a whole one
    shutil.rmtree(place, ignore_errors=True)
    raise
  return program
