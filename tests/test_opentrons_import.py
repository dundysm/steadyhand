"""Rehearsing an Opentrons protocol that already exists, from Opentrons' own analysis of it."""

import asyncio
import json
import os
from pathlib import Path

import pytest

from steadyhand import opentrons_import as oi
from steadyhand import opentrons_robots as ot
from steadyhand.protocol import check, load

pytestmark = pytest.mark.skipif(ot._definitions() is None, reason="Opentrons' software is not installed")

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def simulator_here() -> bool:
  """Whether Opentrons' own software loads here; on Python 3.10 one of its dependencies refuses."""
  try:
    from opentrons import simulate  # noqa: F401
  except Exception:
    return False
  return True


needs_analysis = pytest.mark.skipif(not simulator_here(), reason="Opentrons' analysis does not load here")
PLATE, TROUGH, TIPS, BIG = "corning_96_wellplate_360ul_flat", "nest_12_reservoir_15ml", "opentrons_96_tiprack_300ul", "corning_384_wellplate_112ul_flat"


def newest(load_name):
  folder = ot._definitions() / load_name
  return max(int(p.stem) for p in folder.glob("*.json") if p.stem.isdigit())


def labware(identity, load_name, slot, shown=None):
  version = newest(load_name)
  return {
    "commandType": "loadLabware",
    "params": {"location": {"slotName": slot}, "loadName": load_name, "namespace": "opentrons", "version": version, "displayName": shown},
    "result": {"labwareId": identity, "definitionUri": f"opentrons/{load_name}/{version}"},
  }


def pipette(name="p300_single_gen2", mount="left", identity="pip"):
  return {"commandType": "loadPipette", "params": {"pipetteName": name, "mount": mount}, "result": {"pipetteId": identity}}


def at(kind, lab, well, volume=None, origin="bottom", z=1.0, tool="pip"):
  params = {"pipetteId": tool, "labwareId": lab, "wellName": well, "wellLocation": {"origin": origin, "offset": {"x": 0, "y": 0, "z": z}}}
  if volume is not None:
    params["volume"] = volume
  return {"commandType": kind, "params": params, "result": {}}


def here(kind, volume=None, tool="pip", **more):
  params = {"pipetteId": tool, **more}
  if volume is not None:
    params["volume"] = volume
  return {"commandType": kind, "params": params, "result": {}}


def liquid(lab, volumes):
  return {"commandType": "loadLiquid", "params": {"liquidId": "l", "labwareId": lab, "volumeByWell": volumes}, "result": {}}


def analysis(*commands, robot="OT-2 Standard"):
  deck = [labware("tips", TIPS, "4"), labware("plate", PLATE, "1", "assay plate"), labware("trough", TROUGH, "2", "reagents")]
  return {"robotType": robot, "metadata": {"protocolName": "by hand"}, "config": {"apiVersion": [2, 19]}, "errors": [], "commands": [*deck, pipette(), *commands]}


def rehearsed(doc):
  imported = oi.read(doc)
  return imported, asyncio.run(oi.rehearse_imported(imported))


def test_air_gaps_are_air_and_what_goes_in_the_trash_is_a_removal():
  imported, result = rehearsed(analysis(
    liquid("trough", {"A1": 5000.0}),
    at("pickUpTip", "tips", "A1", origin="top", z=0.0),
    at("aspirate", "trough", "A1", 100.0),
    at("aspirate", "trough", "A1", 20.0, origin="top", z=5.0),  # an air gap, as older API levels write it
    at("dispense", "plate", "A1", 120.0),                       # the air leaves first: 100 uL of liquid
    at("aspirate", "plate", "A1", 50.0),
    here("airGapInPlace", 10.0),
    here("moveToAddressableArea", addressableAreaName="fixedTrash"),
    here("dispenseInPlace", 60.0),
    here("blowOutInPlace"),
    here("dropTipInPlace"),
  ))  # fmt: skip
  moved = [(a.kind, a.labware, a.volume) for a in imported.acts if a.kind in ("aspirate", "dispense")]
  assert moved == [("aspirate", "reagents", 100.0), ("dispense", "assay_plate", 100.0), ("aspirate", "assay_plate", 50.0), ("dispense", "waste", 50.0)]
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert any("air gaps: 1 draw" in note for note in imported.notes) and any("waste reservoir" in note for note in imported.notes)
  assert abs(result.volumes["assay_plate_well_A1"] - 50.0) < 1e-6 and abs(result.volumes["reagents_well_A1"] - 4900.0) < 1e-6
  assert not imported.assumed  # everything it drew from was declared or filled by the run


