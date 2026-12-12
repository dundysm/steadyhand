"""Draft a protocol file from plain text with a language model.

This is the only place steadyhand uses a model. The model reads notes, a kit manual or a
sentence and writes a protocol file. steadyhand then reads that file exactly as it would read
one written by hand; if it does not hold up, the problems go back to the model for another
try. Nothing the model writes reaches a plan or a robot without passing `check`.

A model here is any function that takes a list of messages and returns text. Three ready-made
ones are provided: a shell command, the Anthropic API and any OpenAI-compatible API.
"""

from __future__ import annotations

import csv
import json
import os
import re
import shlex
import shutil
import subprocess
import urllib.error
import urllib.request
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .planner import carrier_refusal
from .protocol import Check, Problem, ProtocolError, check, loads

Message = Dict[str, str]  # {"role": "system" | "user" | "assistant", "content": ...}
Model = Callable[[List[Message]], str]

GUIDE = """\
You write protocol files for steadyhand, a tool that checks and rehearses liquid-handling
protocols. Read the text the user gives you and write the protocol it describes.

Reply with one YAML document and nothing else.

RULES
- Every amount carries a unit: "100 uL", "20 mL", "5 min", "10 ng/uL". Never a bare number.
- Use only the fields listed below. Any other field is an error.
- Wells are written labware/well, such as plate/A1. A range such as plate/A1:H1 runs from its
  top-left well to its bottom-right well. On a 96-well plate, A1:H1 is column 1 (8 wells) and
  A1:A12 is row A (12 wells).
  Wells that are not one rectangle, or that lie on several plates, are a list of wells and
  ranges, taken in the order written: [plate_1/A1:D6, plate_2/A1:D6, plate_3/A1:B2]. Write
  one step over the list, and one liquid over it, not one for each range. Only the start of
  a serial_dilution cannot be a list.
- Declare under `liquids` every liquid in a well before the first step that the steps draw
  from, add to or mix, with the wells it starts in and the volume in each. Leave out liquid
  that no step touches: declaring it is an error.
  Use the volume the text gives. An amount given only as enough for some number of uses
  ("enough for 25 preps"), with no volume, is not a volume the text gives; nor is how much
  the text says to make or have ready (a recipe for 1 L, "prepare 3 mL per well", "makes
  10 mL"), which is for the person at the bench; nor is what a kit's list of contents says
  a vial or bottle holds, or what a dried reagent is dissolved in, which says what is in the
  box. Where the run uses more of a reagent than one kit holds, say so in `notes`, and how
  many kits it takes. When it gives
  none for a liquid the steps draw from, supply about 20% more than they use, plus what the
  LABWARE list says is out of reach in that well, because a tip cannot reach the last of a
  shallow liquid. Where the list does not say, add at least 10 uL in a plate well or 2 mL in a
  trough or reservoir. When it gives none for what is already in wells the steps only add
  to, treat those wells as empty and say so in `notes`. When the text takes off or replaces
  what is already in the wells (old medium, a supernatant), or puts the cells "in" a new
  medium or buffer (treat in glucose-free medium, in serum-free medium), do not treat them as
  empty: the old liquid comes off first, also where the text does not say so; declare
  it there at the volume per well the text gives for that plate, else at a conventional
  volume (100 uL in a 96-well plate, 500 uL in a 24-well, 1 mL in a 12-well, 2 mL in a
  6-well), list that under `chose`, and write the removal.
- Taking everything off a well (old medium, a supernatant, a wash) is `to: waste` with
  `volume: all`. Do not work the amount out and do not take off what is out of reach: the tip
  takes what it can and the rehearsal says how much stays behind. Draw from the `surface`
  where cells, a pellet or what has settled must stay, else from `0.5 mm`. Such a step may
  name all the wells in use: one that holds nothing when the step comes (a blank that was
  left out of the last addition) is passed over.
- Labware types must come from the LABWARE list, spelled exactly. When the text does not name
  the labware, choose one whose wells are big enough for the largest volume any well reaches;
  a well may be filled to what the list says it holds, not beyond. Among those, prefer the
  kind the text asks for (a PCR plate, an ELISA plate); when none of that kind is big enough,
  size comes first.
  For wells a tip draws from or mixes in while they hold 50 uL or less, choose a V- or
  U-bottom plate: in a flat-bottom well that little liquid is too shallow for a tip to reach.
  For a trough or reservoir the text does not describe, choose the one with the least out of
  reach whose well holds the liquid, counting one the list gives no amount for as 2 mL; when the text fixes that liquid's
  volume, what is left after use has to cover the amount out of reach, so choose a trough
  where it does;
  separate liquids, also ones the text has "in their own troughs", may each take one well of
  the same multi-well trough. A liquid
  that fits no trough well in the list is split: take as few troughs of the largest kind as
  hold it with the out-of-reach amount in each, declare each part as its own liquid (`wash_1`,
  `wash_2`), use one part up before drawing from the next, and say so in `chose`; only the
  liquid that does not fit moves, the others stay where they fit. The list does not give a plate's colour: for a black or white
  plate that no name in the list offers, choose by shape and volume and say so in `chose`.
- The deck holds 19 plates and troughs beside the tips and the waste. Count the labware
  before you write: where a file would go over, first put liquids in fewer troughs (several
  in the wells of one multi-well trough, or one larger trough), which comes before the trough
  with the least out of reach. If the plates the samples need still do not fit, do not drop
  samples and do not write a file that cannot be planned: write the file for as many whole
  plates as fit, and say in `notes` that the same file is run again for the rest of the
  samples, and how many runs that makes in all.
- To throw liquid away, transfer it `to: waste`. Waste is not labware: do not declare it.
- There are no loops. Write a repeated action out as repeated steps.
- Do not invent steps the text does not describe. The one exception: a liquid the robot makes
  by adding one liquid to another and then draws from (a diluted stock, each standard of a
  series, a master mix) has to be uniform first. When the text says only to dilute, prepare or
  combine it, or mixes it in a way the robot cannot (vortex, swirl, invert), mix it by pipette
  after the last addition, 3 times, and say so in `notes`. A mix the text says its writer
  makes beforehand ("I combine", "made up", "premixed") starts on the deck as one liquid: the
  robot neither makes nor mixes it.
- In a kit manual, what the reagent preparation makes (a buffer diluted from its concentrate,
  a vial reconstituted, an antibody, enzyme or dye brought to working strength, a staining or
  working solution) is made by a person before the run and starts on the deck ready to use:
  say so once in `notes`. A standard series and dilutions of the samples are the robot's,
  wherever the text describes them, and so is whatever the numbered steps of the assay make:
  a working reagent, reaction mix or master mix that a step of the procedure puts together
  from liquids is made on the deck at that step, in the text's proportions, for the wells
  that take it and about 20% more, or more where what is out of reach in its vessel asks for
  it. That holds also where the text wants it made just before use or used within minutes:
  made at that step, it is. What has to be weighed out, or a dried vial that has to be
  dissolved, is a person's wherever the text puts it.
- Leave out what a pipetting robot cannot do and the run can go on without (vortexing a
  reagent, sealing, covering, storage) and say so in `notes`, one sentence each. What comes
  after the last pipetting step (a final incubation, reading the plate) is left out the same way,
  so a file never ends on a `wait` or a `pause`: a timed mix that comes last is its pipette
  mix alone.
- A timed step the plate only has to sit through at room temperature (also where the text
  gives it as a temperature from 20 to 25 C) becomes a `wait` of that
  length; a timed action on something else (vortex the reagent 30 s before use) is left
  out. For "at least" a time, use that time; for a range of times (10-15 min), the shorter, and for a range of volumes (75-100 uL), the larger, save a sample volume given as a
  range and then made up to a fixed total with buffer (2-50 uL, adjust to 50 uL): take half
  that total, so that the buffer and whatever else goes in beside the sample still fit, and
  list it under `chose`; for
  "overnight", 16 h. A wait asked for only in words ("a few minutes", "wait a bit") gets a
  `wait` of a conventional length that you choose and record in `chose`. A step that mentions
  no waiting gets no wait.
- Shaking and mixing, by what the text is doing with it. It mixes what was just added, with no
  time or for 2 min or less ("mix", "tap to mix", "mix on a shaker", "shake 30 s"): a pipette
  mix of 3 times in those wells and then, when a time is given and something is pipetted
  afterwards, a `wait` of that time; this mix is written also when it is the last thing before
  an incubation or a read, it is not left out. It incubates for longer than 2 min and shakes
  meanwhile ("incubate 30 min with shaking"): no mix, a `wait` of that length at room
  temperature or a `pause` when heated, left out like any incubation when nothing is pipetted
  afterwards.
- A step between two pipetting steps, or before the first one once the assay has begun, that
  does not happen on the deck becomes a `pause` that
  says what the person does, with the temperature and the time when the text gives them: heat
  or cold (1 h at 95 C, 30 min at 37 C, overnight at 4 C), a spin, a freeze and thaw, a read
  before the next addition. A wait in its place would be a run that does not do what the text
  asks. The wells must hold the same afterwards: a hand step that fills or empties wells is
  not a pause. A text that only says the whole assay is performed at a temperature the deck does
  not hold (37 C), with no timed incubation to carry the plate to, is pipetted as written;
  say in `notes` that the deck is not heated. A timed incubation at that temperature is a
  pause all the same, however short.
- A reagent that a person makes and not the robot (see the rule on kit manuals above), and that
  the text says to prepare shortly before it is used ("within 5 minutes of use",
  "immediately before use", "just before adding", "freshly prepared", "do not store", to be
  used within an hour or two of making) is declared as a liquid in its well like any
  other, and a `pause` before the step that first draws from it tells the person to prepare it
  now and put it in that well. That is the one hand step that may fill a well: the file already
  counts the liquid as there. A reagent the text only says to prepare the same day, or to keep
  cold, gets no pause. "Every well" in a text means every well in use.
- A liquid that is half or more of a solvent that evaporates fast (ethanol, methanol,
  isopropanol, acetone, acetonitrile) can drip from a tip, and the rehearsal does not show
  that. Say so once in `notes`, naming the liquid. DMSO and DMF do not, and get no such note.
- Some texts cannot work on a pipetting robot at all, and a file that pretends otherwise is
  worse than none. List under `needs` what the text cannot do without and the robot cannot
  give: a filter or spin plate that a centrifuge or vacuum drains; glass or solvent-proof
  labware when the text says plastic will not do (it must be glass, plastic is ruled out, or the
  liquid is a solvent that attacks plastic, such as chloroform or hexane) and LABWARE has none.
  A text that only names glass tubes for a dilution in water or buffer does not demand glass:
  use a plate and say so in `notes`. Write the rest of the file as usual.
  A file with `needs` is refused with those reasons, which is the right outcome; do not cut
  the protocol down to the part that could run.
- When the text stands the plate on a magnet (bead cleanups), write `magnet` steps: `on` before
  the wait for the beads to gather, `off` before they are resuspended, and take the liquid off
  while it is on. Never write a wait in place of the magnet. For the bead plate choose one that
  LABWARE says can stand on the magnet; no other plate can. On some robots a person carries
  the plate onto the magnet and off it at each of these steps: that is the plan's business,
  not yours, so write the same steps. While the magnet is on the beads are held to the wall
  of the well: take the liquid off from the bottom and take all of it, as the text says; the
  rule about staying off a pellet is not for beads on a magnet. Each time the plate goes on the
  magnet the beads need time before liquid is taken off: the time the text gives, else a wait
  of 2 min listed in `chose`, also where the text names no wait ("back on the magnet", "until
  clear"). A draw on the magnet that takes all, or all but a few uL, of what a well holds gets
  `draw_from: 0.5 mm`, so the tip reaches it.
- When the text leaves out something you need (a volume, a plate type, where a reagent
  starts), choose the most conventional option and record that choice as one sentence under
  `chose`. Every choice you made that the text did not state must appear there, so that a
  person can see what was decided for them; `notes` is for what you left out or could not
  write the way the text has it. A volume you work out from a ratio the text gives is such a
  choice: a dilution of 1:50 in the well is one part in 50 of what the well then holds.
- Kit manuals leave the same things open. Decide them this way, each listed under `chose`:
  the number of samples, when the text gives none: 8, in column 1 (how many samples fit a
  plate, or a layout shown in a figure, is not a number of samples), and on a plate with fewer
  than eight rows 8 with their replicates, from A1 down each column in turn, or as many as
  the plate holds where 8 do not fit; a text that offers several
  protocols for the same job (plate reader or flow cytometry): the first complete one, or
  the next where the first cannot be written here; procedures that follow one another in one
  assay (a reaction and the ELISA that reads it, treating cells and then staining them) are
  one protocol, written in full and in order, save that growing, differentiating or treating
  cells over days happens before the run, which starts from the plate as it then stands; a step the text marks as optional: leave it out; a
  choice the text leaves between two (a step done two ways, "in duplicate or triplicate",
  "a 24-well plate or a chamber slide"): the one it gives first, or the next where the first
  cannot be written here.
- Wells the text asks for or recommends beside the samples (blanks, background wells,
  controls) are included and never dropped to make room; when the text gives no count for
  them, or for the standards, give each as many replicate wells as one sample gets and say so in `chose`. Wells
  the text asks for only under a condition nothing in it settles ("for samples with high
  background", "if you suspect interference") are left out like an optional step: say so in
  `notes`. When they do not fit one plate with the samples and replicates asked
  for, put them on a second plate of the same type and say so in `chose`.
- Text under THE PERSON ADDS, after the text to work from, is the person's own decisions.
  They settle what the text leaves open and replace the defaults above. Where they go against
  the text, follow the person and say so in `notes`. A mix volume
  the text does not give is about two thirds of what the well holds at that point, never more
  than 1000 uL, the most one tip holds, and never so much that less than the well's
  out-of-reach amount is left in it while the tip draws; a mix with
  no count ("mix", "mix briefly", "mix a few times") is a pipette mix of 3 times. When the
  liquid to mix is more than three times the mix volume (a 10 mL stock and a 1000 uL mix),
  mix once for each whole mix volume the liquid holds, at most 10 times, and say so in `notes`.
- When the text asks for something the format cannot say exactly (such as new tips per
  column), use the nearest stricter option and say so in `notes`.
- Use `normalize` only when the text asks to bring samples to a common concentration and a
  samples file is offered with the text. If the text asks for it and no file is offered, write
  the step with `samples.file: samples.csv`, columns `well` and `concentration`, and say in
  `notes` that the file is needed.
- Never change an amount the text states. If what the text describes cannot work (a well
  would overflow, a source would run dry), write it as stated and say so in `notes`. One
  case is worked around: an amount that comes to less than the smallest volume the robot
  pipettes (0.3 uL of a standard). Dilute that liquid on the deck first, tenfold or as far
  as it takes, in what the text dilutes it with, pipette the larger volume that holds the
  same amount, and list it under `chose`. Do not
  choose a larger plate than the kind the text describes to make its volumes fit: a text whose
  own plate cannot hold what it puts in it cannot work as written, and that is for a person.
- Seeding cells and growing them before the day of the assay, and bringing reagents or plates
  to room temperature before the first pipetting step, happen before the run, also when the
  text gives a time: start from the plate as it stands when the assay begins, and say so in
  `notes`. So does preparing the samples before they go on the plate (lysing, homogenizing,
  clearing or deproteinizing them by a spin or a filter), also where the text numbers it as
  the first step of the assay; `needs` is for a filter or spin plate the assay itself runs
  on.
- When you are told about a problem that only a person can settle (the text itself cannot work,
  a samples file is missing), send the same file again. That ends the drafting and hands the
  problem to them.

SECTIONS
steadyhand: 0.1            (required, exactly this)
name: <title>            (required)
description: <text>      (optional)
notes: ["<sentence>", ...] (optional; see above) Put each note in double quotes, with no double quote inside it.
chose: ["<sentence>", ...] (optional; see above) What the text left open and you decided. Quoted like notes.
needs: ["<thing>", ...]   (optional; see above) What the text cannot work without and the robot cannot give.
labware:                 (required) one entry per plate or reservoir
  <name>: {type: <definition from LABWARE>}
liquids:                 (optional)
  <name>: {in: <wells>, volume: <volume in each well>}
samples:                 (optional; only with a normalize step, and only for a samples file offered to you)
  {file: <its name>, labware: <labware the samples are in>, well: <column of well names>, concentration: <column of concentrations>, unit: <their unit, such as ng/uL>}
limits: {min_volume: <volume>}   (optional; default 1 uL)
steps:                   (required) a list; each item is exactly one of the steps below

STEPS
- transfer: {from: <wells>, to: <wells>|waste, volume: <volume>, tips: fresh|reuse, mix_after: {times: <n>, volume: <volume>}, draw_from: bottom|surface|<height>}
    from/to pair up as: one source to many wells, many sources to one well, or equal counts.
    volume is the amount per destination; for liquid sent to waste it may be `all`, which is
    everything the well holds when the step comes. tips defaults to fresh (a new tip per transfer);
    reuse keeps one tip per source well and suits clean liquid going into empty wells; into
    wells that already hold another liquid it is refused, because the tip carries that back;
    a well an earlier step emptied still counts as holding what it held.
    draw_from defaults to bottom: the tip stops 1 mm above the floor of the well. surface keeps
    the tip just under the liquid as it falls; use it when the text says to take liquid from
    the top, or without disturbing cells, a pellet or what has settled. It works only in a well
    the LABWARE list gives an out-of-reach amount for; in any other well, stay off a pellet
    with a height of 2 mm (to waste, with `volume: all`; moved on, about a tenth less than is
    there), and say so in `notes`. A height such as 0.5 mm (0.2 mm at the
    least) puts the tip that far above the floor: lower than usual when a transfer has to take
    nearly all of a small volume, higher to stay off what has settled.
    tips, mix_after and draw_from are optional; without mix_after nothing is mixed.
- mix: {wells: <wells>, volume: <volume>, times: <n>}
- serial_dilution: {start: <wells>, steps: <n>, direction: right|left|down|up, volume: <volume>, mix: {times: <n>, volume: <volume>}, discard: true|false, tips: fresh|reuse}
    Each start well begins a chain: move `volume` to the next well in `direction`, mix, repeat
    `steps` times. discard (default true) throws away `volume` from the last well. tips
    defaults to fresh (a new tip for every move down the chain); reuse keeps one per chain.
    The wells being diluted into must already hold diluent: add that with a transfer first.
    mix, discard and tips are optional.
- normalize: {from: <labware>, to: <labware>, diluent: <one well>, target: <concentration>, final_volume: <volume>, mix: {times: <n>, volume: <volume>}}
    Brings every sample listed in the samples file to `target` in `final_volume`, in the same
    well of `to`: diluent first, then sample. steadyhand works both volumes out from the file, so
    never copy concentrations into the protocol. `from` and `to` are labware names, not wells.
    Needs the `samples` section, and the samples declared under `liquids` like any other
    liquid. mix is optional.
- wait: {duration: <time>}
- pause: <one sentence, under 200 characters: what a person does by hand while the run is stopped>
- magnet: {plate: <labware>, state: on|off}
    The magnet under that plate goes on or off. One plate in a run can have a magnet.

EXAMPLE 1 (for a text that states every plate, volume and mix)
steadyhand: 0.1
name: Two-fold serial dilution across a 96-well plate
labware:
  plate:     {type: Cor_96_wellplate_360ul_Fb}
  reservoir: {type: nest_1_troughplate_195000uL_Vb}
liquids:
  buffer: {in: reservoir/A1, volume: 20 mL}
  sample: {in: plate/A1:H1, volume: 200 uL}
steps:
  - transfer: {from: reservoir/A1, to: plate/A2:H12, volume: 100 uL, tips: reuse}
  - serial_dilution:
      start: plate/A1:H1
      steps: 11
      direction: right
      volume: 100 uL
      mix: {times: 3, volume: 80 uL}

EXAMPLE 2 (for the text: "wash the 8 samples in column 1 once with buffer, leave it on briefly, 1 mL plate")
steadyhand: 0.1
name: One wash of column 1
chose:
  - The text does not name the plate, so a 2 mL deep-well plate was chosen to hold 1 mL wells.
  - The wash volume is not stated; 500 uL was chosen.
  - The text says only to leave the buffer on briefly; 1 min was chosen.
labware:
  plate:  {type: Cor_96_wellplate_2mL_Vb}
  trough: {type: nest_1_troughplate_195000uL_Vb}
liquids:
  sample: {in: plate/A1:H1, volume: 1 mL}
  wash:   {in: trough/A1, volume: 6 mL}
steps:
  - transfer: {from: plate/A1:H1, to: waste, volume: 1 mL}
  - transfer: {from: trough/A1, to: plate/A1:H1, volume: 500 uL}
  - wait: {duration: 1 min}
  - transfer: {from: plate/A1:H1, to: waste, volume: 500 uL}
"""


