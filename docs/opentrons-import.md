[steadyhand](../README.md) · [Commands](commands.md) · [Protocol file](protocol-format.md) · [Robots](robots.md) · [Drafting](drafting.md) · [PyLabRobot](pylabrobot.md) · [Opentrons protocols](opentrons-import.md) · [Limits](limits.md) · [Measurements](../evals/RESULTS.md)

# Rehearse an Opentrons protocol you already have

```bash
pip install "steadyhand[opentrons]"
steadyhand rehearse my_protocol.py
```

The file is any Python protocol for an Opentrons Flex or OT-2: one you wrote, one exported from
Protocol Designer, one a model wrote. steadyhand does not need to have planned it, and does not
change it.

## What happens

1. **Opentrons' software analyses the protocol.** This is the analysis its app runs when you
   import a file. It gives back every command the robot would be sent, the labware and pipettes
   the protocol loads, and any liquid it declares with `load_liquid`. If the analysis objects,
   that is reported and nothing else is claimed.
2. **The liquid is followed through every command.** What each well holds, what each tip draws
   and where it ends up.
3. **The commands are replayed in the physics scene**, on a deck built from the labware
   definitions the analysis names, with the tip at the height the protocol sends it to.

Opentrons' analysis answers "will the robot accept this file?". It does not track liquid unless
the protocol asks it to, so a protocol can pass it and still do the things below.

## What it finds that the analysis lets through

[examples/opentrons/three_mistakes.py](../examples/opentrons/three_mistakes.py) passes Opentrons'
analysis with no error. `steadyhand rehearse` says:

```
steadyhand import: FAIL  Three mistakes Opentrons' analysis lets through  (Opentrons Flex, API 2.19, analysed by opentrons 10.2.0)
  left  mount: p1000_single_flex
  slot C1  opentrons_flex_96_tiprack_200ul (opentrons_flex_96_tiprack_200ul)
  slot D1  assay_plate (corning_96_wellplate_360ul_flat)
  slot D2  reagents (nest_12_reservoir_15ml)
  commands: 34, of which 11 draws and 11 deliveries of liquid, 2 tip pick-ups
  liquid the protocol declares: 1 well
  wells drawn from with no liquid declared: 1. Each was given the least that keeps every draw under the liquid, 663 uL in all:
    reagents/A2: 663.0 uL
  problems: 3
    - draws 2 uL with the p1000_single_flex, 1 time; that pipette is specified for no less than 5 uL
    - command 18 draws 100 uL from reagents/A1, which holds 0.0 uL then
    - command 28 fills assay_plate/A1 to 400.0 uL, and the well holds 360 uL
steadyhand rehearsal: FAIL
  steps rehearsed: 26 (path 9.57 m, 2157 samples)
  collisions: 0
  tips out of the liquid or the well: 4
    - step 5 (aspirate, channel 0) in reagents_well_A1: the liquid falls 0.07 mm below the tip before the aspirate ends, so about 21.8 uL of what it delivers is air
    - step 7 (aspirate, channel 0) in reagents_well_A1: the tip stops 0.07 mm above the liquid, so it draws air; the same 2 more times in reagents
```

| Found | How |
| --- | --- |
| A well asked for more than it holds | Followed from what the protocol declares, command by command |
| A well filled past its capacity | The same, against the capacity in the labware definition |
| A draw with the tip above the liquid, or one the liquid falls away from | The replay, from the well's shape and the height the protocol sends the tip to |
| A volume below what the pipette is specified for | A table of the pipettes' lower limits. A draw that is thrown away or put straight back is noted, not failed |
| A tip sent below the floor of a well, into its wall or into anything else on the way | The replay, at the height and the sideways offset the protocol gives. A `move_to` into a well is replayed too, though nothing is drawn |

## Wells with no liquid declared

Most protocols do not say what their reagent wells start with. For every well that is drawn from
and has nothing declared, steadyhand works out the least it must hold for every draw to stay
under the liquid at the height the protocol draws from, and lists it. That number includes what
stands below the tip and cannot be reached, so it is the volume to load, not the volume used:
the 663 uL above is 400 uL of draws and what a 15 mL trough well holds below a tip 1 mm off its
floor.

A well the protocol does declare is held to what it declares.

## What the replay does with the rest

- **Air gaps** are air: a draw with the tip at or above the rim of a well, or over the trash,
  takes no liquid, and the air leaves first at the next dispense.