def test_a_well_asked_for_more_than_it_holds_one_filled_past_its_rim_and_a_volume_too_small_are_all_said():
  draws = [step for _ in range(4) for step in (at("aspirate", "trough", "A2", 100.0), at("dispense", "plate", "A1", 100.0))]
  imported, result = rehearsed(analysis(
    liquid("trough", {"A1": 150.0}),
    at("pickUpTip", "tips", "A1", origin="top", z=0.0),
    at("aspirate", "trough", "A1", 100.0), at("dispense", "plate", "B1", 100.0),
    at("aspirate", "trough", "A1", 100.0), at("dispense", "plate", "B2", 100.0),  # 50 uL is left
    *draws,                                                                       # 400 uL into a 360 uL well
    at("aspirate", "plate", "A1", 5.0), at("dispense", "plate", "C1", 5.0),       # under what a P300 moves
    here("dropTipInPlace"),
  ))  # fmt: skip
  text = "\n".join(imported.problems)
  assert len(imported.problems) == 3 and not imported.ok
  assert "draws 100 uL from reagents/A1, which holds 50.0 uL then" in text
  assert "fills assay_plate/A1 to 400.0 uL, and the well holds 360 uL" in text
  assert "draws 5 uL with the p300_single_gen2, 1 time; that pipette is specified for no less than 20 uL" in text
  # Nothing was declared for A2: it is given what the four draws take and what must stand under the tip.
  assert list(imported.assumed) == [("reagents", "A2")] and imported.assumed[("reagents", "A2")] > 400.0
  assert "wells drawn from with no liquid declared: 1" in imported.report()
  assert not result.ok and any(i.kind == "air" and i.resource == "reagents_well_A1" for i in result.liquid_failures)


def test_eight_channels_reach_a_column_one_trough_well_or_every_other_row_of_a_384_well_plate():
  body = lambda name: json.loads((ot._definitions() / name / f"{newest(name)}.json").read_text())  # noqa: E731
  eight = oi.Nozzles(tuple(range(8)))
  reached = lambda name, well, use=eight.active, nozzles=eight: oi._wells_reached(body(name), well, use, nozzles)  # noqa: E731
  middle = (0.0,) * 8
  assert reached(PLATE, "A3") == (tuple(f"{row}3" for row in "ABCDEFGH"), middle)
  assert reached(TROUGH, "A2") == (("A2",) * 8, (31.5, 22.5, 13.5, 4.5, -4.5, -13.5, -22.5, -31.5))
  assert reached(BIG, "B5") == (tuple(f"{row}5" for row in "BDFHJLNP"), middle)
  assert reached("corning_24_wellplate_3.4ml_flat", "A1") is None
  assert reached(PLATE, "C3", (0,), oi.Nozzles((0,))) == (("C3",), (0.0,))
  # with a tip on some: the back channel goes to the well that is named, unless a layout names another
  assert reached(PLATE, "H3") is None and reached(PLATE, "H3", (0,)) == (("H3",), (0.0,))
  assert reached(TROUGH, "A2", (0, 1)) == (("A2", "A2"), (31.5, 22.5))
  front = oi.Nozzles((5, 6, 7), 7)
  assert reached(PLATE, "D1", (5, 6, 7), front) == (("B1", "C1", "D1"), (0.0, 0.0, 0.0))
  assert reached(TROUGH, "A2", (5, 6, 7), front) == (("A2",) * 3, (9.0, 0.0, -9.0))
  # rows that are neither 9 nor 4.5 mm apart are found by where the channels come down
  turned = {"ordering": [[f"{row}1" for row in "ABCDEFGHIJKL"]], "parameters": {}, "wells": {f"{row}1": {"x": 30.0, "y": 137.0 - 9 * n, "shape": "circular", "diameter": 6.0} for n, row in enumerate("ABCDEFGHIJKL")}}
  assert oi._wells_reached(turned, "B1", eight.active, eight) == (tuple(f"{row}1" for row in "BCDEFGHI"), middle)
  doc = analysis(at("pickUpTip", "tips", "A1", origin="top", z=0.0), at("aspirate", "trough", "A1", 50.0), at("dispense", "plate", "A2", 50.0), here("dropTipInPlace"))
  doc["commands"][3] = pipette("p300_multi_gen2")
  imported, result = rehearsed(doc)
  assert imported.pipettes == {"left": ("p300_multi_gen2", 8)} and imported.ok and result.ok, (imported.report(), result.report())
  assert len(result.steps) == 32  # four actions, eight channels each
  assert all(abs(result.volumes[f"assay_plate_well_{row}2"] - 50.0) < 1e-6 for row in "ABCDEFGH")


def multi(*commands):
  doc = analysis(*commands)
  doc["commands"][3] = pipette("p300_multi_gen2")
  return doc


def tip(well, lab="tips", tool="pip"):
  return at("pickUpTip", lab, well, origin="top", z=0.0, tool=tool)


def one_tip(well, into):
  return (tip(well), at("aspirate", "trough", "A1", 50.0), at("dispense", "plate", into, 50.0), here("dropTipInPlace"))


def test_tips_taken_from_the_front_of_a_rack_one_at_a_time_go_to_the_wells_that_are_named():
  start = liquid("trough", {"A1": 5000.0})
  imported, result = rehearsed(multi(start, *one_tip("H1", "A1"), *one_tip("G1", "H2"), *one_tip("E1", "C3")))
  assert imported.ok and result.ok, (imported.report(), result.report())
  picked = [(a.wells, a.channels) for a in imported.acts if a.kind == "pick_up"]
  assert picked == [(("H1",), (0,)), (("G1",), (0,)), (("E1", "F1"), (0, 1))]  # E1 with F1 still in front of it is two
  got = {name: volume for name, volume in result.volumes.items() if name.startswith("assay_plate") and volume > 0}
  assert got == {f"assay_plate_well_{well}": 50.0 for well in ("A1", "H2", "C3", "D3")}
  assert any("1 tip 2 times, 2 tips 1 time" in note for note in imported.notes), imported.notes


