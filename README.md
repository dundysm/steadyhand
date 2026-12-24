<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img src="docs/logo-light.svg" alt="steadyhand" width="360">
  </picture>
</p>

<p align="center">
  <b>Turn a written lab protocol into a robot program, and rehearse it before it touches a real bench.</b>
</p>

<p align="center">
  <a href="https://github.com/dundysm/steadyhand/actions/workflows/tests.yml"><img src="https://github.com/dundysm/steadyhand/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <a href="https://pypi.org/project/steadyhand/"><img src="https://img.shields.io/pypi/v/steadyhand?color=2f8fe0" alt="PyPI"></a>
  <a href="https://pypi.org/project/steadyhand/"><img src="https://img.shields.io/pypi/pyversions/steadyhand?color=2f8fe0" alt="Python versions"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-2f8fe0" alt="License: Apache-2.0"></a>
  <img src="https://img.shields.io/badge/status-pre--alpha-e08a00" alt="Status: pre-alpha">
</p>

<p align="center">
  <img src="docs/rehearsal.gif" alt="An 8-channel head draws buffer from a reservoir and fills a 96-well plate column by column on a Hamilton STARlet deck, in the physics scene the rehearsal runs in" width="820">
</p>

Lab robots move small amounts of liquid between plates by following a script, and they do exactly
what the script says. If it asks a well for more than the well holds, the robot draws air and
nothing warns you: the plate looks normal and the result is wrong. steadyhand runs the script on a
virtual copy of the robot first. It keeps count of what every well holds, replays every move in a
[MuJoCo](https://mujoco.org) physics scene built from the same deck, and says what would go wrong,
on a laptop, before any liquid is used.

There are two ways in:

- **You already have an Opentrons protocol.** `steadyhand rehearse my_protocol.py` checks it as it
  is. [Start here](#already-have-an-opentrons-protocol).
- **You are starting from notes or a kit manual.** Write what you want done in a short protocol file
  that names no robot, or have a language model draft that file. steadyhand checks that the liquid
  adds up, plans the run for the robot you pick, rehearses it, and writes the program that does
  exactly what was rehearsed.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pipeline-dark.svg">
    <img src="docs/pipeline-light.svg" alt="notes, then a protocol file, checked, planned, rehearsed, and the robot program" width="900">
  </picture>
</p>

> [!WARNING]
> **Pre-alpha.** The whole path runs for pipetting protocols on a Hamilton STARlet, an Opentrons
> Flex and an Opentrons OT-2, but nothing has been compared with a real robot yet. It is not a
> tool to trust with a real run. See [what it does not do yet](docs/limits.md).

| | Hamilton STARlet | Opentrons Flex | Opentrons OT-2 |
| --- | --- | --- | --- |
| Program it writes | [PyLabRobot](https://github.com/PyLabRobot/pylabrobot) script | Opentrons Python protocol | Opentrons Python protocol |
| Physics replay of every move | yes | yes | yes |
| The maker's own simulator | | yes | yes, a release that still takes OT-2 files |
| Magnet for bead cleanups | magnetic plate adapter | Magnetic Block | Magnetic Module |
| Planted mistakes stopped | [24 of 26](docs/faults.md) | [18 of 21](docs/faults-opentrons-flex.md) | [18 of 21](docs/faults-opentrons-ot2.md) |

## Try it

```bash
pip install steadyhand
steadyhand demo
```

`demo` rehearses a small protocol that ships inside the package. To run the examples in this
repository:

```bash
git clone https://github.com/dundysm/steadyhand && cd steadyhand
pip install -e .
steadyhand rehearse examples/serial_dilution.yaml
```

<p align="center">
  <img src="docs/terminal.svg" alt="steadyhand rehearse prints three verdicts: check PASS with what each liquid uses, plan OK with the deck layout and tips, and rehearsal PASS with 1088 steps, no collisions and no tips out of the liquid" width="820">
</p>

`steadyhand-out/` then holds `protocol.py` (the PyLabRobot script), `replay.html` (the run played
back, below), `scene.xml` (open it with `python -m mujoco.viewer --mjcf steadyhand-out/scene.xml`),
a report as text and JSON, and two pictures when the machine can render offscreen. Every command exits with status 1 when
something is wrong, so it can gate a script or a CI job.

## Already have an Opentrons protocol?

```bash
pip install "steadyhand[opentrons]"
steadyhand rehearse my_protocol.py
```

Use Python 3.12 for this. Opentrons' current software does not load on 3.10 or 3.11, and on 3.13 pip
has to compile the numpy it needs, which takes minutes and a C compiler.

For OT-2 protocols, run this once as well. Current Opentrons releases take Flex protocols only, so it
puts the one that still takes the OT-2 in an environment of its own:

```bash
steadyhand setup-ot2
```

Any Python protocol for a Flex or an OT-2, whoever wrote it. Opentrons' own analysis turns it into
the commands the robot would be sent; steadyhand follows the liquid through them and replays
them in the physics scene. It finds what that analysis lets through: a well asked for more than
it holds, a well filled past its rim, a tip that draws air, a volume below what the pipette
moves. For wells with no liquid declared it says how much each has to be loaded with. See
[docs/opentrons-import.md](docs/opentrons-import.md), and try it on
[a protocol with three such mistakes](examples/opentrons/three_mistakes.py).

Run on all 833 protocols in Opentrons' public library, it has findings in 298. Of 24 such protocols
read against the source, 13 had a problem worth fixing, such as 24 mL drawn from a trough well that
holds 22 mL, so read a finding before you act on it. The runs are in
[evals/RESULTS.md](evals/RESULTS.md) and the 24 readings in [evals/library/read.md](evals/library/read.md).

## Help wanted

Everything here is simulation so far, and the drafts have only been read by the project. Three
things would change that, and each takes under an hour:

| If you | You can | |
| --- | --- | --- |
| have an Opentrons Flex, an OT-2 or a Hamilton STARlet | run the water-and-dye bench test and say what the robot did | [docs/bench-test.md](docs/bench-test.md) |
| have run colorimetric or luminescent plate kits | read one drafted protocol against its manual, five questions | [docs/read-a-draft.md](docs/read-a-draft.md) |
| have a protocol you want automated | post it, and get back a rehearsed program with what could not be done | [protocol request](https://github.com/dundysm/steadyhand/issues/new?template=protocol_request.yml) |

## The protocol file

The protocol in the run above is this file:

```yaml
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
```

It says what to do and nothing about how a robot does it. Every amount carries a unit, unknown
fields are errors, and every problem is reported at once with its place in the file. The format
is a draft: see [docs/protocol-format.md](docs/protocol-format.md).

## Draft it from your notes

```bash
steadyhand draft notes.txt --robot opentrons-flex -o protocol.yaml --decide "24 samples, in triplicate"
```

`draft` is the only place a language model is used. The model writes the protocol file; steadyhand
then checks, plans and rehearses that file exactly as if you had written it, and sends whatever
stops it back to the model, up to three times. The file lists what your text left open and the
model decided under `chose`, and `--decide` settles any of it up front. More in
[docs/drafting.md](docs/drafting.md).

## What it stops, measured

A dry run that passes says little unless you know what it would have failed on.

| Measured | Result |
| --- | --- |
| Known mistakes planted in a working protocol, and stopped | 24 of 26 on the Hamilton, 18 of 21 on the Flex and on the OT-2 |
| Drafts from manufacturers' kit manuals that stand as rehearsed programs with no hand edits | 232 of 267, from 108 manuals in eighteen sets |
| Opentrons' public library, all 833 protocols, rehearsed as they are | 472 clean, 298 with findings, 27 followed in part, 36 that Opentrons' analysis rejects |
| Protocols with findings read against the source | 13 of 24 had a problem worth fixing |
| Automated tests | 270 |
| Runs compared with a real robot | none yet |

`steadyhand faults` runs the first row yourself; the tables are in [docs/faults.md](docs/faults.md)
and a test pins them, so a change in either direction shows. What gets through is named there
too: a tip carried down a dilution series, and a plate on the deck that is not the plate in the
plan. The drafting numbers, with every manual, every caveat and what the agents found unclear,
are in [evals/RESULTS.md](evals/RESULTS.md). The sets are small and were read by the project
itself, not by someone who runs these kits.

## Read more

| | |
| --- | --- |
| [The commands](docs/commands.md) | `check`, `plan`, `rehearse`, `emit`, `faults`: what each catches and decides, how to change the plan, and the replay page |
| [The protocol file](docs/protocol-format.md) | Every field: transfers, dilutions, mixes, waits, pauses, the magnet, `needs`, `chose` |
| [Robots](docs/robots.md) | What differs on the Flex and the OT-2, and what Opentrons' simulator adds |
| [Drafting from text](docs/drafting.md) | Using your own model, what the model is told, and how a draft is fed back |
| [Rehearsing a PyLabRobot script you already have](docs/pylabrobot.md) | The recording backend, and how the scene is built |
| [Rehearsing an Opentrons protocol you already have](docs/opentrons-import.md) | Any Flex or OT-2 Python protocol: what is found, what is assumed, what is not followed yet |
| [What it does not do yet](docs/limits.md) | Read this before relying on anything here |
| [A first run on a real robot](docs/bench-test.md) | The water-and-dye bench test, what to watch and how to report it |
| [Read a draft against its manual](docs/read-a-draft.md) | For someone who has run a kit: four drafts and five questions |
| [Measurements](evals/RESULTS.md) | Every drafting run, newest first |

<p align="center">
  <img src="docs/replay.png" alt="The replay page: the deck from above, a cross-section through the wells, and the command where eight tips stop on the wall of a plate" width="820">
</p>
<p align="center"><sub>Every rehearsal writes a single <code>replay.html</code> that plays the run back and opens at whatever stopped it.</sub></p>

## Development

```bash
pip install -e ".[dev]"
pytest
```

Earlier commits and notes call this project drybench; it was renamed at 0.14.0.

## License

Apache-2.0. See [LICENSE](LICENSE).
