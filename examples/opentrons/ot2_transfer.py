"""A small OT-2 protocol with nothing wrong in it, to try an installation on.

    steadyhand setup-ot2                                 # once
    steadyhand rehearse examples/opentrons/ot2_transfer.py
"""

from opentrons import protocol_api

metadata = {"protocolName": "Fill one column", "apiLevel": "2.13"}


def run(protocol: protocol_api.ProtocolContext):
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", 1)
    plate = protocol.load_labware("corning_96_wellplate_360ul_flat", 2, "assay plate")
    trough = protocol.load_labware("nest_12_reservoir_15ml", 3, "reagents")
    pipette = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tips])
    pipette.transfer(100, trough["A1"], plate.columns()[0])