def test_an_empty_channel_is_carried_along_and_what_it_runs_into_is_found():
  # Slot 1 is in front of the rack in slot 4: seven empty channels go down over it with the tip taken at H1.
  tall = labware("tall", "nest_1_reservoir_195ml", "1", "tall")
  doc = multi(liquid("trough", {"A1": 5000.0}), *one_tip("H1", "A1"))
  doc["commands"][1] = labware("plate", PLATE, "5", "assay plate")
  doc["commands"].insert(1, tall)
  tall_body = json.loads((ot._definitions() / "nest_1_reservoir_195ml" / f"{newest('nest_1_reservoir_195ml')}.json").read_text())
  tall_body["dimensions"]["zDimension"] = 90.0
  tall_body["wells"]["A1"]["depth"] = 85.0
  tall["result"]["definition"] = tall_body
  doc["commands"][4] = pipette("p300_multi_gen2")
  imported, result = rehearsed(doc)
  assert imported.ok, imported.report()
  assert result.collisions and {(c.kind, c.part, c.resource) for c in result.collisions} == {("pick_up_tip", "empty channel", "tall")}
  assert all(c.channel > 0 for c in result.collisions) and "the empty channel runs into tall" in result.report()


def test_empty_channels_over_the_tips_of_the_rack_in_front_would_take_them():
  second = labware("second", TIPS, "1", "second rack")
  doc = multi(liquid("trough", {"A1": 5000.0}), *one_tip("H1", "A1"))
  doc["commands"][1] = labware("plate", PLATE, "5", "assay plate")
  doc["commands"].insert(4, second)
  imported, _ = rehearsed(doc)
  assert not imported.ok and any("come down on tips still in second_rack" in p for p in imported.problems), imported.report()


def test_a_rack_that_tips_are_parked_in_starts_empty_and_tips_put_past_the_end_of_one_stop_the_run():
  def beside_the_second_rack(*commands):
    doc = multi(liquid("trough", {"A1": 5000.0}), *commands)
    doc["commands"][1] = labware("plate", PLATE, "5", "assay plate")
    doc["commands"].insert(4, labware("second", TIPS, "1", "second rack"))
    return oi.read(doc)

  parked = beside_the_second_rack(*one_tip("H1", "A1"), tip("G1"), at("dropTip", "second", "A1"))
  assert parked.ok, parked.report()  # the same move is a problem when the rack in front is full
  over = beside_the_second_rack(tip("A1"), at("dropTip", "second", "C1"))
  assert "puts 8 tips back at second_rack/C1, where they do not fit" in over.stopped


def test_a_column_the_other_pipette_took_a_tip_from_is_a_problem_and_one_with_no_first_tip_stops_the_run():
  start = (pipette("p300_single_gen2", "right", "one"), liquid("trough", {"A1": 5000.0}))
  imported, _ = rehearsed(multi(*start, tip("C1", tool="one"), here("dropTipInPlace", tool="one"), *one_tip("A1", "A1")))
  assert any("the other pipette has taken C1" in p for p in imported.problems), imported.report()
  imported, _ = rehearsed(multi(*start, *one_tip("A1", "A1"), *one_tip("A1", "A2")))
  assert "tip" in imported.stopped


def test_a_nozzle_layout_sends_the_nozzle_it_names_to_the_well():
  def layout(**params):
    return here("configureNozzleLayout", configurationParams=params)

  doc = multi(
    liquid("trough", {"A1": 5000.0}), layout(style="SINGLE", primaryNozzle="H1"), *one_tip("A1", "C5"),
    layout(style="QUADRANT", primaryNozzle="H1", frontRightNozzle="H1", backLeftNozzle="F1"), *one_tip("D1", "C6"),
    layout(style="ALL"), *one_tip("A2", "A7"),
  )  # fmt: skip
  doc["commands"][1] = labware("plate", PLATE, "5", "assay plate")  # nothing stands behind it, where the empty channels go
  imported, result = rehearsed(doc)
  picked = [(a.wells, a.channels) for a in imported.acts if a.kind == "pick_up"]
  assert picked == [(("A1",), (7,)), (("B1", "C1", "D1"), (5, 6, 7)), (tuple(f"{r}2" for r in "ABCDEFGH"), tuple(range(8)))]
  assert imported.ok and result.ok, (imported.report(), result.report())
  got = {name[17:] for name, volume in result.volumes.items() if name.startswith("assay_plate") and volume > 0}
  assert got == {"C5", "A6", "B6", "C6", *(f"{row}7" for row in "ABCDEFGH")}