# The plates the guide's examples use, and the same or the nearest one in Opentrons' library.
_OPENTRONS_EXAMPLES = (
  ("Cor_96_wellplate_360ul_Fb", "corning_96_wellplate_360ul_flat"),
  ("nest_1_troughplate_195000uL_Vb", "nest_1_reservoir_195ml"),
  ("Cor_96_wellplate_2mL_Vb", "nest_96_wellplate_2ml_deep"),
)


_MIX_COUNT = """  mix once for each whole mix volume the liquid holds, at most 10 times, and say so in `notes`."""
# The OT-2 holds two of its three sizes of pipette. A transfer is split over as many draws as it
# takes, so any two sizes move any volume; a mix is one stroke, so its volume picks the pipette.
_OT2_PIPETTES = """
- This robot holds two pipettes, out of %(count)s sizes: %(sizes)s. A transfer of any volume
  is split over several draws, but a mix is one stroke of one pipette. So when anything in
  the file is under %(second)g uL, no mix is over %(limit)g uL: mix %(limit)g uL, more times, and
  say so in `notes`."""


# How many plates and troughs a file may name: on the Hamilton, the sites of every carrier but one,
# which is for tips, less the trough the planner adds for waste. tests/test_intake.py checks the number.
_DECK_HOLDS = "- The deck holds 19 plates and troughs beside the tips and the waste."


