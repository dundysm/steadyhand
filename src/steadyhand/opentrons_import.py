"""Rehearse an Opentrons protocol somebody already has.

steadyhand's own path starts from a protocol file and plans it. This one starts from the other
end: a Python protocol written for an Opentrons Flex or OT-2 by a person, by Protocol Designer
or by a model. Opentrons' software analyses it (the same analysis its app runs when a protocol
is imported), which gives every command the robot would be sent. Those commands are then

* followed for liquid: what each well holds, what a tip draws and where it ends up, and
* replayed in the physics scene, on a deck built from the labware definitions the analysis names.

Opentrons' analysis says whether the robot would accept the protocol. It does not say whether a
well is asked for more than it holds, is filled past its rim, or is drawn from with the tip above
the liquid. That is what this adds.

Nothing here changes the protocol. What is not rehearsed is said by name: see `Imported.report`.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import tempfile
import warnings
from collections import Counter
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import AbstractSet, Any, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

from .opentrons_robots import FLEX, OT2, Profile, _definitions
from .ot2_setup import SET_UP, python_beside
from .ot2_setup import simulator as ot2_simulator
from .record import RecordingBackend, Step
from .replay import Rehearsal, is_waste, rehearse

WASTE = "waste"  # the stand-in for the trash in the replay: a reservoir beside the deck
WASTE_TYPE = "nest_1_reservoir_195ml"
ROWS = "ABCDEFGHIJKLMNOP"

# The least each pipette is specified to move, in uL, by the start of the name Opentrons' analysis gives it.
_LEAST: Tuple[Tuple[str, float], ...] = (
  ("p10_", 1.0), ("p20_", 1.0), ("p50_single_flex", 1.0), ("p50_multi_flex", 1.0), ("p50_", 5.0),
  ("p300_single_gen2", 20.0), ("p300_multi_gen2", 20.0), ("p300_", 30.0),
  ("p1000_single_flex", 5.0), ("p1000_multi_flex", 5.0), ("p1000_", 100.0),
)  # fmt: skip

# Commands that move no liquid and need no place in the replay.
_PASSED_OVER = {
  "comment", "custom", "savePosition", "setRailLights", "setStatusBar", "prepareToAspirate", "configureForVolume",
  "loadLiquidClass", "verifyTipPresence", "getTipPresence", "getNextTip", "liquidProbe",
  "tryLiquidProbe", "reloadLabware", "loadLid", "loadLidStack", "setTipState",
}  # fmt: skip
# Commands that take a tip away from the well it was in: to the trash, to a point in space, or home.
_ELSEWHERE = {
  "home", "moveRelative", "moveToCoordinates", "moveToAddressableArea", "moveToAddressableAreaForDropTip", "retractAxis",
}  # fmt: skip


# Commands the replay cannot follow and that change what comes after them: the run is not called clean past one.
_STOPS = {
  "moveLabware", "moveLid", "flexStacker/retrieve", "flexStacker/store", "flexStacker/fill",
  "flexStacker/empty",
}  # fmt: skip
FIXED_TRASH = "fixedTrash"  # the OT-2's own trash, which older protocols use without loading it
ON_A_TIP = 3.0  # mm; a nozzle this close to the middle of a tip goes into it
KEPT = "steadyhandHeights"  # set in an analysis made here: the heights of an older protocol are the real ones
_STOPS_UNDER = ("robot/", "unsafe/")  # moves the arm or the plunger past the checks the other commands go through


# What a person writes on purpose is said in the notes and does not fail the run.
TOUCH = 1.0  # mm a tip may press into the side of a well on a `move_to`: how protocols knock off a drop
GRAZE = 0.25  # mm it may on a draw or delivery in the middle of a well; the width of a tip is nominal, no better known
COVER = 0.1  # mm of liquid over the tip in a well this works out the volume of: more than the replay asks for
DROPPED_FROM = 10.0  # mm above the rim a delivery may be made from, to keep the tip clean


class ImportFailed(RuntimeError):
  """The protocol could not be analysed, or the analysis could not be read."""


@dataclass
class Placed:
  name: str  # what the replay calls it
  load_name: str
  slot: str
  body: Dict[str, Any]
  on: str = ""  # what stands between it and the deck: a module, an adapter, or both
  tips: bool = False
  beside: bool = False  # it takes a slot something else already stands in, so the replay draws it beside the deck
  trash: bool = False  # an OT-2's fixed trash, loaded as labware by older API levels


class Spot(NamedTuple):
  """Where a tip is in a well: how far from the middle, and how high."""

  item: Placed
  wells: Tuple[str, ...]
  height: float  # mm above the well floor, or above the liquid when `surface` is set
  x: float = 0.0
  y: float = 0.0
  surface: str = ""  # "now" or "end": the height counts from the liquid, before or after the volume moves
  channels: Tuple[int, ...] = (0,)  # the pipette's channels that are used, one for each of the wells
  aside: Tuple[float, ...] = (0.0,)  # mm each of them is to the back of the middle of its well


@dataclass(frozen=True)
class Act:
  kind: str  # "pick_up", "visit" (a tip sent into a well with nothing drawn), "aspirate", "dispense", "drop", "return",
  # "make_room" (tips are parked in a rack that was put on the deck empty), "refill" (a person puts a full rack where an emptied one stood)
  # "fresh" (a person refills a well or empties a waste; once followed, `height` is the volume before and `volume` after)
  mount: str
  labware: str = ""
  wells: Tuple[str, ...] = ()
  volume: float = 0.0  # uL of liquid per channel; air is left out
  height: float = 0.0  # mm the tip's end is above the well floor; below it when negative
  command: int = 0  # the command's place in the analysis, counting from 1
  x: float = 0.0  # mm to the right of the middle of the well
  y: float = 0.0  # mm to the back of it
  surface: str = ""  # as in `Spot`; empty once `follow_liquid` has worked the height out
  channels: Tuple[int, ...] = (0,)  # the pipette's channels that act, one for each of the wells; channel 0 is at the back
  aside: Tuple[float, ...] = (0.0,)  # as in `Spot`


@dataclass
class Imported:
  """An Opentrons protocol as its analysis describes it, and what following its liquid found."""

  name: str
  profile: Profile
  api: str
  analysed_by: str
  labware: Dict[str, Placed]
  pipettes: Dict[str, Tuple[str, int]]  # mount -> (pipette, channels)
  acts: List[Act]
  commands: int
  counts: Counter
  declared: Dict[Tuple[str, str], float]  # (labware, well) -> uL the protocol says it starts with
  assumed: Dict[Tuple[str, str], float] = field(default_factory=dict)  # wells drawn from with no liquid declared
  problems: List[str] = field(default_factory=list)
  notes: List[str] = field(default_factory=list)
  errors: List[str] = field(default_factory=list)  # what Opentrons' analysis itself objected to
  stopped: str = ""  # why the commands were followed only part of the way, if so
  followed: int = 0  # how many commands were followed
  discards: Set[Tuple[str, str]] = field(default_factory=set)  # wells used as waste that nothing names so
  final: Dict[Tuple[str, str], float] = field(default_factory=dict)  # what every well holds after the run

  @property
  def ok(self) -> bool:
    return not (self.problems or self.errors or self.stopped)

  def start_volumes(self) -> Dict[str, float]:
    """Microlitres in every well before the first command, by the name its resource has in the replay."""
    start = {f"{labware}_well_{well}": volume for (labware, well), volume in self.assumed.items()}
    start.update({f"{labware}_well_{well}": volume for (labware, well), volume in self.declared.items()})
    return start

  def report(self) -> str:
    verdict = "OK" if self.ok else "FAIL"
    lines = [f"steadyhand import: {verdict}  {self.name}  ({self.profile.title}, API {self.api}, analysed by {self.analysed_by})"]
    for mount, (pipette, channels) in self.pipettes.items():
      lines.append(f"  {mount:<5} mount: {pipette}" + (f" ({channels} channels)" if channels > 1 else ""))
    for item in self.labware.values():
      lines.append(f"  slot {item.slot:>2}  {item.name} ({item.load_name})" + (f", on {item.on}" if item.on else ""))
    kinds = Counter(a.kind for a in self.acts)
    lines.append(
      f"  commands: {self.commands}, of which {kinds['aspirate']} draws and {kinds['dispense']} deliveries of liquid, "
      f"{kinds['pick_up']} tip pick-ups"
    )
    wells = len(self.declared)
    lines.append(f"  liquid the protocol declares: {wells} well{'s' if wells != 1 else ''}")
    if self.assumed:
      total = sum(self.assumed.values())
      lines.append(
        f"  wells drawn from with no liquid declared: {len(self.assumed)}. Each was given the least that keeps "
        f"every draw under the liquid, {total:,.0f} uL in all:"
      )
      shown = sorted(self.assumed.items(), key=lambda kv: -kv[1])[:8]
      lines += [f"    {labware}/{well}: {volume:,.1f} uL" for (labware, well), volume in shown]
      if len(self.assumed) > len(shown):
        lines.append(f"    and {len(self.assumed) - len(shown)} more, in report.json")
    lines += [f"  note: {text}" for text in self.notes]
    if self.stopped:
      lines.append(f"  followed {self.followed} of {self.commands} commands: {self.stopped}")
    if self.errors:
      lines.append(f"  Opentrons' analysis objects ({len(self.errors)}):")
      lines += [f"    - {text}" for text in self.errors]
    lines.append(f"  problems: {len(self.problems)}")
    lines += [f"    - {text}" for text in self.problems]
    return "\n".join(lines)

  def to_dict(self) -> Dict[str, Any]:
    return {
      "name": self.name,
      "robot": self.profile.title,
      "api": self.api,
      "analysed_by": self.analysed_by,
      "ok": self.ok,
      "commands": self.commands,
      "followed": self.followed,
      "stopped": self.stopped,
      "labware": [{"name": i.name, "load_name": i.load_name, "slot": i.slot, "on": i.on} for i in self.labware.values()],
      "pipettes": {mount: {"name": name, "channels": channels} for mount, (name, channels) in self.pipettes.items()},
      "declared": {f"{labware}/{well}": volume for (labware, well), volume in self.declared.items()},
      "assumed": {f"{labware}/{well}": round(volume, 2) for (labware, well), volume in self.assumed.items()},
      "problems": self.problems,
      "notes": self.notes,
      "errors": self.errors,
    }


# ---------------------------------------------------------------- Opentrons' analysis


def _interpreters() -> List[Tuple[str, str]]:
  """The Pythons that can analyse a protocol: this one, then the one kept for OT-2 protocols."""
  found = []
  if _definitions() is not None:
    found.append((sys.executable, "this environment"))
  older = ot2_simulator()
  beside = python_beside(older) if older else None
  if beside is not None:
    found.append((str(beside), "the environment kept for the OT-2"))
  return found


def analyse(path: Path, labware: Sequence[Path] = (), timeout: float = 900.0) -> Tuple[Dict[str, Any], str]:
  """Have Opentrons' software analyse a protocol. Returns the analysis and the release that made it.

  `labware` is custom labware definitions the protocol loads, as files or folders.
  """
  interpreters = _interpreters()
  if not interpreters:
    raise ImportFailed("Opentrons' software is needed to analyse a protocol: pip install \"steadyhand[opentrons]\"")
  said = ""
  path, labware = Path(path).resolve(), [Path(item).resolve() for item in labware]  # the analysis runs in a folder of its own
  if not path.exists():
    raise ImportFailed(f"{path} does not exist")
  for python, where in interpreters:
    with tempfile.TemporaryDirectory() as folder:
      out, kept = Path(folder) / "analysis.json", Path(folder) / "kept"
      command = [python, str(Path(__file__).with_name("_analyse.py")), str(kept), "analyze", "--json-output", str(out), str(path), *map(str, labware)]
      try:
        ran = subprocess.run(command, capture_output=True, text=True, timeout=timeout, cwd=folder)
      except subprocess.TimeoutExpired:
        raise ImportFailed(f"Opentrons' analysis did not finish in {timeout:g} s") from None
      if out.exists() and out.stat().st_size:
        version = subprocess.run(
          [python, "-c", "import opentrons; print(opentrons.__version__)"], capture_output=True, text=True, cwd=folder
        ).stdout.strip()
        doc = json.loads(out.read_text(encoding="utf-8"))
        doc[KEPT] = kept.exists()
        return doc, f"opentrons {version}" if version else where
      said = (ran.stderr or ran.stdout).strip().splitlines()[-1] if (ran.stderr or ran.stdout).strip() else ""
      if "OT-2" not in said:
        break
  if "OT-2" in said:
    raise ImportFailed(
      "This is an OT-2 protocol, and current Opentrons releases analyse Flex protocols only. "
      f"{SET_UP}"
    )
  if "typed-dict" in said:  # one of its dependencies asks for Python 3.12 or a different TypedDict
    raise ImportFailed(
      f"Opentrons' software does not load on Python {sys.version_info[0]}.{sys.version_info[1]}. "
      "Install steadyhand in a Python 3.12 environment"
    )
  raise ImportFailed(f"Opentrons' analysis gave nothing back: {said or 'no reason given'}")


# ---------------------------------------------------------------- reading it


def _slug(text: str) -> str:
  return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "labware"


def _definition(uri: str, custom: Dict[str, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
  """The labware definition a `namespace/load name/version` names: custom first, then what Opentrons ships."""
  if uri in custom:
    return custom[uri]
  namespace, load_name, version = (uri.split("/") + ["", "", ""])[:3]
  root = _definitions()
  if root is None or not re.fullmatch(r"[A-Za-z0-9_.\-]+", load_name):
    return None
  for schema in (root, root.parent / "3"):
    file = schema / load_name / f"{version}.json"
    if file.exists():
      return json.loads(file.read_text(encoding="utf-8"))
  return None


def custom_definitions(files: Sequence[Path]) -> Dict[str, Dict[str, Any]]:
  """Custom labware definitions found in `files` (files or folders), by `namespace/load name/version`."""
  found: Dict[str, Dict[str, Any]] = {}
  for given in files:
    for file in sorted(given.rglob("*.json")) if given.is_dir() else [given]:
      try:
        body = json.loads(file.read_text(encoding="utf-8"))
        uri = f"{body['namespace']}/{body['parameters']['loadName']}/{body['version']}"
      except (ValueError, KeyError, TypeError, OSError):
        continue
      found[uri] = body
  return found


def _channels(pipette: str) -> int:
  if "96" in pipette:
    return 96
  return 8 if ("multi" in pipette or "8channel" in pipette) else 1


def _least(pipette: str) -> float:
  return next((least for start, least in _LEAST if pipette.startswith(start)), 0.0)


class Nozzles(NamedTuple):
  """Which channels of a pipette may take tips, and which of them goes to the well a command names."""

  active: Tuple[int, ...]
  primary: int = 0


def _nozzles(params: Dict[str, Any], channels: int) -> Nozzles:
  """What a `configureNozzleLayout` command leaves in use on a pipette with one column of channels."""
  layout = params.get("configurationParams") or {}
  style = layout.get("style", "ALL")
  row = lambda name: "ABCDEFGH".index(str(name)[0])  # noqa: E731
  everything = tuple(range(channels))
  if channels == 1 or style in ("ALL", "COLUMN"):
    return Nozzles(everything)
  primary = row(layout["primaryNozzle"])
  if style != "QUADRANT":  # one nozzle, or a row, which is one nozzle here
    return Nozzles((primary,), primary)
  back, front = row(layout["backLeftNozzle"]), row(layout["frontRightNozzle"])
  return Nozzles(tuple(range(back, front + 1)), primary)


def _under(body: Dict[str, Any], well: str, channel: int, nozzles: Nozzles) -> Optional[Tuple[str, float]]:
  """The well under a channel when the pipette is sent to `well`, and how far to its back the channel is, in mm."""
  from .opentrons_scene import PITCH

  column = next((c for c in body["ordering"] if well in c), None)
  if column is None:
    return None
  centre = sum(nozzles.active) / len(nozzles.active)
  if len(column) == 1:
    return well, (centre - channel) * PITCH  # every channel in one trough well
  centred = "centerMultichannelOnWells" in (body["parameters"].get("quirks") or [])
  stride = {8: 1, 16: 2}.get(len(column))
  if stride and not centred:
    row = column.index(well) + (channel - nozzles.primary) * stride
    return (column[row], 0.0) if 0 <= row < len(column) else None
  # Any other labware: whichever well stands where the channel comes down.
  wells = body["wells"]
  x, y = wells[well]["x"], wells[well]["y"] + ((centre if centred else nozzles.primary) - channel) * PITCH
  for name, spec in wells.items():
    wide, long = (spec["diameter"],) * 2 if spec.get("shape") == "circular" else (spec["xDimension"], spec["yDimension"])
    if abs(spec["x"] - x) < wide / 2 and abs(spec["y"] - y) < long / 2:
      return name, y - spec["y"] if abs(y - spec["y"]) > 1e-6 else 0.0
  return None


def _wells_reached(
  body: Dict[str, Any], well: str, use: Sequence[int], nozzles: Nozzles
) -> Optional[Tuple[Tuple[str, ...], Tuple[float, ...]]]:
  """The wells the channels in `use` reach, and how far off the middle; None when one of them comes down beside every well."""
  found = [_under(body, well, channel, nozzles) for channel in use]
  if not found or any(one is None for one in found):
    return None
  return tuple(one[0] for one in found if one), tuple(one[1] for one in found if one)


def read(
  doc: Dict[str, Any], analysed_by: str = "Opentrons' analysis", custom: Optional[Dict[str, Dict[str, Any]]] = None
) -> Imported:
  """Turn an analysis into the actions the replay takes, and follow the liquid through them."""
  custom = custom or {}
  robot = doc.get("robotType") or ""
  profile = OT2 if "OT-2" in robot else FLEX
  metadata = doc.get("metadata") or {}
  api = str((doc.get("config") or {}).get("apiVersion") or metadata.get("apiLevel") or "")
  if isinstance((doc.get("config") or {}).get("apiVersion"), list):
    api = ".".join(str(n) for n in doc["config"]["apiVersion"])
  files = [f.get("name", "") for f in doc.get("files") or [] if f.get("role") == "main"]
  name = str(metadata.get("protocolName") or (files[0] if files else "an Opentrons protocol"))
  commands = doc.get("commands") or []
  result = Imported(
    name=name, profile=profile, api=api or "?", analysed_by=analysed_by, labware={}, pipettes={}, acts=[],
    commands=len(commands), counts=Counter(c.get("commandType", "?") for c in commands), declared={},
  )  # fmt: skip
  for error in doc.get("errors") or []:
    detail = error.get("detail") or error.get("errorType") or "an error with no description"
    result.errors.append(str(detail).strip().splitlines()[-1][:300])

  # Before API 2.14, Opentrons' own analysis says every draw and delivery was at the top of its well.
  version = re.match(r"(\d+)\.(\d+)", api)
  heights_lost = bool(version) and (int(version[1]), int(version[2])) < (2, 14) and not doc.get(KEPT)
  used: Dict[str, Dict[str, int]] = {}  # tip rack -> the tips gone from it, and how many pauses there had been
  taker: Dict[Tuple[str, str], str] = {}  # a tip that is gone -> the pipette that took it
  part: Counter = Counter()  # how many tips a pipette took when it took fewer than it has channels -> how often
  told = set()
  over_tips: List[Tuple[str, str]] = []  # a rack whose tips an empty channel comes down on, and how to say so
  stops_for_a_person = 0
  refills: Counter = Counter()
  fresh: Counter = Counter()
  parking = set()

  by_id: Dict[str, Placed] = {}
  modules: Dict[str, Tuple[str, str]] = {}  # module id -> (model, slot)
  adapters: Dict[str, Tuple[str, str, str]] = {}  # labware id of an adapter or of anything not built -> (what, slot, on)
  pipettes: Dict[str, Tuple[str, str, int]] = {}  # pipette id -> (mount, name, channels)
  state: Dict[str, Dict[str, Any]] = {}  # pipette id -> what its tips hold and where they are
  passed = Counter()
  air_draws = 0

  def stop(number: int, why: str) -> None:
    result.stopped = why
    result.followed = number - 1

  def place(location: Any) -> Optional[Tuple[str, str]]:
    """The deck slot a location comes down to, and what stands between it and the deck."""
    if not isinstance(location, dict):
      return None
    if "slotName" in location:
      return str(location["slotName"]), ""
    if "addressableAreaName" in location:
      return str(location["addressableAreaName"]), ""
    if "moduleId" in location and location["moduleId"] in modules:
      model, slot = modules[location["moduleId"]]
      return slot, model
    if "labwareId" in location and location["labwareId"] in adapters:
      what, slot, on = adapters[location["labwareId"]]
      return slot, f"{what} on {on}" if on else what
    return None

  def spot(where: Dict[str, Any], item: Placed, well: str, reached, use: Tuple[int, ...]) -> Spot:
    wells, aside = reached
    depth = float(item.body["wells"][well]["depth"])
    offset = where.get("offset") or {}
    x, y, z = (float(offset.get(axis, 0.0) or 0.0) for axis in "xyz")
    origin = where.get("origin", "top")
    if origin == "meniscus":  # worked out against the liquid once that has been followed
      return Spot(item, wells, z, x, y, "end" if where.get("volumeOffset") == "operationVolume" else "now", use, aside)
    return Spot(item, wells, {"bottom": 0.0, "center": depth / 2}.get(origin, depth) + z, x, y, "", use, aside)

  def taken_along(number: int, item: Placed, well: str, use: Sequence[int], channels: int, nozzles: Nozzles) -> None:
    """Say so when a channel that is to stay empty comes down on a tip, in this rack or in the one beside it."""
    from .opentrons_scene import PITCH, slot_origin

    def top(rack: Placed, name: str) -> float:
      return float(rack.body["wells"][name]["z"]) + float(rack.body["wells"][name]["depth"])

    def corner(rack: Placed) -> Tuple[float, float]:
      return slot_origin(profile, _slot(profile, rack.slot))

    if item.beside:
      return
    (left, front), start = corner(item), item.body["wells"][well]
    lowest = top(item, well) - float(item.body["parameters"].get("tipOverlap", 0.0))  # where the nozzles stop
    for rack in by_id.values():
      if not rack.tips or rack.beside or (item.name, rack.name) in told:
        continue
      gone, (rack_x, rack_y) = used.get(rack.name, {}), corner(rack)
      hit = [
        name
        for channel in range(channels) if channel not in use
        for name, spec in rack.body["wells"].items()
        if name not in gone and top(rack, name) > lowest
        and math.dist(
          (left + start["x"], front + start["y"] + (nozzles.primary - channel) * PITCH), (rack_x + spec["x"], rack_y + spec["y"])
        ) < ON_A_TIP
      ]  # fmt: skip
      if hit:
        told.add((item.name, rack.name))
        over_tips.append((
          rack.name, f"command {number} takes {len(use)} tip{'s' if len(use) > 1 else ''} at {item.name}/{well} with {channels} channels, and "
          f"{len(hit)} of the empty ones come{'s' if len(hit) == 1 else ''} down on tips still in {rack.name} ({', '.join(hit)})",
        ))  # fmt: skip

  for number, command in enumerate(commands, start=1):
    kind = command.get("commandType", "?")
    params = command.get("params") or {}
    made = command.get("result") or {}
    if command.get("status") == "failed" or (command.get("error") and not made):
      continue  # the analysis's own errors are reported above
    if kind == "loadModule":
      slot = str((params.get("location") or {}).get("slotName", "?"))
      modules[made.get("moduleId", "")] = (str(params.get("model", "a module")), slot)
      continue
    if kind == "loadPipette":
      channels = _channels(str(params.get("pipetteName", "")))
      pipettes[made.get("pipetteId", "")] = (str(params.get("mount", "left")), str(params.get("pipetteName", "")), channels)
      result.pipettes[str(params.get("mount", "left"))] = (str(params.get("pipetteName", "")), channels)
      state[made.get("pipetteId", "")] = {"tip": False, "liquid": 0.0, "air": 0.0, "at": None, "on": tuple(range(channels)), "nozzles": Nozzles(tuple(range(channels)))}  # fmt: skip
      continue
    if kind == "loadLabware":
      if result.stopped:  # nothing followed uses it, and it may stand where something else was taken from
        continue
      found = place(params.get("location"))
      identity = made.get("labwareId", "")
      if found is None:  # off the deck, or somewhere this does not follow
        adapters[identity] = (str(params.get("loadName", "labware")), "", "")
        continue
      slot, on = found
      uri = made.get("definitionUri") or f"{params.get('namespace')}/{params.get('loadName')}/{params.get('version')}"
      body = (made.get("definition") if isinstance(made.get("definition"), dict) else None) or _definition(uri, custom)
      load_name = str(params.get("loadName", ""))
      if body is None:
        adapters[identity] = (load_name, slot, on)
        result.notes.append(
          f"{load_name} in slot {slot} is not labware Opentrons ships; pass its definition with --labware to rehearse it"
        )
        continue
      category = (body.get("metadata") or {}).get("displayCategory", "")
      if category in ("adapter", "lid") or "adapter" in (body.get("allowedRoles") or []):
        adapters[identity] = (load_name, slot, on)
        continue
      label = _slug(str(params.get("displayName") or load_name))
      taken = {item.name for item in by_id.values()}
      if not body["parameters"].get("isTiprack") and re.search(r"waste|trash", label):
        # What the protocol calls waste is waste to the replay too: a draw that ends there is a removal.
        label = next(f"{WASTE}_{n}" for n in range(2, 99) if f"{WASTE}_{n}" not in taken)
      if label in taken:
        label = f"{label}_{_slug(slot)}"
      while label in taken:
        label += "_"
      by_id[identity] = Placed(
        label, load_name, slot, body, on, beside=any(i.slot == slot and not i.beside for i in by_id.values()),
        tips=bool(body["parameters"].get("isTiprack")), trash=category == "trash" or "trash" in load_name,
      )  # fmt: skip
      adapters[identity] = (load_name, slot, on)
      continue
    if kind == "loadLiquid":
      item = by_id.get(params.get("labwareId", ""))
      if item is not None:
        for well, volume in (params.get("volumeByWell") or {}).items():
          result.declared[(item.name, well)] = result.declared.get((item.name, well), 0.0) + float(volume)
      continue
    if result.stopped:
      continue
    if kind == "custom":  # what an older protocol did that has no command of its own
      if "steadyhandMoveTo" in params:
        params = params["steadyhandMoveTo"]
        if params.get("labwareId") in by_id:
          kind = "moveToWell"
        else:
          state.get(params["pipetteId"], {})["at"] = None
          continue
      elif params.get("legacyCommandType") in ("command.ASPIRATE", "command.DISPENSE"):
        stop(number, f"command {number} draws or delivers at a place that is no well ({params.get('legacyCommandText', '')})")
        continue
    if kind in _ELSEWHERE:  # the tip leaves whatever well it was in
      for held in state.values() if kind == "home" else [state.get(params.get("pipetteId", ""), {})]:
        held["at"] = None
      continue
    if kind in _PASSED_OVER:
      continue
    if kind in ("waitForDuration", "waitForResume", "delay", "pause"):
      passed["waits and pauses"] += 1
      stops_for_a_person += kind in ("waitForResume", "pause")
      asked = str(params.get("message") or "")
      for name, wells in _made_fresh(asked, by_id.values()):
        result.acts.append(Act("fresh", "", name, wells, command=number))
        fresh[name] += 1
      continue
    if kind in _STOPS or kind.startswith(_STOPS_UNDER):
      stop(number, f"command {number} is {kind}, which the replay does not follow yet")
      continue
    if "/" in kind:  # a module's command: heaterShaker/..., thermocycler/..., temperatureModule/...
      passed[f"{kind.split('/')[0]} commands"] += 1
      continue
    tool = pipettes.get(params.get("pipetteId", ""))
    if tool is None:
      passed[kind] += 1
      continue
    mount, pipette, channels = tool
    held = state[params["pipetteId"]]
    if channels == 96:
      stop(number, f"command {number} uses the 96-channel {pipette}, which the replay does not follow yet")
      continue
    if kind == "configureNozzleLayout":
      held["nozzles"] = _nozzles(params, channels)
      held["on"] = held["nozzles"].active
      continue

    def target() -> Optional[Tuple[Placed, str, Tuple[Tuple[str, ...], Tuple[float, ...]]]]:
      item = by_id.get(params.get("labwareId", ""))
      well = str(params.get("wellName", ""))
      if item is None or well not in item.body["wells"]:
        what = adapters.get(params.get("labwareId", ""), ("labware that was not loaded",))[0]
        stop(number, f"command {number} ({kind}) goes to {what}, which is not on the deck the replay built")
        return None
      reached = _wells_reached(item.body, well, held["on"], held["nozzles"])
      if reached is None:
        tips = f"{len(held['on'])} of its {channels} channels" if len(held["on"]) < channels else f"{channels} channels"
        stop(number, f"command {number} ({kind}) sends {tips} to {item.name}/{well}, where they do not fit")
        return None
      return item, well, reached

    if kind == "pickUpTip":
      nozzles = held["nozzles"]
      held["on"] = (nozzles.primary,)
      found = target()
      if found:
        item, well, _ = found
        gone = used.setdefault(item.name, {})
        # A channel past the edge of the rack, or over a place whose tip is gone, comes away with nothing.
        under = {c: spot_[0] for c in nozzles.active if (spot_ := _under(item.body, well, c, nozzles))}
        by_another = [tip for tip in under.values() if tip in gone and taker.get((item.name, tip)) != mount]
        swapped = [well, *(by_another if len(under) == len(nozzles.active) else ())]
        if any(gone.get(tip, stops_for_a_person) < stops_for_a_person for tip in swapped):
          # Used, and the run has stopped for a person since: that is when racks are swapped.
          result.acts.append(Act("refill", mount, item.name, command=number))
          refills[item.name] += 1
          gone.clear()
          by_another = []
        use = tuple(c for c, tip in under.items() if tip not in gone)
        if well in gone:  # there is no tip where the protocol names one; the replay stops there and says so
          use = tuple(under)
        if by_another and well not in gone and len(under) == len(nozzles.active):
          result.problems.append(
            f"command {number} sends {len(under)} channels for tips at {item.name}/{well}, and the other pipette has taken "
            f"{', '.join(by_another)}"
          )
        elif len(use) < channels:
          part[len(use)] += 1
          taken_along(number, item, well, use, channels, nozzles)
        reached = tuple(under[c] for c in use)
        gone.update(dict.fromkeys(reached, stops_for_a_person))
        taker.update({(item.name, tip): mount for tip in reached})
        result.acts.append(Act("pick_up", mount, item.name, reached, command=number, channels=use, aside=(0.0,) * len(use)))
        held.update(tip=True, liquid=0.0, air=0.0, at=None, on=use)
      continue
    if kind in ("dropTip", "dropTipInPlace"):
      item = by_id.get(params.get("labwareId", "")) if kind == "dropTip" else None
      if item is not None and item.tips:
        well = str(params.get("wellName", ""))
        reached, _ = _wells_reached(item.body, well, held["on"], held["nozzles"]) or ((), ())
        if not reached:
          stop(number, f"command {number} ({kind}) puts {len(held['on'])} tips back at {item.name}/{well}, where they do not fit")
          continue
        gone = used.setdefault(item.name, {})
        parked = tuple(tip for tip in reached if tip not in gone)
        if parked:
          result.acts.append(Act("make_room", mount, item.name, parked, command=number))
          parking.add(item.name)
        result.acts.append(Act("return", mount, item.name, reached, command=number, channels=held["on"]))
        for tip in reached:
          gone.pop(tip, None)
      else:
        result.acts.append(Act("drop", mount, command=number, channels=held["on"]))
      held.update(tip=False, liquid=0.0, air=0.0, at=None, on=held["nozzles"].active)
      continue
    if kind in ("moveToWell", "touchTip"):  # a touch is taken at the middle of the well: its depth is checked, not its walls
      item = by_id.get(params.get("labwareId", ""))
      well = str(params.get("wellName", ""))
      held["at"] = None
      if item is not None and well in item.body["wells"] and not item.tips:
        reached = _wells_reached(item.body, well, held["on"], held["nozzles"])
        if reached is not None:
          held["at"] = there = spot(params.get("wellLocation") or {}, item, well, reached, held["on"])
          inside = there.surface or there.height < float(item.body["wells"][well]["depth"])
          if held["tip"] and inside and not item.trash:
            result.acts.append(
              Act("visit", mount, item.name, there.wells, 0.0, there.height, number, *there[3:])
            )
      continue
    if kind in ("aspirate", "dispense", "blowout", "blowOut", "aspirateWhileTracking", "dispenseWhileTracking"):
      if heights_lost:
        stop(
          number,
          f"this analysis does not say how high the tips were: Opentrons leaves that out for API {api}. "
          "Rehearse the .py file instead",
        )
        continue
      if params.get("labwareId") == FIXED_TRASH and FIXED_TRASH not in by_id:
        found = None
      else:
        found = target()
        if not found:
          continue
      item, well, reached = found or (None, "", ())
      # A tip that follows the liquid is taken at the lowest place it goes: where a draw ends, where a delivery starts.
      where = {"aspirateWhileTracking": "trackToLocation", "dispenseWhileTracking": "trackFromLocation"}.get(kind, "wellLocation")
      held["at"] = spot(params.get(where) or {}, item, well, reached, held["on"]) if item else None
    elif kind in ("aspirateInPlace", "dispenseInPlace", "blowOutInPlace", "airGapInPlace"):
      pass  # wherever the tip already is; `at` is None over the trash
    else:  # a pipette did something this does not know: what its tips hold from here on is a guess
      stop(number, f"command {number} is {kind}, which the replay does not follow yet")
      continue

    volume = float(params.get("volume", 0.0) or 0.0)
    at: Optional[Spot] = held["at"]
    if kind == "airGapInPlace":
      held["air"] += volume
      continue
    if kind in ("aspirate", "aspirateInPlace", "aspirateWhileTracking"):
      depth = float(at.item.body["wells"][at.wells[0]]["depth"]) if at else 0.0
      if at is None or at.item.trash or (not at.surface and at.height >= depth):  # over the trash, or at or above the rim of a well: air
        held["air"] += volume
        air_draws += 1
        continue
      held["liquid"] += volume
      result.acts.append(Act("aspirate", mount, at.item.name, at.wells, volume, at.height, number, *at[3:]))
      continue
    # a dispense or a blow-out: the air under the liquid leaves first
    if kind in ("blowout", "blowOut", "blowOutInPlace"):
      out, held["air"] = held["liquid"], 0.0
    else:
      air = min(held["air"], volume)
      held["air"] -= air
      out = min(held["liquid"], volume - air)
    held["liquid"] -= out
    if out <= 1e-9:
      continue
    if at is None or at.item.trash:
      result.acts.append(Act(
        "dispense", mount, WASTE, ("A1",) * len(held["on"]), out, 0.0, number, channels=held["on"],
        aside=tuple(((channels - 1) / 2 - c) * 9.0 for c in held["on"]),
      ))  # fmt: skip
    else:
      result.acts.append(Act("dispense", mount, at.item.name, at.wells, out, at.height, number, *at[3:]))

  result.labware = {item.name: item for item in by_id.values() if not item.trash}
  if not result.stopped:
    result.followed = len(commands)
  # Only refills of wells the run takes from: a well it also delivers to holds something else by then.
  given = {(a.labware, w) for a in result.acts if a.kind == "dispense" for w in a.wells}
  kept = []
  for act in result.acts:
    if act.kind == "fresh" and not is_waste(act.labware):
      act = replace(act, wells=tuple(w for w in act.wells if (act.labware, w) not in given))
    if act.kind != "fresh" or act.wells:
      kept.append(act)
  result.acts = kept
  result.problems += [said for rack, said in over_tips if rack not in parking]  # one that is parked in starts empty
  result.discards = _discards(result.acts)
  small, harmless = _too_small(result)
  if harmless:
    result.notes.append(
      f"draws below what the pipette is specified for, thrown away or put straight back: {harmless}. No volume rests on them"
    )
  for (pipette, volume), times in sorted(small.items()):
    result.problems.append(
      f"draws {volume:g} uL with the {pipette}, {times} time{'s' if times != 1 else ''}; that pipette is specified "
      f"for no less than {_least(pipette):g} uL"
    )
  if air_draws:
    result.notes.append(f"air gaps: {air_draws} draws of air, with the tip at or above the rim of a well or over the trash")
  if any(a.labware == WASTE for a in result.acts):
    result.notes.append(
      "liquid sent into the trash is shown going to a waste reservoir that stands beside the deck in the replay"
    )
  if part:
    result.notes.append(
      "tips taken on some of the pipette's channels only: "
      + ", ".join(f"{n} tip{'s' if n > 1 else ''} {times} time{'s' if times > 1 else ''}" for n, times in sorted(part.items()))
      + ". The empty channels are carried along and checked for what they run into"
    )
  if refills:
    result.notes.append(
      "tips were taken again from a rack already used, after a pause; the replay has a person put a full rack there: "
      + ", ".join(f"{name}{f' {n} times' if n > 1 else ''}" for name, n in sorted(refills.items()))
    )
  renewed = sorted({f"{a.labware}/{', '.join(a.wells)}" for a in result.acts if a.kind == "fresh"})
  if renewed:
    result.notes.append(
      "a pause asks a person to refill or empty these, and the replay takes it as done: " + "; ".join(renewed)
    )
  if result.discards:
    result.notes.append(
      "wells taken to be waste, as liquid is only thrown into them from wells that are filled again: "
      + ", ".join(sorted({f"{name}/{well}" for name, well in result.discards}))
    )
  if parking:
    result.notes.append(
      "tips are put back where none was taken, so those places are taken to start empty: " + ", ".join(sorted(parking))
    )
  beside = sorted(f"{item.name} (slot {item.slot})" for item in result.labware.values() if item.beside)
  if beside:
    result.notes.append(
      "loaded into a slot where something else stands, as when one is swapped for the other; the replay draws the later one "
      "beside the deck, so what stands around it is not checked: " + ", ".join(beside)
    )
  on_things = sorted({f"{item.name} on {item.on}" for item in result.labware.values() if item.on})
  if on_things:
    result.notes.append(
      "stands on a module or an adapter, which the replay draws at deck height and does not model: " + ", ".join(on_things)
    )
  if passed:
    result.notes.append("passed over, not rehearsed: " + ", ".join(f"{n} {what}" for what, n in sorted(passed.items())))
  return result


# ---------------------------------------------------------------- the deck, and the liquid


def build_deck(imported: Imported):
  """The deck the analysis describes, as PyLabRobot resources."""
  from pylabrobot.resources import Coordinate, Deck, Trash

  from .opentrons_scene import _TRASH, DECK_THICKNESS, SLOT, labware_resource, slot_origin

  profile = imported.profile
  (trash_x, trash_y), trash_size = _TRASH[profile.robot_type]
  wide = trash_x + trash_size[0] if profile.robot_type == "OT-2" else 328.0 + SLOT[0]
  with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    deck = Deck(
      size_x=wide,
      size_y=trash_y + trash_size[1] if profile.robot_type == "OT-2" else 321.0 + SLOT[1],
      size_z=DECK_THICKNESS,
      origin=Coordinate(0, 0, -DECK_THICKNESS),
    )
    deck.assign_child_resource(Trash("trash", *trash_size), location=Coordinate(trash_x, trash_y, DECK_THICKNESS))
    aside = 1
    for item in imported.labware.values():
      x, y = slot_origin(profile, _slot(profile, item.slot))
      if item.beside:  # the waste reservoir has the first place beside the deck
        x, y = wide + 30.0 + 160.0 * (aside // 4), 120.0 * (aside % 4)
        aside += 1
      deck.assign_child_resource(
        labware_resource(item.load_name, item.name, item.body), location=Coordinate(x, y, DECK_THICKNESS)
      )
    if any(a.labware == WASTE for a in imported.acts):
      deck.assign_child_resource(
        labware_resource(WASTE_TYPE, WASTE), location=Coordinate(wide + 30.0, 0.0, DECK_THICKNESS)
      )
  return deck


def _slot(profile: Profile, slot: str) -> str:
  """A slot name the scene knows: a Flex staging or trash slot, or a slot the profile does not list, is used as it is."""
  if profile.robot_type == "OT-2":
    return slot if slot.isdigit() else "12"
  slot = slot[:2].upper() if len(slot) >= 2 else "A1"
  return slot if slot[0] in "ABCD" and slot[1] in "1234" else "A1"


def _made_fresh(message: str, placed) -> List[Tuple[str, Tuple[str, ...]]]:
  """What a pause asks a person to refill or to empty, by labware name and wells. Only what the message names.

  A waste is emptied when the message says so. A well is refilled when it is named, in labware of
  24 wells or fewer that is in the slot the message names, if it names one.
  """
  said = message.lower()
  if re.search(r"\btips?\b|tip ?rack|centrifuge|\bspin\b|vortex|\bseal\b", said):
    return []
  stands = [item for item in placed if not item.tips and not item.trash]
  if re.search(r"\b(empty|discard|dump)\b", said) and "waste" in said:
    return [(item.name, tuple(item.body["wells"])) for item in stands if is_waste(item.name)]
  if not re.search(r"\b(refill|replenish|replace|replaced|top up)\b", said):
    return []
  wells, slots = re.findall(r"\b[A-H](?:[1-9]|1[0-2])\b", message), re.findall(r"\bslot ([A-D]?\d+)\b", message, re.I)
  found = []
  for item in stands:
    named = tuple(w for w in dict.fromkeys(wells) if w in item.body["wells"])
    if named and len(item.body["wells"]) <= 24 and not is_waste(item.name) and (not slots or item.slot in slots):
      found.append((item.name, named))
  return found


def _discards(acts: Sequence[Act]) -> Set[Tuple[str, str]]:
  """Wells a protocol uses as waste without calling them that.

  Nothing is ever drawn from one, it is delivered to more than once, and most of what goes in comes
  from wells that are filled again later, as when a supernatant or a wash is taken off. A well that
  samples are pooled in is not one: what they came from is not filled again.
  """
  last_filled = {(a.labware, w): n for n, a in enumerate(acts) if a.kind == "dispense" for w in a.wells}
  drawn = {(a.labware, w) for a in acts if a.kind == "aspirate" for w in a.wells}
  holds: Dict[str, Tuple[str, Tuple[str, ...]]] = {}  # mount -> where its last draw was
  from_filled: Dict[Tuple[str, str], List[bool]] = {}
  for n, act in enumerate(acts):
    if act.kind == "aspirate":
      holds[act.mount] = (act.labware, act.wells)
    elif act.kind == "dispense" and act.mount in holds:
      name, wells = holds[act.mount]
      for source, well in zip(wells, act.wells):
        if (act.labware, well) not in drawn:
          from_filled.setdefault((act.labware, well), []).append(last_filled.get((name, source), -1) > n)
  return {
    key for key, again in from_filled.items()
    if len(again) > 1 and sum(again) * 2 > len(again) and not is_waste(key[0])
  }  # fmt: skip


def _too_small(imported: Imported) -> Tuple[Counter, int]:
  """Draws below what the pipette is specified for, by pipette and volume, and how many more do not matter.

  A draw that is thrown away, or put straight back where it came from, sets no volume.
  """
  small: Counter = Counter()
  harmless = 0
  following: Dict[str, Act] = {}
  away = _removals(imported.acts, imported.discards)
  for act, removal in zip(reversed(imported.acts), reversed(away)):
    if act.kind == "aspirate":
      pipette = imported.pipettes[act.mount][0]
      if 0.0 < act.volume < _least(pipette) - 1e-6:
        then = following.get(act.mount)
        back = then is not None and then.kind == "dispense" and (then.labware, then.wells) == (act.labware, act.wells)
        if removal or (back and abs(then.volume - act.volume) < 1e-6):
          harmless += 1
        else:
          small[(pipette, act.volume)] += 1
    if act.kind != "visit":
      following[act.mount] = act
  return small, harmless


def _removals(acts: Sequence[Act], discards: AbstractSet[Tuple[str, str]] = frozenset()) -> List[bool]:
  """For every action, whether it is a draw whose liquid is thrown away: the next delivery is to waste."""
  goes: Dict[str, bool] = {}
  found = [False] * len(acts)
  for index in range(len(acts) - 1, -1, -1):
    act = acts[index]
    if act.kind == "dispense":
      goes[act.mount] = is_waste(act.labware) or all((act.labware, well) in discards for well in act.wells)
    elif act.kind == "aspirate":
      found[index] = goes.get(act.mount, False)
  return found


def follow_liquid(imported: Imported, deck) -> None:
  """Follow every well's volume through the run, and say where the numbers do not add up.

  A well the protocol declares no liquid for and then draws from is given the least that keeps
  every draw under the liquid at the height the protocol draws from. A well it does declare is
  held to what was declared. A draw that is thrown away may ask for more than there is, once the
  run has put liquid in the well: supernatants are taken off that way, to leave nothing behind.
  """
  from .scene import liquid_height, liquid_height_is_known, liquid_volume

  def container(labware: str, well: str):
    return deck.get_resource(labware).get_item(well)

  shape_known = lru_cache(maxsize=None)(lambda key: liquid_height_is_known(container(*key)))

  def standing(key: Tuple[str, str], height: float, surely: bool = False) -> float:
    """What stands `height` mm deep. In a tapered well of unknown shape that is an overestimate, and surely only more than nothing."""
    return 0.0 if surely and not shape_known(key) else liquid_volume(container(*key), max(height, 0.0))

  removals = _removals(imported.acts, imported.discards)

  def needed(surely: bool) -> Dict[Tuple[str, str], float]:
    """What each well has to start with: at every draw, what has left it so far, and what must stand under the tip."""
    net: Dict[Tuple[str, str], float] = {}
    need: Dict[Tuple[str, str], float] = {}
    filled = set()
    for act, removal in zip(imported.acts, removals):
      if act.kind == "fresh":
        net.update({(act.labware, well): 0.0 for well in act.wells})
      if act.kind not in ("aspirate", "dispense") or act.labware == WASTE:
        continue
      for well in act.wells:
        key = (act.labware, well)
        if act.kind == "dispense":
          net[key] = net.get(key, 0.0) + act.volume
          filled.add(key)
          continue
        if removal and key in filled:  # it takes what there is, and what stands under the tip stays
          there = need.get(key, 0.0) + net[key]
          under = 0.0 if act.surface else standing(key, act.height, surely)
          net[key] -= min(act.volume, max(0.0, there - under))
          continue
        net[key] = net.get(key, 0.0) - act.volume
        deep = -act.height if act.surface else act.height  # under the tip, or under the surface it is held to
        cover = 0.0 if surely or act.surface else COVER
        need[key] = max(need.get(key, 0.0), standing(key, deep + cover, surely) - net[key])
    return need

  def capacity_of(key: Tuple[str, str]) -> float:
    return float(imported.labware[key[0]].body["wells"][key[1]]["totalLiquidVolume"])

  # `least` is what surely must be there; more than a well holds, or a well overfilled, is only said of that.
  least = {key: volume for key, volume in needed(surely=True).items() if key not in imported.declared}
  for key, volume in sorted(needed(surely=False).items()):
    if volume > 1e-6 and key not in imported.declared:
      start = volume * 1.01 + 1.0  # a little over, so a tip at the surface is under it
      imported.assumed[key] = min(start, max(capacity_of(key), least.get(key, 0.0)))
  least.update(imported.declared)

  held = {key: volume for key, volume in imported.assumed.items()}
  held.update(imported.declared)
  first, surely_first = dict(held), dict(least)  # what a well a person refills holds again
  over, dry, full, filled = set(), set(), set(), set()
  for key, volume in sorted(least.items()):
    capacity = capacity_of(key)
    if volume > capacity * 1.005 and key not in full:
      full.add(key)
      what = "is declared to hold" if key in imported.declared else "would have to start with"
      imported.problems.append(f"{key[0]}/{key[1]} {what} {volume:,.1f} uL, and the well holds {capacity:,.0f} uL")
  resolved: List[Act] = []
  for act, removal in zip(imported.acts, removals):
    if act.kind == "fresh":
      for well in act.wells:
        key = (act.labware, well)
        if key in held:
          now = first.get(key, 0.0)
          resolved.append(replace(act, wells=(well,), volume=now, height=max(held[key], 0.0)))
          held[key], least[key] = now, surely_first.get(key, 0.0)
      continue
    if act.kind not in ("aspirate", "dispense", "visit") or act.labware == WASTE:
      resolved.append(act)
      continue
    tall: Optional[float] = None if act.surface else act.height
    for well in dict.fromkeys(act.wells):
      key = (act.labware, well)
      share = act.volume * act.wells.count(well)
      before = held.get(key, 0.0)
      if act.kind == "aspirate":
        least[key] = max(0.0, least.get(key, 0.0) - share)
      if tall is None:  # held to the liquid's surface, which the analysis leaves to the robot to find
        moved = {"aspirate": -share, "dispense": share}.get(act.kind, 0.0) if act.surface == "end" else 0.0
        tall = max(0.1, liquid_height(container(*key), max(before + moved, 0.0)) + act.height)
      if act.kind == "visit":
        continue
      if act.kind == "aspirate" and removal and key in filled:
        held[key] = before - min(share, max(0.0, before - liquid_volume(container(*key), max(tall, 0.0))))
      elif act.kind == "aspirate":
        if share > before + 1e-6 and key not in dry:
          dry.add(key)
          imported.problems.append(
            f"command {act.command} draws {share:g} uL from {key[0]}/{key[1]}, which holds {max(before, 0.0):,.1f} uL then"
          )
        held[key] = before - share
      else:
        capacity = capacity_of(key)
        held[key] = before + share
        least[key] = least.get(key, 0.0) + share
        filled.add(key)
        if least[key] > capacity * 1.005 and key not in over and key not in full:
          over.add(key)
          start = 0.0 if key in imported.declared else surely_first.get(key, 0.0)
          imported.problems.append(
            f"command {act.command} fills {key[0]}/{key[1]} to {least[key]:,.1f} uL, and the well holds {capacity:,.0f} uL"
            + (f"; that counts the {start:,.1f} uL it must start with for its draws to stay under the liquid" if start > 0.05 and least[key] - start <= capacity else "")
          )
    resolved.append(replace(act, height=tall if tall is not None else act.height, surface=""))
  imported.acts = resolved
  imported.final = held


def _heads(imported: Imported) -> Dict[str, List[int]]:
  """The replay's channels each pipette stands for."""
  channels: Dict[str, List[int]] = {}
  for mount in ("left", "right"):
    if mount in imported.pipettes:
      first = sum(len(c) for c in channels.values())
      channels[mount] = list(range(first, first + imported.pipettes[mount][1]))
  return channels