def test_what_the_replay_does_not_follow_stops_it_by_name_and_the_run_is_not_called_clean():
  move = {"commandType": "moveLabware", "params": {"labwareId": "plate", "newLocation": {"slotName": "3"}, "strategy": "manualMoveWithPause"}, "result": {}}
  imported, result = rehearsed(analysis(
    at("pickUpTip", "tips", "A1", origin="top", z=0.0), at("aspirate", "trough", "A1", 50.0), at("dispense", "plate", "A1", 50.0),
    move, at("aspirate", "plate", "A1", 50.0), at("dispense", "plate", "A2", 50.0), here("dropTipInPlace"),
  ))  # fmt: skip
  assert not imported.ok and "moveLabware, which the replay does not follow yet" in imported.stopped
  assert imported.followed == 7 and imported.commands == 11 and "followed 7 of 11 commands" in imported.report()
  assert [a.kind for a in imported.acts] == ["pick_up", "aspirate", "dispense"]  # what came before it is still rehearsed
  assert result.ok and len(result.steps) == 3

  ninety_six = analysis(at("pickUpTip", "tips", "A1", origin="top", z=0.0))
  ninety_six["commands"][3] = pipette("p1000_96")
  assert "96-channel" in oi.read(ninety_six).stopped


def moved(step, **offset):
  """The same command with its place in the well shifted, or counted from the liquid."""
  where = step["params"]["wellLocation"]
  where["offset"].update({k: v for k, v in offset.items() if k in "xyz"})
  where.update({k: v for k, v in offset.items() if k not in "xyz"})
  return step


FILL = (at("aspirate", "trough", "A1", 100.0), at("dispense", "plate", "A1", 100.0))


@pytest.mark.parametrize("name, steps, part", [
  ("a delivery 3 mm under the floor", (FILL[0], at("dispense", "plate", "A1", 100.0, z=-3.0)), "floor"),
  ("a draw 1 mm under the floor, the height once taken for the liquid's surface",
   (*FILL, at("aspirate", "plate", "A1", 50.0, z=-1.0), at("dispense", "plate", "A2", 50.0)), "floor"),
  ("a delivery 4.5 mm off the middle", (FILL[0], moved(at("dispense", "plate", "A1", 100.0), x=4.5)), "wall"),
  ("a move with nothing drawn, 2 mm under the floor", (*FILL, at("moveToWell", "plate", "A1", z=-2.0)), "floor"),
  ("a touch deeper than the well", (*FILL, at("touchTip", "plate", "A1", origin="top", z=-13.0)), "floor"),
], ids=lambda value: value if isinstance(value, str) and " " in value else "")  # fmt: skip
def test_a_tip_sent_into_the_floor_or_the_wall_of_a_well_is_a_collision(name, steps, part):
  imported, result = rehearsed(analysis(
    liquid("trough", {"A1": 5000.0}), at("pickUpTip", "tips", "A1", origin="top", z=0.0), *steps, here("dropTipInPlace"),
  ))  # fmt: skip
  assert imported.ok, imported.report()
  assert any(c.resource == "assay_plate" and part in c.geom and c.part == "tip" for c in result.collisions), result.report()


def test_a_tip_off_the_middle_on_the_floor_or_passing_through_a_well_without_touching_it_is_no_collision():
  imported, result = rehearsed(analysis(
    liquid("trough", {"A1": 5000.0}), at("pickUpTip", "tips", "A1", origin="top", z=0.0), FILL[0],
    moved(at("dispense", "plate", "A1", 100.0), x=1.5, y=-1.5), at("moveToWell", "plate", "A1", z=2.0),
    at("touchTip", "plate", "A1", origin="top", z=-1.0), at("aspirate", "plate", "A1", 50.0, z=0.0),
    at("dispense", "plate", "A2", 50.0), here("dropTipInPlace"),
  ))  # fmt: skip
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert [s.kind for s in result.steps].count("move_to") == 2


def test_a_height_counted_from_the_liquid_is_kept_and_a_tip_that_follows_the_liquid_is_followed():
  def draw(z):
    return moved(at("aspirate", "trough", "A1", 100.0, origin="meniscus", z=z), volumeOffset="operationVolume")

  def run(step):
    return rehearsed(analysis(
      liquid("trough", {"A1": 5000.0}), at("pickUpTip", "tips", "A1", origin="top", z=0.0),
      step, at("dispense", "plate", "A1", 100.0), here("dropTipInPlace"),
    ))  # fmt: skip

  imported, result = run(draw(-1.0))
  assert imported.ok and result.ok, result.report()
  assert any(i.kind == "air" for i in run(draw(5.0))[1].liquid_failures)  # 5 mm above it

  tracking = draw(-1.0)
  tracking["commandType"] = "aspirateWhileTracking"
  end = tracking["params"].pop("wellLocation")
  tracking["params"].update(trackToLocation=end, trackFromLocation={**end, "volumeOffset": 0.0})
  followed, tracked = run(tracking)
  assert followed.ok and tracked.ok, (followed.report(), tracked.report())
  assert abs(tracked.volumes["reagents_well_A1"] - 4900.0) < 1e-6 and abs(tracked.volumes["assay_plate_well_A1"] - 100.0) < 1e-6