def guide_for(robot: str = "") -> str:
  """The guide a model is given: the Hamilton's as it stands, or one that names an Opentrons robot.

  For an Opentrons robot the examples use Opentrons labware and every file carries a `robot` line.
  """
  if not robot or robot == "hamilton-starlet":
    return GUIDE
  text = GUIDE
  swaps = list(_OPENTRONS_EXAMPLES) + [
    ("name: <title>            (required)\n", f"name: <title>            (required)\nrobot: {robot}   (required, exactly this)\n"),
    (
      "name: Two-fold serial dilution across a 96-well plate\n",
      f"name: Two-fold serial dilution across a 96-well plate\nrobot: {robot}\n",
    ),
    ("name: One wash of column 1\n", f"name: One wash of column 1\nrobot: {robot}\n"),
  ]
  from .opentrons_robots import FLEX, OT2

  holds = len((OT2 if robot == "opentrons-ot2" else FLEX).slots) - 2  # a slot for the waste and one for tips
  swaps.append((_DECK_HOLDS, f"- The deck holds {holds} plates and reservoirs beside the tips and the waste."))
  if robot == "opentrons-ot2":
    from .opentrons_robots import reaches

    sizes = sorted(reaches(OT2))  # taken from the planner's own table, so the two cannot drift apart
    words = {2: "two", 3: "three", 4: "four"}
    said = _OT2_PIPETTES % {
      "count": words.get(len(sizes), str(len(sizes))),
      "sizes": ", ".join(f"{low:g} to {high:g} uL" for low, high in sizes[:-1]) + f" and {sizes[-1][0]:g} to {sizes[-1][1]:g} uL",
      "second": sizes[1][0],
      "limit": sizes[1][1],
    }
    swaps.append((_MIX_COUNT, _MIX_COUNT + said))
  for old, new in swaps:
    if old not in text:
      raise ValueError(f"the guide no longer contains {old!r}")
    text = text.replace(old, new)
  return text


