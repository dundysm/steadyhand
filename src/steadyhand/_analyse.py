"""Run Opentrons' analysis, and keep the heights it leaves out for protocols written for API 2.13 or older.

  python _analyse.py MARKER analyze --json-output OUT PROTOCOL ...

This file is run by the Python that has Opentrons' software, which need not have steadyhand, so it
imports nothing from here. What follows MARKER goes to `python -m opentrons.cli` as it stands.

Before API 2.14 a protocol does not run on Opentrons' protocol engine. Its commands are turned into
the engine's afterwards, and on the way every draw, delivery and blow-out is written down as made at
the top of its well, wherever the tip really was. The real place is in the message being turned, so
it is put back here. A move into a well becomes a "custom" command that names no place; the place is
added to it as `steadyhandMoveTo`. MARKER is written once this is set up: without it, the heights in
an old protocol's analysis are not to be believed.
"""

import runpy
import sys


def _keep_heights():
  from opentrons.protocol_engine import types as engine
  from opentrons.protocol_runner.legacy_command_mapper import LegacyCommandMapper as Mapper
  from opentrons.types import DeckSlotName, Location, MountType

  def offset(location):
    """From the top of the well to where the tip was sent; None when it was sent to no well."""
    if not isinstance(location, Location) or not location.labware.is_well:
      return None
    top = location.labware.as_well().top().point
    return {axis: float(getattr(location.point, axis) - getattr(top, axis)) for axis in "xyz"}

  def corrected(build, kind):
    def wrapped(self, command, *args, **kwargs):
      made = build(self, command, *args, **kwargs)
      found = offset(command["payload"].get("location"))
      params = made[1].params
      if found is not None and getattr(params, "wellName", None) is not None:
        params.wellLocation = kind(origin=engine.WellOrigin.TOP, offset=engine.WellOffset(**found))
      return made

    return wrapped

  Mapper._build_liquid_handling = corrected(Mapper._build_liquid_handling, engine.LiquidHandlingWellLocation)
  Mapper._build_blow_out = corrected(Mapper._build_blow_out, engine.WellLocation)
  first = Mapper._build_initial_command

  def initial(self, command, *args, **kwargs):
    made = first(self, command, *args, **kwargs)
    if command["name"] != "command.MOVE_TO":
      return made
    location = command["payload"].get("location")
    found = offset(location)
    to = {"pipetteId": self._pipette_id_by_mount[MountType(command["payload"]["instrument"].mount)]}
    if found is not None:
      well = location.labware.as_well()
      slot = DeckSlotName(location.labware.first_parent())
      module = self._module_id_by_slot.get(slot)
      to.update(
        labwareId=self._labware_id_by_slot[slot] if module is None else self._labware_id_by_module_id[module],
        wellName=well.well_name, wellLocation={"origin": "top", "offset": found},
      )  # fmt: skip
    made[1].params.steadyhandMoveTo = to
    return made

  Mapper._build_initial_command = initial


if __name__ == "__main__":
  marker = sys.argv.pop(1)
  sys.path.pop(0)  # this file's folder: its neighbours are not to be found in place of anything
  try:
    _keep_heights()
  except (ImportError, AttributeError) as error:  # a release laid out some other way
    print(f"heights of older protocols are not kept: {error}", file=sys.stderr)
  else:
    open(marker, "w").close()
  runpy.run_module("opentrons.cli", run_name="__main__", alter_sys=True)