@pytest.mark.parametrize("kind", ["flexStacker/retrieve", "robot/moveTo", "unsafe/placeLabware", "pressureDispense"])
def test_a_command_that_moves_things_unseen_stops_the_replay_and_is_not_counted_among_the_modules(kind):
  imported = oi.read(analysis(at("pickUpTip", "tips", "A1", origin="top", z=0.0), here(kind, 50.0), *FILL))
  assert kind in imported.stopped and not imported.ok
  assert [a.kind for a in imported.acts] == ["pick_up"]


def test_labware_loaded_after_the_replay_stopped_is_not_put_on_top_of_what_stood_there():
  move = {"commandType": "moveLabware", "params": {"labwareId": "plate"}, "result": {}}
  imported, result = rehearsed(analysis(
    at("pickUpTip", "tips", "A1", origin="top", z=0.0), *FILL, move, labware("later", TROUGH, "1", "later"),
  ))  # fmt: skip
  assert "later" not in imported.labware and not result.collisions


PICK = at("pickUpTip", "tips", "A1", origin="top", z=0.0)


def test_an_older_analysis_with_no_real_heights_in_it_is_stopped_and_not_called_clean():
  doc = analysis(liquid("trough", {"A1": 5000.0}), PICK, *FILL)
  doc["config"]["apiVersion"] = [2, 13]
  imported = oi.read(doc)
  assert not imported.ok and "does not say how high the tips were" in imported.stopped and ".py" in imported.stopped
  assert oi.read({**doc, oi.KEPT: True}).ok  # made here, with the heights put back


def test_the_trash_an_older_ot2_protocol_never_loads_is_the_trash():
  imported, result = rehearsed(analysis(
    liquid("trough", {"A1": 5000.0}), PICK, FILL[0], at("dispense", "fixedTrash", "A1", 100.0), at("dropTip", "fixedTrash", "A1"),
  ))  # fmt: skip
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert [a.labware for a in imported.acts if a.kind == "dispense"] == ["waste"]


def test_a_used_rack_is_full_again_after_a_pause_for_a_person_and_not_without_one():
  pause = {"commandType": "waitForResume", "params": {}, "result": {}}
  start = (liquid("trough", {"A1": 5000.0}), PICK, *FILL, here("dropTipInPlace"))
  again = (PICK, *FILL, here("dropTipInPlace"))
  imported, result = rehearsed(analysis(*start, pause, *again))
  assert imported.ok and result.ok and any("full rack" in note for note in imported.notes), imported.report()
  imported, _ = rehearsed(analysis(*start, *again))
  assert not imported.ok and "tip" in imported.stopped


def test_taking_off_more_than_a_well_holds_is_fine_on_the_way_to_waste_and_nowhere_else():
  def run(target):
    return rehearsed(analysis(
      labware("bin", "nest_1_reservoir_195ml", "5", "Liquid Waste"), liquid("trough", {"A1": 5000.0}), PICK, *FILL,
      at("aspirate", "plate", "A1", 150.0, z=0.5), at("dispense", target, "A1", 150.0, origin="top", z=-2.0),
      at("aspirate", "trough", "A1", 100.0), at("dispense", "plate", "A1", 100.0), here("dropTipInPlace"),
    ))  # fmt: skip

  imported, result = run("bin")
  assert imported.ok and result.ok and not imported.assumed, (imported.report(), result.report())
  assert 100.0 < imported.final[("assay_plate", "A1")] < 130.0  # what stood under the tip, and the second 100 uL
  imported, _ = run("trough")
  assert imported.assumed[("assay_plate", "A1")] > 50.0  # kept liquid has to come from somewhere


def test_a_side_touch_and_a_drop_from_above_the_rim_are_noted_and_a_hard_push_or_a_great_height_still_fail():
  def run(x, z):
    return rehearsed(analysis(
      liquid("trough", {"A1": 5000.0}), PICK, FILL[0], at("dispense", "plate", "A1", 100.0, origin="top", z=z),
      moved(at("moveToWell", "plate", "A1", z=8.0), x=x), here("dropTipInPlace"),
    ))  # fmt: skip

  imported, result = run(3.0, 5.0)
  assert imported.ok and result.ok, result.report()
  assert any("touch the side" in note for note in imported.notes) and any("above the rim" in note for note in imported.notes)
  assert run(4.5, 5.0)[1].collisions and run(0.0, 15.0)[1].liquid_failures


def test_tips_parked_in_a_rack_put_on_the_deck_empty_are_not_a_mistake():
  imported, result = rehearsed(analysis(
    labware("parking", TIPS, "5", "empty rack for parking"), liquid("trough", {"A1": 5000.0}), PICK, *FILL,
    at("dropTip", "parking", "A1"), at("pickUpTip", "parking", "A1", origin="top", z=0.0), *FILL, here("dropTipInPlace"),
  ))  # fmt: skip
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert any("start empty: empty_rack_for_parking" in note for note in imported.notes)


def test_labware_swapped_into_a_slot_is_drawn_beside_the_deck_and_not_inside_what_stood_there():
  imported, result = rehearsed(analysis(
    liquid("trough", {"A1": 5000.0}), PICK, *FILL, labware("second", PLATE, "4", "second plate"),  # where the tips stand
    at("aspirate", "trough", "A1", 100.0), at("dispense", "second", "A1", 100.0), here("dropTipInPlace"),
  ))  # fmt: skip
  assert imported.labware["second_plate"].beside and not imported.labware["assay_plate"].beside
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert any("beside the deck" in note and "second_plate (slot 4)" in note for note in imported.notes)