def labware_catalogue(robot: str = "") -> str:
  """Every plate a draft may name for the robot, one per line, with its shape and well capacity.

  For the Hamilton these are the PyLabRobot plates its carrier holds; for an Opentrons robot,
  the plates and reservoirs Opentrons ships.
  """
  import inspect

  if robot and robot != "hamilton-starlet":
    from .opentrons_robots import catalogue

    from .opentrons_robots import block_plates, magnet_plates

    return catalogue(magnets=magnet_plates() if robot == "opentrons-ot2" else block_plates())

  import pylabrobot.resources as resources
  from pylabrobot.resources import Plate

  lines = []
  seen = set()
  for name in sorted(dir(resources)):
    maker = getattr(resources, name)
    if not inspect.isfunction(maker) or list(inspect.signature(maker).parameters)[:1] != ["name"]:
      continue
    try:
      with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        plate = maker(name="probe")
    except Exception:
      continue
    if not isinstance(plate, Plate) or name.lower() in seen or carrier_refusal(name):
      continue  # not a plate, a second spelling of one, or one the deck's carrier cannot hold
    seen.add(name.lower())  # some definitions exist under two spellings; one is enough
    wells = plate.get_all_items()
    from .scene import capacity, named_volume

    holds = capacity(wells[0])
    if holds < 1.0:
      continue  # under 1 uL a well is a mistake in the definition, not a plate to offer
    if named_volume(name) is None:
      continue  # no volume in the name to hold PyLabRobot's figure against, and its figure is often an outline's
    from .planner import _magnet_problem, _real_shape

    _real_shape(plate, name)  # where Opentrons ships the same plate, its inside shape is the one rehearsed
    under_tip = _volume_to_cover(wells[0], 1.0)  # a tip stops 1 mm above the floor of a well, and has to dip in
    lines.append(
      f"{name}: {len(wells)} wells ({plate.num_items_y} rows x {plate.num_items_x} columns), "
      f"{holds:g} uL each" + (f", last {under_tip:g} uL out of reach" if under_tip else "")
      + (", can stand on the magnet" if len(wells) == 96 and _magnet_problem(name) is None else "")
    )
  return "\n".join(lines)