async def record(imported: Imported, deck) -> List[Step]:
  """Send the actions to a recording backend on `deck`. Returns the steps it recorded."""
  from pylabrobot.liquid_handling import LiquidHandler
  from pylabrobot.resources import Coordinate, set_tip_tracking, set_volume_tracking

  from .opentrons_scene import PITCH

  # The liquid is followed by `follow_liquid` and by the replay, which report every place the
  # numbers do not add up. PyLabRobot's own tracking would stop at the first.
  set_volume_tracking(False)
  set_tip_tracking(True)
  channels = _heads(imported)
  backend = RecordingBackend(num_channels=max(1, sum(len(c) for c in channels.values())))
  try:
    with warnings.catch_warnings():
      warnings.simplefilter("ignore")
      handler = LiquidHandler(backend=backend, deck=deck)
      await handler.setup()
      for act in imported.acts:
        if act.kind == "fresh":
          backend.refresh(deck.get_resource(act.labware).get_item(act.wells[0]), act.height, act.volume)
          continue
        use = [channels[act.mount][c] for c in act.channels]
        try:
          if act.kind == "drop":
            if len(use) == len(channels[act.mount]):
              await handler.discard_tips(use_channels=use)
            else:  # the whole pipette goes to the middle of the trash, whichever channels have a tip
              middle = (len(channels[act.mount]) - 1) / 2
              await handler.drop_tips(
                [deck.get_resource("trash")] * len(use), use_channels=use,
                offsets=[Coordinate(0, (middle - c) * PITCH, 0) for c in act.channels],
              )  # fmt: skip
            continue
          resource = deck.get_resource(act.labware)
          if act.kind == "make_room":
            for well in act.wells:
              if resource.get_item(well).tracker.has_tip:
                resource.get_item(well).tracker.remove_tip(commit=True)
            continue
          if act.kind == "refill":
            resource.fill()
            continue
          items = [resource.get_item(well) for well in act.wells]
          if act.kind == "pick_up":
            await handler.pick_up_tips(items, use_channels=use)
            continue
          if act.kind == "return":
            await handler.drop_tips(items, use_channels=use)
            continue
          # The well floor is height 0; a tip sent below it is sent there, so that the replay runs into the floor.
          below = min(act.height, 0.0) if act.labware != WASTE else 0.0
          offsets = [Coordinate(act.x, act.y + aside, below) for aside in act.aside]
          if act.kind == "visit":
            backend.visit(items, [handler.head[c].get_tip() for c in use], use, offsets, max(act.height, 0.05))
            continue
          send = handler.aspirate if act.kind == "aspirate" else handler.dispense
          tall = max(act.height, 0.05) if act.labware != WASTE else 5.0
          await send(
            items, vols=[act.volume] * len(items), use_channels=use, liquid_height=[tall] * len(items),
            offsets=offsets, spread="custom",
          )  # fmt: skip
        except Exception as error:  # PyLabRobot's tip tracking said no
          imported.problems.append(f"command {act.command} ({act.kind} at {act.labware}): {error}")
          imported.stopped = f"the replay stops at command {act.command}, which PyLabRobot's tip tracking refuses"
          break
      await handler.stop()
  finally:
    set_volume_tracking(True)
  return backend.steps