def test_a_guess_at_what_stands_in_a_tapered_well_does_not_make_it_overflow():
  name = "nest_96_wellplate_100ul_pcr_full_skirt"
  steps = (PICK, at("aspirate", "pcr", "A1", 20.0, z=4.0), at("dispense", "pcr", "A2", 20.0))

  def run(filled, **changes):
    doc = analysis(labware("pcr", name, "5", "pcr"), *steps, at("aspirate", "trough", "A1", filled), at("dispense", "pcr", "A1", filled))
    body = json.loads((ot._definitions() / name / f"{newest(name)}.json").read_text())
    doc["commands"][4]["result"]["definition"] = {**body, "innerLabwareGeometry": {}, **changes}
    return rehearsed(doc)[0]

  assert run(90.0, namespace="somebody").ok  # straight walls would have 90 uL under the tip, and 180 in a 100 uL well
  assert "fills pcr/A1 to 210.0 uL" in "".join(run(210.0, namespace="somebody").problems)
  from steadyhand.opentrons_scene import newest_shapes

  body = json.loads((ot._definitions() / name / f"{newest(name)}.json").read_text())
  assert len(newest_shapes(name, {**body, "innerLabwareGeometry": {}})) == 96  # Opentrons' own, from its newest version
  assert not newest_shapes(name, {**body, "namespace": "somebody"})


@pytest.mark.parametrize("volume", [1.0, 10.0, 100.0])
def test_the_volume_worked_out_for_a_well_keeps_its_own_draws_under_the_liquid_however_small(volume):
  imported, result = rehearsed(analysis(
    PICK, at("aspirate", "trough", "A1", volume), at("dispense", "plate", "A1", volume), here("dropTipInPlace"),
  ))  # fmt: skip
  assert list(imported.assumed) == [("reagents", "A1")] and not result.liquid, (imported.report(), result.report())


def pause(message):
  return {"commandType": "waitForResume", "params": {"message": message}, "result": {}}


def carried(source, well, dest, to, volume):
  return [at("aspirate", source, well, volume), at("dispense", dest, to, volume)]


def small_draws(imported):
  return [p for p in imported.problems if "no less than" in p]


def test_a_small_draw_that_is_thrown_away_or_put_straight_back_is_noted_and_one_that_is_delivered_is_a_problem():
  start = liquid("trough", {"A1": 5000.0})
  imported, _ = rehearsed(analysis(
    start, PICK, at("aspirate", "trough", "A1", 5.0), at("dispense", "trough", "A1", 5.0),  # a rinse
    at("aspirate", "trough", "A1", 5.0), here("moveToAddressableArea", addressableAreaName="fixedTrash"),
    here("dispenseInPlace", 5.0), here("dropTipInPlace"),
  ))  # fmt: skip
  assert not small_draws(imported) and any("put straight back: 2." in note for note in imported.notes)
  imported, _ = rehearsed(analysis(start, PICK, *carried("trough", "A1", "plate", "A1", 5.0), here("dropTipInPlace")))
  assert len(small_draws(imported)) == 1
  # part of a draw put back is still a draw of that size delivered
  imported, _ = rehearsed(analysis(
    start, PICK, at("aspirate", "trough", "A1", 5.0), at("dispense", "trough", "A1", 2.0), at("dispense", "plate", "A1", 3.0), here("dropTipInPlace"),
  ))  # fmt: skip
  assert len(small_draws(imported)) == 1


def test_washes_thrown_into_a_plain_well_are_removals_and_samples_pooled_in_one_are_not():
  start = liquid("trough", {"A1": 5000.0})
  wash = [step for _ in range(3) for step in (*carried("trough", "A1", "plate", "A1", 200.0), *carried("plate", "A1", "trough", "A12", 220.0))]
  imported, result = rehearsed(analysis(start, PICK, *wash, *carried("trough", "A1", "plate", "A1", 200.0), here("dropTipInPlace")))
  assert imported.discards == {("reagents", "A12")}
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert ("assay_plate", "A1") not in imported.assumed and any("reagents/A12" in note for note in imported.notes)
  pool = [step for well in ("A1", "A2", "A3") for step in (*carried("trough", "A1", "plate", well, 100.0), *carried("plate", well, "trough", "A12", 220.0))]
  imported, result = rehearsed(analysis(start, PICK, *pool, here("dropTipInPlace")))
  assert not imported.discards and any(volume > 100.0 for volume in imported.assumed.values())  # 220 uL is not there unless it was put there


