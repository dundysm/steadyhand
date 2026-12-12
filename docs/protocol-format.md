[steadyhand](../README.md) · [Commands](commands.md) · [Protocol file](protocol-format.md) · [Robots](robots.md) · [Drafting](drafting.md) · [PyLabRobot](pylabrobot.md) · [Opentrons protocols](opentrons-import.md) · [Limits](limits.md) · [Measurements](../evals/RESULTS.md)

# The steadyhand protocol file (draft 0.1)

A protocol file says **what** to do: which labware, where the liquids start, and the steps.
It says nothing about **how** a robot does it. Deck positions, tip types and channels are chosen
by the planner (`steadyhand plan FILE`), and a plan file can override the tips, the deck layout and the pipetting
height: see [Change what `plan` decided](commands.md#change-what-plan-decided).

The file is YAML so that a person can read it, a language model can write it, and everything
after it can be exact. `steadyhand check FILE` reads it and follows the liquid through every move.

This is a draft. Nothing here is frozen.

## Five rules

1. **Every amount carries a unit.** `100 uL`, `20 mL`, `5 min`, `10 ng/uL`. A bare number is an error.
2. **Unknown fields are errors.** A misspelt field is reported, never ignored.
3. **Every problem is reported at once**, each with its place in the file, such as `steps[2].transfer.volume`.
4. **Steps state intent.** `serial_dilution` and `normalize` expand into plain transfers and
   mixes by fixed rules. `steadyhand check FILE --moves` shows the expansion.
5. **The same file always gives the same moves.** Nothing in reading or expanding is random.

## Sections

| Section | Required | Holds |
| --- | --- | --- |
| `steadyhand` | yes | The format version, `0.1` |
| `name` | yes | A title |
| `description` | no | Free text |
| `notes` | no | A list of sentences: what was left out of the source text, or could not be written the way it has it |
| `chose` | no | A list of sentences: what the source text left open and whoever wrote the file decided |
| `robot` | no | The robot to plan for: `hamilton-starlet`, `opentrons-flex` or `opentrons-ot2`. Left out, the command line decides |
| `labware` | yes | A name for each piece of labware and its definition: a PyLabRobot name, e.g. `plate: {type: Cor_96_wellplate_360ul_Fb}` or `tubes: {type: alpaqua_12_tuberack_5mL_eppis}`, or an Opentrons load name for a plate or reservoir, e.g. `corning_96_wellplate_360ul_flat` |
| `liquids` | no | Where each liquid starts and how much is in each well, e.g. `buffer: {in: reservoir/A1, volume: 20 mL}` |
| `samples` | no | A CSV of per-sample values: `file`, `labware`, the `well` column, the `concentration` column and its `unit` |
| `limits` | no | `min_volume`, the smallest volume a move may have. Default `1 uL` |
| `steps` | yes | The steps, in order |

Wells are written `labware/well`. A range is `plate/A1:H1`, from its top-left well to its
bottom-right well, read down each column and then across, as PyLabRobot does.

A tube rack is named like a plate, and each holder in it is a well: `tubes/A1`. steadyhand puts
a straight-walled tube in every empty holder, as wide as the holder and as deep as the rack
leaves room for; a rack whose definition name states a volume, such as
`alpaqua_12_tuberack_5mL_eppis`, has its tubes capped at that volume. The tubes are named in
`liquids` and in steps exactly as wells are.

Wherever wells are asked for, a list of wells and ranges will do, taken in the order written:
`[plate_1/A1:D6, plate_2/A1:D2]`. That covers wells that are not one rectangle and wells on
several plates, so a wash of three plates is one step and not three. No well may be named twice
in one list. The one exception is the `start` of a `serial_dilution`, which is one range.

## Steps

| Step | Fields | Expands to |
| --- | --- | --- |
| `transfer` | `from`, `to`, `volume`; optional `tips`, `mix_after`, `draw_from` | One source to many wells, many to one, or pairs of equal count. With `to: waste`, `volume: all` takes whatever each well holds when the step comes, and passes over a well that holds nothing as long as another well of the step holds some |
| `mix` | `wells`, `volume`, `times` | One mix per well |
| `serial_dilution` | `start`, `steps`, `direction`, `volume`; optional `mix`, `discard`, `tips` | For each start well, a chain of transfers in that direction, then a discard |
| `normalize` | `from`, `to`, `diluent`, `target`, `final_volume`; optional `mix` | Diluent first, then each sample, with volumes worked out from the samples table |
| `wait` | `duration` | A timed wait; the plate stays where it is |
| `pause` | one sentence | The run stops for a person to do that by hand, and goes on when they say |
| `magnet` | `plate`, `state` | The magnet under that plate goes on or off |

A `magnet` step is written `- magnet: {plate: beads, state: on}` (or `off`). One plate in a run can
have a magnet. What that means on the deck is the robot's business:

- **Opentrons OT-2.** The plate stands on a Magnetic Module GEN2 for the whole run and the step
  raises or lowers its magnets. The plate has to be one Opentrons gives a magnet height for.
- **Opentrons Flex.** A Magnetic Block takes a slot of its own. At each step the run stops and the
  Opentrons app asks a person to carry the plate onto the block or back to its slot. With
  `--gripper` on `plan`, `rehearse` and `emit`, the Flex Gripper carries it instead; Opentrons'
  simulator checks those moves are allowed, and the gripper's own path is not rehearsed. The
  plate has to be one Opentrons says how to stand on the block.
- **Hamilton STARlet.** A magnet adapter (`alpaqua_96_plateadapter_magnum_flx`) takes a site on the
  plate carrier. At each step the script stops and asks a person to carry the plate over or back.
  A plate that would stand higher there than the channels travel, as every deep-well plate does, is
  refused at plan.

In the rehearsal a carried plate is in both of its places, so a tip sent to either meets it, and
what its wells hold goes with it at each move. The labware list `draft` shows a model marks the
plates that can stand on that robot's magnet.

A file can also carry `needs`, a list of sentences naming what the protocol cannot work without
and steadyhand cannot provide or check: a magnet under the plate, a filter plate drained by a
centrifuge, glass labware. `check` refuses a file that has any, and says which. It is there so that
a draft of a bead cleanup is refused for its real reason rather than rehearsed as if the beads
would stay put.

A `pause` is written `- pause: Spin the plate 1 min at 1000 g and put it back.` The sentence is
shown to the person at the robot (200 characters at most). steadyhand takes the wells to hold
afterwards what they held before, and the plate to be back in its place: a hand step that fills or
empties wells cannot be written this way.

`tips` is `fresh` (the default: a new tip for every transfer) or `reuse` (one tip per source well).

`draw_from` says where in the liquid a transfer's tip draws:

- `bottom` (the default) stops it 1 mm above the floor of the well.
- `surface` keeps it 1 mm under where the liquid stands when the draw is over, and never lower than
  `bottom` would: for taking liquid off cells, a pellet or anything settled. The planner works the
  height out from the volume in the well, so it needs a well whose inside shape is known (any
  flat-bottom well; on an Opentrons robot nearly every well) and refuses the plan where it is not.
- A height, such as `0.5 mm`, puts the tip that far above the floor: lower than usual to take nearly
  all of a small volume, higher to stay off what has settled. Nothing under 0.2 mm is accepted;
  closer than that a tip can seal against the floor of the well.

Every liquid under `liquids` must be touched by at least one step (drawn from, added to or mixed);
one that is not is reported as a problem.

A transfer's `to` may be the word `waste` in place of wells: the liquid is thrown away. Waste is not
labware and is not declared; the planner adds a reservoir for it.
`mix` and `mix_after` are `{times: 3, volume: 80 uL}`. `direction` is `right`, `left`, `down` or `up`.

## What `check` catches today

- A well asked for more liquid than it holds at that point in the protocol.
- A well filled past the capacity PyLabRobot gives for that labware.
- A move below `limits.min_volume`.
- A sample too dilute to reach the `normalize` target, or so concentrated that its volume is too small to pipette.
- A serial dilution that runs off the plate.
- Labware, wells, units and fields that do not exist.

## Examples

- [`examples/serial_dilution.yaml`](../examples/serial_dilution.yaml): two steps become 184 transfers and 88 mixes.
- [`examples/normalization.yaml`](../examples/normalization.yaml): one step, with volumes from a CSV.

## Not in 0.1

- Steps for other instruments: `seal`, `spin`, `incubate` at a temperature, `read`, `move`.
- Labware chosen by requirement ("any 96-well plate that holds 200 uL") in place of an exact definition.
- Labware that is not a plate, a reservoir or a tube rack. Opentrons load names for tube racks
  are not accepted yet; a tube rack has to be a PyLabRobot definition.
- Dead volume, the liquid a well cannot give up.

## Open questions

1. Should `normalize` and `serial_dilution` stay built in, or should the format offer a general
   way to define such steps?
2. Is YAML the right surface, or should the same model also be writable as a small Python API?
3. Should an export to an existing format such as Autoprotocol be a goal, so other tools can read steadyhand protocols?