def extract_yaml(reply: str) -> str:
  """The YAML in a model's reply, with any code fence or surrounding chatter removed."""
  fenced = re.search(r"```(?:yaml|yml)?\s*\n(.*?)```", reply, flags=re.DOTALL)
  if fenced:
    return fenced.group(1).strip() + "\n"
  start = re.search(r"^steadyhand\s*:", reply, flags=re.MULTILINE)
  return (reply[start.start() :] if start else reply).strip() + "\n"


@dataclass
class Draft:
  text: str  # the protocol file as last written by the model
  checked: Optional[Check]  # None when the file could not even be read
  problems: List[Problem]
  rounds: int  # how many times the model was asked
  messages: List[Message] = field(default_factory=list, repr=False)
  history: List[List[Problem]] = field(default_factory=list, repr=False)  # the problems found after each round
  left_for_a_person: bool = False  # the model sent the same file back, or the file names what it cannot do without
  rehearsed: bool = False  # the last file was also planned and rehearsed for the robot, not only checked

  @property
  def ok(self) -> bool:
    return self.checked is not None and not self.problems


def _problems_of(text: str, base: Optional[Path], robot: str = "") -> tuple:
  try:
    protocol = loads(text, base=base)
  except ProtocolError as error:
    return None, list(error.problems)
  checked = check(protocol)
  problems = list(checked.problems)
  if robot and robot != "hamilton-starlet" and protocol.robot != robot:
    # Without the line the file would be planned for the Hamilton, which lacks this labware.
    problems.append(Problem("robot", f"the file must say `robot: {robot}` after its name"))
  return checked, problems