def tallest(imported: Imported) -> float:
  from .opentrons_scene import _TRASH

  heights = [_TRASH[imported.profile.robot_type][1][2]]
  heights += [float(item.body["dimensions"]["zDimension"]) for item in imported.labware.values()]
  return max(heights)


async def rehearse_imported(imported: Imported, **options) -> Rehearsal:
  """Follow the liquid, then replay the actions in the physics scene."""
  from .opentrons_scene import CLEARANCE

  deck = build_deck(imported)
  follow_liquid(imported, deck)
  steps = await record(imported, deck)
  for (labware, well), volume in imported.final.items():  # so the report says what every well ends with
    item = deck.get_resource(labware).get_item(well)
    kept = min(max(volume, 0.0), float(item.max_volume))
    item.tracker.set_liquids([(None, kept)] if kept > 1e-9 else [])
  options.setdefault("traverse_z", tallest(imported) + CLEARANCE)
  options.setdefault("start_volumes", imported.start_volumes())
  options.setdefault("leftovers", True)
  options.setdefault("waste", {deck.get_resource(name).get_item(well).name for name, well in imported.discards})
  # An 8-channel head is rigid, so it cannot be asked to close up: a plate drawn with rows 8.9 mm apart is
  # still reached. Rows half a millimetre off are another matter; the last tip is then 3.5 mm out.
  options.setdefault("min_channel_pitch", 8.5)
  options.setdefault("heads", [head for head in _heads(imported).values() if len(head) > 1])
  return _on_purpose(imported, rehearse(deck, steps, **options))


