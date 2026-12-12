"""The robots steadyhand can plan for, and the software each one is driven through.

A protocol file says what to do. A robot here says how that becomes a program: `plan` makes the
choices, `emit` writes the program, and `rehearse` runs the plan through whatever can check it
without the machine. Adding a robot means adding one entry to `ROBOTS`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple

from .protocol import Check


@dataclass(frozen=True)
class Robot:
  name: str  # what a protocol file or --robot says
  title: str
  through: str  # the software the emitted program talks to
  program: str  # what `emit` writes
  rehearsal: Tuple[str, ...]  # what `rehearse` checks on this robot
  plan: Callable[..., Any]  # (checked, choices) -> a plan with .ok, .problems and .report(); on an Opentrons
  # robot also gripper=True, for a plate carried by the Flex Gripper and not by a person
  emit: Callable[..., str]  # (plan, source=) -> the program
  takes_plan_file: bool = False  # whether `--plan` can override the planner's choices
  load_choices: Optional[Callable[..., Any]] = None  # (path) -> the choices a plan file carries
  dump_choices: Optional[Callable[..., str]] = None  # (plan, source=) -> a plan file's text


def _hamilton_plan(checked: Check, choices=None):
  from .planner import plan

  return plan(checked, choices)


def _hamilton_emit(planned, *, source: str = "") -> str:
  from .planner import emit

  return emit(planned, source=source)


def _hamilton_load_choices(path):
  from .planner import load_choices

  return load_choices(path)


def _hamilton_dump_choices(planned, *, source: str = "") -> str:
  from .planner import dump_choices

  return dump_choices(planned, source=source)


def _opentrons(
  profile_name: str,
) -> Tuple[Callable[..., Any], Callable[..., str], Callable[..., Any], Callable[..., str]]:
  def plan(checked: Check, choices=None, gripper: bool = False):
    from . import opentrons_robots

    return opentrons_robots.plan(
      checked, opentrons_robots.PROFILES[profile_name], choices, gripper=gripper
    )

  def emit(planned, *, source: str = "") -> str:
    from . import opentrons_robots

    return opentrons_robots.emit(planned, source=source)

  def load_choices(path):
    from . import opentrons_robots

    return opentrons_robots.load_choices(path, profile_name)

  def dump_choices(planned, *, source: str = "") -> str:
    from . import opentrons_robots

    return opentrons_robots.dump_choices(planned, source=source)

  return plan, emit, load_choices, dump_choices


_PHYSICS = (
  "PyLabRobot's own tip and volume tracking",
  "collisions, in a physics replay of every move",
  "tip depth against the liquid in each well",
  "spacing between channels",
)
_SIMULATOR = (
  "PyLabRobot's tip and volume tracking, on a deck built from Opentrons' labware definitions",
  "collisions, in a physics replay of every move",
  "tip depth against the liquid in each well",
  "Opentrons' own simulator: that its software accepts the protocol file",
)

DEFAULT = "hamilton-starlet"

_flex_plan, _flex_emit, _flex_load_choices, _flex_dump_choices = _opentrons("opentrons-flex")
_ot2_plan, _ot2_emit, _ot2_load_choices, _ot2_dump_choices = _opentrons("opentrons-ot2")

ROBOTS: Dict[str, Robot] = {
  "hamilton-starlet": Robot(
    "hamilton-starlet",
    "Hamilton STARlet",
    "PyLabRobot",
    "a PyLabRobot script",
    _PHYSICS,
    _hamilton_plan,
    _hamilton_emit,
    takes_plan_file=True,
    load_choices=_hamilton_load_choices,
    dump_choices=_hamilton_dump_choices,
  ),
  "opentrons-flex": Robot(
    "opentrons-flex",
    "Opentrons Flex",
    "Opentrons' Python API",
    "an Opentrons protocol",
    _SIMULATOR,
    _flex_plan,
    _flex_emit,
    takes_plan_file=True,
    load_choices=_flex_load_choices,
    dump_choices=_flex_dump_choices,
  ),
  "opentrons-ot2": Robot(
    "opentrons-ot2",
    "Opentrons OT-2",
    "Opentrons' Python API",
    "an Opentrons protocol",
    _SIMULATOR,
    _ot2_plan,
    _ot2_emit,
    takes_plan_file=True,
    load_choices=_ot2_load_choices,
    dump_choices=_ot2_dump_choices,
  ),
}


def choose(asked: Optional[str], in_file: str = "") -> Robot:
  """The robot to plan for: what was asked for, else what the file says, else the Hamilton."""
  name = asked or in_file or DEFAULT
  if name not in ROBOTS:
    raise KeyError(f"no robot called {name!r}; known: {', '.join(ROBOTS)}")
  return ROBOTS[name]