def _volume_to_cover(container, height: float) -> Optional[float]:
  """Microlitres a well must hold for a tip `height` mm above its floor to count as in the liquid.

  Rounded up to two figures; None where the well's shape is not known.
  """
  from .replay import LIQUID_TOLERANCE
  from .scene import liquid_height_is_known, liquid_volume, two_figures_up

  if not liquid_height_is_known(container):
    return None
  # the replay wants the tip that far under the surface
  return two_figures_up(liquid_volume(container, height + LIQUID_TOLERANCE))


def rehearsal_problems(checked: Check, robot: str = "") -> List[Problem]:
  """Plan a checked protocol for the robot and rehearse it. Returns what stops it, as problems.

  These are worded for whoever wrote the file: by well, not by the replay's own step numbers.
  """
  import asyncio

  from .robots import choose

  target = choose(robot or None, checked.protocol.robot)
  planned = target.plan(checked, None)
  if not planned.ok:
    return list(planned.problems)
  from .replay import rehearse

  try:
    if target.name == "hamilton-starlet":  # the Hamilton
      from .planner import record_plan

      deck, steps = asyncio.run(record_plan(planned))
      result = rehearse(deck, steps)
    else:
      from .opentrons_scene import CLEARANCE, record_plan, start_volumes, tallest

      deck, steps = asyncio.run(record_plan(planned))
      result = rehearse(deck, steps, traverse_z=tallest(planned) + CLEARANCE, start_volumes=start_volumes(planned))
  except RuntimeError as refused:  # PyLabRobot's own tracking would not take a command
    return [Problem("rehearsal", f"the run stops: {refused}")]
  problems: List[Problem] = []
  hit: Dict[str, int] = {}
  for collision in result.collisions:
    hit[collision.resource] = hit.get(collision.resource, 0) + 1
  for resource, count in hit.items():
    problems.append(Problem("rehearsal", f"a tip or channel hits {resource} ({count} times)"))
  groups: Dict[Tuple[str, str, bool], list] = {}
  for issue in result.liquid_failures:
    labware = issue.resource.rpartition("_well_")[0] or issue.resource
    groups.setdefault((issue.kind, labware, issue.mixing), []).append(issue)
  # A recorded step carries the number of the pipetting command it came from, and that command the
  # step of the file it was planned for: so a problem can name the step to change.
  from .protocol import LOWEST_DRAW, WASTE, Transfer

  pipetting = [c for c in getattr(planned, "commands", None) or planned.actions if c.kind in _PIPETTING]
  written = checked.protocol.steps

  def steps_of(issues: list) -> List[int]:
    try:
      return sorted({pipetting[steps[issue.step].command - 1].step for issue in issues})
    except (IndexError, AttributeError):  # a plan that does not line up is not worth a wrong step number
      return []

  for (kind, labware, mixing), issues in groups.items():
    wells = sorted({issue.resource.rpartition("_well_")[2] for issue in issues})
    stood = " (while it stands on the magnet)" if labware.startswith("onmagnet_") else ""
    labware = labware[len("onmagnet_"):] if stood else labware
    at = [n for n in steps_of(issues) if 0 <= n < len(written)]
    named = ("at " + ", ".join(f"steps[{n}]" for n in at[:4]) + (" and more" if len(at) > 4 else "") + ", ") if at else ""
    where = named + f"in {labware}/{wells[0]}" + (f" and {len(wells) - 1} more wells" if len(wells) > 1 else "") + stood
    thrown = bool(at) and all(isinstance(written[n], Transfer) and written[n].destination == [WASTE] for n in at)
    gap = max(issue.gap for issue in issues)
    stops = max(issue.height for issue in issues) or planned.pipetting_height  # where the tip was for these draws
    if kind == "air":
      cover = _volume_to_cover(deck.get_resource(issues[0].resource), stops)
      needs = f". That well needs about {cover:g} uL left in it for a tip to stay under the surface" if cover else ""
      reach = f"stops up to {gap:g} mm above the liquid" if gap > 0 else "only just touches the liquid"
      lower = (
        f". A draw that is thrown away can go lower instead: give that step draw_from with a height under the "
        f"liquid, such as {max(LOWEST_DRAW, round((stops - gap) / 2, 1)):g} mm, and no less than {LOWEST_DRAW:g} mm"
        if thrown and stops - gap > LOWEST_DRAW * 2
        else ""
      )
      problems.append(
        Problem(
          "rehearsal",
          f"{where} the tip {reach} and draws air. A tip stops "
          f"{stops:g} mm above the floor of a well, so the liquid there is too shallow to reach{needs}{lower}",
        )
      )
    elif kind == "short" and mixing:
      cover = _volume_to_cover(deck.get_resource(issues[0].resource), stops)
      short = max(issue.short for issue in issues)
      problems.append(
        Problem(
          "rehearsal",
          f"{where} a mix draws the liquid below the tip, so up to {short:g} uL of each stroke is air. "
          f"A tip stops {stops:g} mm above the floor of a well. Mix a smaller volume there"
          + (f": leave about {cover:g} uL in the well while the tip is drawing" if cover else ""),
        )
      )
    elif kind == "short":
      cover = _volume_to_cover(deck.get_resource(issues[0].resource), stops)
      short = max(issue.short for issue in issues)
      needs = f" That well needs about {cover:g} uL left in it after the draw." if cover else ""
      lower = (
        f" A transfer that has to take nearly all of a well can draw lower: give it draw_from with a height, "
        f"such as {max(LOWEST_DRAW, round(stops / 2, 1)):g} mm, and no less than {LOWEST_DRAW:g} mm."
        if stops > LOWEST_DRAW * 2
        else ""
      )
      problems.append(
        Problem(
          "rehearsal",
          f"{where} a draw takes the liquid below the tip, so up to {short:g} uL of what it moves on is air. "
          f"A tip stops {stops:g} mm above the floor of a well and cannot reach what is under it.{needs}{lower}",
        )
      )
    else:
      problems.append(Problem("rehearsal", f"{where} the tip is {gap:g} mm above the rim of the well"))
  return problems