def test_a_pause_that_asks_for_a_refill_refills_the_well_it_names_and_no_other():
  use = [step for _ in range(45) for step in (at("aspirate", "trough", "A1", 200.0), here("moveToAddressableArea", addressableAreaName="fixedTrash"), here("dispenseInPlace", 200.0))]

  def run(message, *before):
    return rehearsed(analysis(*before, PICK, *use, pause(message), *use, here("dropTipInPlace")))

  full = liquid("trough", {"A1": 10000.0})
  imported, result = run("Please refill the buffer in A1 (slot 2)", full)
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert any("refill or empty" in note and "reagents/A1" in note for note in imported.notes)
  assert abs(result.volumes["reagents_well_A1"] - 1000.0) < 1e-6 and not result.not_rehearsed
  assert run("Please refill the buffer in A1 (slot 2)")[0].ok  # with none declared, it is filled to the same volume twice
  for other in ("Please refill the buffer in A2", "Please refill A1 in slot 5", "Centrifuge, and replace A1", "Check A1"):
    imported, result = run(other, full)
    assert not imported.ok and not any(a.kind == "fresh" and "A1" in a.wells for a in imported.acts), other


def test_a_waste_a_person_empties_starts_again_and_one_nobody_empties_overflows():
  waste = labware("bin", TROUGH, "5", "liquid waste")
  fill = [step for _ in range(50) for step in (at("aspirate", "trough", "A1", 200.0), at("dispense", "bin", "A1", 200.0))]

  def run(*between):
    return rehearsed(analysis(waste, liquid("trough", {"A1": 14000.0, "A2": 14000.0}), PICK, *fill, *between, *[{**s, "params": {**s["params"], "wellName": "A2"}} if s["commandType"] == "aspirate" else s for s in fill], here("dropTipInPlace")))

  assert run(pause("Please empty liquid waste before resuming."))[0].ok
  assert any("fills waste_2/A1" in p for p in run()[0].problems)
  assert any("fills waste_2/A1" in p for p in run(pause("Please empty tips from waste before resuming."))[0].problems)


def test_an_overflow_that_rests_on_a_start_volume_says_so():
  imported, _ = rehearsed(analysis(PICK, *[
    step for _ in range(2) for step in (at("aspirate", "trough", "A1", 150.0), at("dispense", "plate", "A1", 150.0))
  ], at("aspirate", "plate", "A1", 200.0, z=5.0), at("dispense", "plate", "A2", 200.0), here("dropTipInPlace")))  # fmt: skip
  assert any("fills assay_plate/A1" in p and "it must start with" in p for p in imported.problems), imported.problems


def test_modules_waits_and_labware_the_protocol_calls_waste_are_reported_for_what_they_are():
  doc = analysis(
    {"commandType": "loadModule", "params": {"model": "temperatureModuleV2", "location": {"slotName": "3"}}, "result": {"moduleId": "temp"}},
    {"commandType": "loadLabware", "params": {"location": {"moduleId": "temp"}, "loadName": PLATE, "namespace": "opentrons", "version": newest(PLATE), "displayName": "cold plate"}, "result": {"labwareId": "cold", "definitionUri": f"opentrons/{PLATE}/{newest(PLATE)}"}},
    labware("bin", "nest_1_reservoir_195ml", "5", "Liquid Waste"),
    {"commandType": "temperatureModule/setTargetTemperature", "params": {"moduleId": "temp", "celsius": 4}, "result": {}},
    {"commandType": "waitForDuration", "params": {"seconds": 60}, "result": {}},
    at("pickUpTip", "tips", "A1", origin="top", z=0.0),
    at("aspirate", "trough", "A1", 100.0), at("dispense", "cold", "A1", 100.0),
    at("aspirate", "cold", "A1", 100.0, z=0.5), at("dispense", "bin", "A1", 100.0, origin="top", z=0.0),
    here("dropTipInPlace"),
  )  # fmt: skip
  imported, result = rehearsed(doc)
  assert imported.labware["cold_plate"].on == "temperatureModuleV2" and imported.labware["cold_plate"].slot == "3"
  assert "waste_2" in imported.labware  # so a draw that ends there counts as a removal
  notes = "\n".join(imported.notes)
  assert "cold_plate on temperatureModuleV2" in notes and "1 temperatureModule commands" in notes and "1 waits and pauses" in notes
  assert imported.ok and result.ok, (imported.report(), result.report())


def test_a_saved_analysis_is_read_and_anything_else_is_refused(tmp_path):
  saved = tmp_path / "analysis.json"
  saved.write_text(json.dumps(analysis(at("pickUpTip", "tips", "A1", origin="top", z=0.0), here("dropTipInPlace"))))
  assert oi.load(saved).analysed_by == "a saved analysis"
  saved.write_text(json.dumps({"steps": []}))
  with pytest.raises(oi.ImportFailed, match="not an analysis"):
    oi.load(saved)


@needs_analysis
def test_steadyhands_own_flex_program_comes_back_through_opentrons_analysis_as_the_run_it_planned(tmp_path):
  from steadyhand import opentrons_scene

  checked = check(load(EXAMPLES / "bench_test.yaml"))
  planned = ot.plan(checked, ot.FLEX)
  own = asyncio.run(opentrons_scene.rehearse_plan(planned))
  script = tmp_path / "protocol.py"
  script.write_text(ot.emit(planned))
  imported = oi.load(script)
  result = asyncio.run(oi.rehearse_imported(imported))
  assert imported.ok and result.ok, (imported.report(), result.report())
  assert imported.profile is ot.FLEX and imported.analysed_by.startswith("opentrons ")
  assert len(result.steps) == len(own.steps) and not result.collisions
  assert len(imported.declared) == 2 and not imported.assumed
  for well, volume in checked.volumes.items():
    assert abs(result.volumes.get(f"{well.labware}_well_{well.well}", 0.0) - volume) < 1e-3, well