def _on_purpose(imported: Imported, result: Rehearsal) -> Rehearsal:
  """Take out of the failures what protocols do deliberately, and say it in the notes instead."""
  aimed = {s.index for s in result.steps if s.kind == "move_to" or s.off_centre}

  def on_purpose(c) -> bool:
    if "/wall" not in c.geom or c.kind not in ("move_to", "aspirate", "dispense"):
      return False
    if c.part != "tip":  # the barrel is drawn at a nominal width, which Opentrons' definitions do not give
      return c.depth <= TOUCH
    return c.depth <= (TOUCH if c.step in aimed else GRAZE)

  racks = {name: item for name, item in imported.labware.items() if item.tips}

  def over_a_rack(c) -> bool:
    """An empty channel no lower over a rack than a channel goes to take a tip there. A rack's height is given with
    its tips in, and how much lower its frame is, is not."""
    rack = racks.get(c.resource.partition("_tipspot_")[0])
    reference = result.steps[c.step].reference
    if c.part != "empty channel" or rack is None or reference is None:
      return False
    top = float(rack.body["dimensions"]["zDimension"])
    return top - reference[2] <= float(rack.body["parameters"].get("tipOverlap", 0.0)) + 1.0

  result = replace(result, collisions=[c for c in result.collisions if not over_a_rack(c)])
  touches = [c for c in result.collisions if on_purpose(c)]

  def from_above(issue) -> bool:
    return issue.kind == "outside" and issue.action == "dispense" and issue.gap <= DROPPED_FROM

  dropped = [i for i in result.liquid if from_above(i)]
  if touches:
    where = Counter(c.resource for c in touches)
    imported.notes.append(
      f"tips or channels that touch the side of a well, by {max(c.depth for c in touches):.2g} mm at most: "
      + ", ".join(f"{n} in {name}" for name, n in sorted(where.items()))
    )
  if dropped:
    where = Counter(i.resource.rsplit("_well_", 1)[0] for i in dropped)
    imported.notes.append(
      f"deliveries dropped from above the rim, from {max(i.gap for i in dropped):g} mm at most: "
      + ", ".join(f"{n} in {name}" for name, n in sorted(where.items()))
    )
  if touches or dropped:
    result = replace(
      result,
      collisions=[c for c in result.collisions if not on_purpose(c)],
      liquid=[i for i in result.liquid if not from_above(i)],
    )
  return result


def load(path: Path, labware: Sequence[Path] = ()) -> Imported:
  """Analyse a Python protocol, or read an analysis saved as JSON, and turn it into what the replay takes."""
  path = Path(path)
  custom = custom_definitions(list(labware))
  if path.suffix == ".json":
    try:
      doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
      raise ImportFailed(f"{path} is not JSON: {error}") from None
    if not isinstance(doc, dict) or "commands" not in doc or "robotType" not in doc:
      raise ImportFailed(f"{path} is not an analysis from Opentrons' software: it has no commands or no robotType")
    return read(doc, "a saved analysis", custom)
  doc, by = analyse(path, labware)
  return read(doc, by, custom)


__all__ = [
  "Act", "ImportFailed", "Imported", "Placed", "Spot", "analyse", "build_deck", "custom_definitions", "follow_liquid",
  "load", "read", "record", "rehearse_imported",
]