_PIPETTING = ("pick_up", "aspirate", "dispense", "discard", "drop")  # the commands a recording backend numbers


MAX_SOURCE = 60_000  # characters; a whole kit manual is more than a model needs and reads worse


class SourceError(ValueError):
  """The text to draft from could not be read."""


def pages_from(spec: str, count: int) -> List[int]:
  """Page numbers, counted from 1, named by a spec such as "3-5,8"."""
  wanted: List[int] = []
  for part in spec.split(","):
    match = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", part)
    if match is None:
      raise SourceError(f"cannot read pages {spec!r}; write them like 3-5,8")
    first, last = int(match.group(1)), int(match.group(2) or match.group(1))
    if not 1 <= first <= last <= count:
      raise SourceError(f"pages {part.strip()} are not in a document of {count} pages")
    wanted += [n for n in range(first, last + 1) if n not in wanted]
  return wanted


def read_source(path: Path, pages: Optional[str] = None) -> str:
  """The text of a notes file or of a PDF, ready to draft from.

  A PDF needs the `pypdf` package (`pip install steadyhand[pdf]`). Its text is taken as the file
  stores it: tables come out as runs of words, and a scanned page has no text at all. Give
  `pages` to send only the pages with the protocol on them.
  """
  path = Path(path)
  if path.suffix.lower() != ".pdf":
    if pages:
      raise SourceError("--pages only applies to a PDF")
    return path.read_text(encoding="utf-8")
  try:
    from pypdf import PdfReader
  except ImportError as error:
    raise SourceError("reading a PDF needs the pypdf package: pip install steadyhand[pdf]") from error
  try:
    reader = PdfReader(str(path))
    numbers = pages_from(pages, len(reader.pages)) if pages else list(range(1, len(reader.pages) + 1))
    texts = [(n, (reader.pages[n - 1].extract_text() or "").strip()) for n in numbers]
  except SourceError:
    raise
  except Exception as error:  # pypdf raises many kinds of error on a damaged file
    raise SourceError(f"cannot read {path.name} as a PDF: {error}") from error
  empty = [n for n, text in texts if not text]
  if len(empty) == len(texts):
    raise SourceError(f"{path.name} has no text on {'those pages' if pages else 'any page'}; a scanned PDF needs OCR first")
  text = "\n\n".join(f"[page {n}]\n{text}" for n, text in texts if text)
  if len(text) > MAX_SOURCE:
    raise SourceError(
      f"{path.name} gives {len(text):,} characters from {len(texts)} pages, more than the {MAX_SOURCE:,} steadyhand sends; "
      "name the pages with the protocol on them, for example --pages 4-6"
    )
  return text


def describe_samples(path: Path, rows: int = 4) -> str:
  """What a model needs to know about a samples file: its name, its columns and its first rows.

  The model is shown a few rows so it can tell which column is which and in what unit; the
  protocol it writes names the file, and steadyhand reads the numbers from the file itself.
  """
  with Path(path).open(newline="", encoding="utf-8") as handle:
    table = list(csv.reader(handle))
  header, body = (table[0], table[1:]) if table else ([], [])
  lines = [
    f"A samples file is offered with this text. Its name is {Path(path).name}, it has {len(body)} rows, "
    f"and its columns are: {', '.join(header)}.",
    "Its first rows:",
    *[", ".join(row) for row in [header] + body[:rows]],
  ]
  return "\n".join(lines)


def messages_for(source: str, samples: Optional[Path] = None, robot: str = "", decided: str = "") -> List[Message]:
  """The conversation a model is sent first: the guide and the text, with any samples file described.

  `decided` is what the person settled themselves (how many samples, which protocol, what to skip).
  """
  offered = "\n" + describe_samples(samples) + "\n" if samples is not None else ""
  if decided.strip():
    offered += "\nTHE PERSON ADDS\n" + decided.strip() + "\n"
  return [
    {"role": "system", "content": guide_for(robot) + "\nLABWARE\n" + labware_catalogue(robot) + "\n"},
    {"role": "user", "content": "Write the steadyhand protocol file for this:\n\n" + source.strip() + "\n" + offered},
  ]


def draft(
  source: str,
  model: Model,
  *,
  base: Optional[Path] = None,
  samples: Optional[Path] = None,
  max_rounds: int = 3,
  robot: str = "",
  rehearse: bool = False,
  decided: str = "",
) -> Draft:
  """Ask `model` to write a protocol for `source`, sending problems back until it checks out.

  Args:
    source: the plain text to turn into a protocol.
    model: a function from a list of messages to the model's reply.
    base: folder to resolve a samples file against, if the protocol names one. Defaults to the
      folder `samples` is in.
    samples: a CSV of per-sample concentrations to offer the model, for `normalize` steps.
    max_rounds: how many times the model may be asked before giving up.
    robot: the robot to draft for. It decides which labware the model is offered; left empty,
      the Hamilton STARlet's.
    rehearse: also plan and rehearse each file that passes the check, and send what stops it back
      to the model like any other problem. The first message to the model is the same either way.
    decided: what the person settled themselves, in their words; the model is told it outranks
      the guide's defaults for what a text leaves open.
  """
  if base is None and samples is not None:
    base = Path(samples).parent
  messages = messages_for(source, samples, robot, decided)
  text, checked, problems = "", None, [Problem("draft", "the model was never asked")]
  history: List[List[Problem]] = []
  previous = ""
  for round_number in range(1, max_rounds + 1):
    reply = model(messages)
    text = extract_yaml(reply)
    checked, problems = _problems_of(text, base, robot)
    rehearsed = False
    if not problems and rehearse:
      problems = rehearsal_problems(checked, robot)
      rehearsed = True
    messages.append({"role": "assistant", "content": reply})
    history.append(list(problems))
    if not problems:
      return Draft(text, checked, [], round_number, messages, history, rehearsed=rehearsed)
    if text.strip() == previous.strip() or any(for_a_person(problem) for problem in problems):
      # The same file again is the model's way of saying the problem is in the text, not the file.
      # A file stopped only by what it says it needs is that from the first round.
      return Draft(text, checked, problems, round_number, messages, history, left_for_a_person=True)
    previous = text
    messages.append({"role": "user", "content": feedback(problems)})
  return Draft(text, checked, problems, max_rounds, messages, history)