@needs_analysis
def test_the_example_with_three_mistakes_passes_opentrons_analysis_and_fails_here_for_all_three(tmp_path, capsys):
  from steadyhand.cli import main

  example = EXAMPLES / "opentrons" / "three_mistakes.py"
  doc, by = oi.analyse(example)
  assert doc["result"] == "ok" and not doc["errors"] and by.startswith("opentrons ")  # Opentrons has no objection
  assert main(["rehearse", str(example), "--out", str(tmp_path), "--no-render"]) == 1
  said = capsys.readouterr().out
  assert "problems: 3" in said and "steadyhand rehearsal: FAIL" in said
  for words in ("which holds 0.0 uL then", "to 400.0 uL, and the well holds 360 uL", "no less than 5 uL", "so it draws air"):
    assert words in said
  page = (Path(__file__).resolve().parent.parent / "docs" / "opentrons-import.md").read_text(encoding="utf-8")
  for line in said.splitlines():
    if line.startswith("    - ") and "possibly" not in line and "straight-walled" not in line:
      assert line.strip() in page, line  # the page shows what the command prints


@pytest.mark.skipif(not os.environ.get(ot.OT2_SIMULATOR), reason="no Opentrons release that takes OT-2 files is set up")
def test_a_hand_written_ot2_protocol_opentrons_accepts_has_its_three_mistakes_found(tmp_path, capsys):
  from steadyhand.cli import main

  script = tmp_path / "by_hand.py"
  script.write_text('''from opentrons import protocol_api

metadata = {"protocolName": "three mistakes", "apiLevel": "2.19"}


def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", 4)
    plate = protocol.load_labware("corning_96_wellplate_360ul_flat", 1, "assay plate")
    trough = protocol.load_labware("nest_12_reservoir_15ml", 2, "reagents")
    pipette = protocol.load_instrument("p300_single_gen2", "left", tip_racks=[tips])
    trough["A1"].load_liquid(protocol.define_liquid("buffer", "", "#4477aa"), 500)
    pipette.transfer(100, trough["A1"], [plate[w] for w in ("A1", "A2", "A3", "A4", "A5", "A6")], new_tip="once")
    pipette.pick_up_tip()
    for _ in range(4):
        pipette.aspirate(100, trough["A2"])
        pipette.dispense(100, plate["A1"])
    pipette.aspirate(5, plate["A1"])
    pipette.dispense(5, plate["B1"])
    pipette.drop_tip()
''')
  assert main(["rehearse", str(script), "--out", str(tmp_path / "out"), "--no-render"]) == 1
  said = capsys.readouterr().out
  assert "steadyhand import: FAIL  three mistakes  (Opentrons OT-2" in said and "Opentrons' analysis objects" not in said
  assert "problems: 3" in said and "which holds 0.0 uL then" in said and "to 400.0 uL" in said and "no less than 20 uL" in said
  report = json.loads((tmp_path / "out" / "report.json").read_text())
  assert report["import"]["assumed"] and not report["import"]["ok"]


@pytest.mark.skipif(not os.environ.get(ot.OT2_SIMULATOR), reason="no Opentrons release that takes OT-2 files is set up")
def test_a_protocol_for_an_older_api_is_followed_at_the_heights_it_was_written_with(tmp_path):
  script = tmp_path / "older.py"
  script.write_text('''from opentrons.types import Point

metadata = {"protocolName": "older", "apiLevel": "2.13"}


def run(ctx):
    tips = ctx.load_labware("opentrons_96_tiprack_300ul", 4)
    plate = ctx.load_labware("corning_96_wellplate_360ul_flat", 1, "assay plate")
    trough = ctx.load_labware("nest_12_reservoir_15ml", 2, "reagents")
    pipette = ctx.load_instrument("p300_single_gen2", "left", tip_racks=[tips])
    pipette.pick_up_tip()
    pipette.aspirate(100, trough["A1"].bottom(2))
    pipette.air_gap(20)
    pipette.dispense(120, plate["A1"].bottom(3).move(Point(x=1)))
    pipette.move_to(plate["A2"].bottom(-4))
    pipette.blow_out(ctx.fixed_trash["A1"])
    pipette.drop_tip()
''')
  imported = oi.load(script)
  result = asyncio.run(oi.rehearse_imported(imported))
  assert imported.ok, imported.report()
  acts = [(a.kind, a.volume, round(a.height, 3), round(a.x, 3)) for a in imported.acts if a.wells and a.kind != "pick_up"]
  assert acts == [("aspirate", 100.0, 2.0, 0.0), ("dispense", 100.0, 3.0, 1.0), ("visit", 0.0, -4.0, 0.0)]
  assert any(c.kind == "move_to" and "floor" in c.geom for c in result.collisions)