- **The trash.** Liquid dispensed or blown out into the trash goes to a waste reservoir that
  stands beside the deck in the replay. Labware the protocol itself names waste or trash is
  treated as waste too, so a draw that ends there is a removal and may empty a well. So is a well
  that is only ever delivered to, more than once, mostly from wells that are filled again later, as
  when washes are taken off into a plain trough. The report names it.
- **A pause that asks for a refill.** Where the message names the well, in labware of 24 wells or fewer
  that the run only takes from, the well holds its starting volume again after the pause. Where it asks for
  the waste to be emptied, the waste is empty. The report names both. Any other request, such as
  a new plate, is not acted on.
- **Older protocols.** For API 2.13 and before, Opentrons' analysis reports every draw and delivery at
  the top of its well, wherever the tip really goes. steadyhand runs that analysis itself and puts
  the real heights back. A saved analysis of such a protocol does not have them, so it is stopped at
  the first draw: rehearse the `.py`.
- **The inside of a well** is taken from the labware definition. Older versions of Opentrons' own
  labware do not give it, and are lent the shape of the newest version where depth and width agree.
  Where no shape is known, what stands under a tip in a tapered well is a guess: it goes into the
  volume to load, and a well is never said to overflow because of it. An overflow that rests on a start
  volume worked out here says so.
- **Labware swapped into a slot** where something else stood is drawn beside the deck, and what stands
  around it is not checked. The report names it.
- **Parked tips.** A rack that tips are put back into where none was taken is one that starts empty there.
- **Refilled racks.** Tips taken again from a used rack after a pause are taken as a rack a person has
  swapped, and the report says so. Without a pause it is a tip that is not there.
- **What is done on purpose** is noted, not failed: taking more off a well than it holds on the way to
  waste, a `move_to` that touches the side of a well by up to 1 mm, or a draw or delivery aimed to one side that does, and a delivery from up to 10 mm above the
  rim. In the middle of a well the side may be grazed by 0.25 mm, as a tip's width is nominal.
- **Eight channels** reach a column of an 8-row plate, every other row of a 384-well plate, or
  one trough well together. In other labware they reach whichever wells stand 9 mm apart under them.
- **Partial tip pick-up on an 8-channel pipette**, both ways it is written: a `configure_nozzle_layout`,
  and the older way of sending the back channel to the last rows of a rack. Tips come from the places
  that still have one, and only those channels draw and deliver. The report says how often it happened.
- **The empty channels** go along with the others and are checked for what they run into, as when the
  labware in the slot in front is too tall. One that comes down on a tip in the rack in front, which it
  would take too, is a problem. So is a full column from which the other pipette has taken a tip.
- **Custom labware.** Pass the definitions with `--labware`, a file or a folder, as many times
  as needed. They go to Opentrons' analysis and to the replay.
- **A saved analysis.** `steadyhand rehearse analysis.json` reads an analysis you already have,
  such as the output of `python -m opentrons.cli analyze --json-output`.
- **OT-2 protocols.** Current Opentrons releases analyse Flex protocols only. Run
  `steadyhand setup-ot2` once and OT-2 protocols are analysed by the release that still takes them;
  [docs/robots.md](robots.md) says where it goes and how to use your own.

## What it does not do yet

Said in the report, by name, every time:

- **Moving labware and the 96-channel pipette.** The replay follows the
  commands up to the first of these, says which command stopped it, and the run is not called
  clean.
- **Modules.** Labware on a heater-shaker, a temperature module, a thermocycler or an adapter is
  drawn at deck height. Module commands, waits and pauses are counted and passed over.
- **How high the frame of a tip rack is.** The definitions give a rack's height with its tips in. An empty
  channel over a rack is only said to hit it when it goes more than 1 mm lower than a channel taking a tip there.
- **Commands steadyhand does not know**, and those that move the arm directly (`robot/...`), stop the
  replay the same way.
- **Touch tip** is checked for depth only: the tip goes to that height in the middle of the well, not
  to the walls it is meant to touch.
- **Liquid probing, flow rates and delays** are not modelled.
- **Analysing a protocol runs its Python.** That is how Opentrons' analysis works, in the app
  too. Rehearse files you would be willing to import there.

The exit status is 1 when anything is found, when the analysis objects, or when the commands
could only be followed part of the way.