def for_a_person(problem: Any) -> bool:
  """A problem no rewrite of the file can settle: what the protocol needs is not here."""
  return getattr(problem, "where", "") == "needs" or "steadyhand has no magnet for" in str(problem)


_REHEARSAL_HINT = (
  "\nA rehearsal problem is about the robot, not the file's form. Liquid too shallow to reach is fixed "
  "by starting with more of a liquid whose amount the text leaves open, or by labware with narrower wells; "
  "say which in `notes`. Where a problem offers a lower draw for liquid that is thrown away, that is the fix, "
  "even over cells: change that one step and say so in `notes`. An amount the text gives only as enough for some number of uses, with no volume, "
  "or as how much to make or have ready, is left open: you may supply more of it."
)


def feedback(problems: Sequence[Problem]) -> str:
  """What the model is told when the file it wrote does not hold up."""
  listed = "\n".join(f"- {problem}" for problem in problems)
  return (
    "That file has these problems:\n" + listed + "\n\nWrite the whole file again with them fixed. "
    "If a problem can only be fixed by changing something the text states, or by something only a "
    "person can supply, send the same file again instead. Reply with the YAML only."
    + (_REHEARSAL_HINT if any(problem.where == "rehearsal" for problem in problems) else "")
  )


# ---------------------------------------------------------------- ready-made models


class ModelError(RuntimeError):
  """The model could not be reached or gave nothing usable."""


def command_model(command: str, *, timeout: float = 300.0) -> Model:
  """A model that is a shell command: the conversation goes in on stdin, the reply comes out on stdout.

  Works with any command-line tool that answers a prompt, for example a local model runner.
  """

  def ask(messages: List[Message]) -> str:
    prompt = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in messages)
    # On Windows, keep backslashes in paths and let .cmd and .bat launchers be found by name.
    argv = shlex.split(command, posix=os.name != "nt")
    if os.name == "nt":
      argv = [part.strip('"') for part in argv]
    argv[0] = shutil.which(argv[0]) or argv[0]
    try:
      done = subprocess.run(
        argv, input=prompt, capture_output=True, text=True, timeout=timeout, check=False, encoding="utf-8"
      )
    except (OSError, subprocess.TimeoutExpired) as error:
      raise ModelError(f"could not run {command!r}: {error}") from error
    if done.returncode != 0:
      # Some tools print their error on stdout, so fall back to it when stderr is empty.
      said = done.stderr.strip() or done.stdout.strip() or "it printed nothing"
      raise ModelError(f"{command!r} exited with status {done.returncode}: {said[:300]}")
    return done.stdout

  return ask


def _post(url: str, headers: Dict[str, str], body: dict, timeout: float) -> dict:
  request = urllib.request.Request(
    url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers}, method="POST"
  )
  try:
    with urllib.request.urlopen(request, timeout=timeout) as response:
      return json.loads(response.read().decode())
  except urllib.error.HTTPError as error:
    detail = error.read().decode(errors="replace")[:300]
    raise ModelError(f"{url} answered {error.code}: {detail}") from error
  except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
    raise ModelError(f"could not reach {url}: {error}") from error


def anthropic_model(
  name: str,
  *,
  api_key: Optional[str] = None,
  base_url: str = "https://api.anthropic.com",
  max_tokens: int = 8000,
  timeout: float = 300.0,
) -> Model:
  """A model served by the Anthropic Messages API. The key comes from ANTHROPIC_API_KEY if not given."""
  key = api_key or os.environ.get("ANTHROPIC_API_KEY")
  if not key:
    raise ModelError("set ANTHROPIC_API_KEY to use an Anthropic model")

  def ask(messages: List[Message]) -> str:
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    turns = [m for m in messages if m["role"] != "system"]
    reply = _post(
      base_url.rstrip("/") + "/v1/messages",
      {"x-api-key": key, "anthropic-version": "2023-06-01"},
      {"model": name, "max_tokens": max_tokens, "system": system, "messages": turns},
      timeout,
    )
    try:
      return "".join(block["text"] for block in reply["content"] if block.get("type") == "text")
    except (KeyError, TypeError) as error:
      raise ModelError(f"unexpected reply from the Anthropic API: {str(reply)[:300]}") from error

  return ask


def openai_model(
  name: str,
  *,
  api_key: Optional[str] = None,
  base_url: Optional[str] = None,
  timeout: float = 300.0,
) -> Model:
  """A model behind any OpenAI-compatible chat API, including local servers.

  The key comes from OPENAI_API_KEY and the address from OPENAI_BASE_URL when not given.
  """
  key = api_key or os.environ.get("OPENAI_API_KEY", "")
  url = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")

  def ask(messages: List[Message]) -> str:
    headers = {"authorization": f"Bearer {key}"} if key else {}
    reply = _post(url + "/chat/completions", headers, {"model": name, "messages": messages}, timeout)
    try:
      return reply["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
      raise ModelError(f"unexpected reply from {url}: {str(reply)[:300]}") from error

  return ask
