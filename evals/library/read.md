# 24 findings read against the source

Drawn at random (seed 20261222) from the 288 protocols with findings outside the pilot, in the run of
all 833 on commit a7d5e85. One reading each, by the assistant that wrote the checks, and not checked by
anyone else. `sci-omegabiotek-extraction` was first put down as on purpose. That was a mistake: the pause
that empties its waste is in the source, but the run never reaches it.

| Protocol | What the source shows | Verdict |
|---|---|---|
| `0eaeb5` | 26 uL to 12 columns from one PCR column of 200 uL | real |
| `sci-macherey-nagel-nucleomag` | offset is 0.8 of the well's width, not of half of it: the tip goes 4.3 mm into the wall | real |
| `macherey-nagel-nucleomag-rna` | 24 mL drawn from a 22 mL trough well | real |
| `user-upload_ZooMS_Protocol` | 250 uL and more into a 200 uL well | real |
| `1ccd23-station-B` | the tally that asks for the waste to be emptied counts one channel of the eight, so it never asks; 197 mL goes into 195 mL | real |
| `7805de-part-2` | 72 uL of beads onto 40 uL in a 100 uL well | real |
| `0f4405` | 200 uL of ethanol into a 150 uL well | real |
| `1f96ca` | 15.4 mL of ethanol from a 15 mL well; its line on the magnet plate's start volume is wrong | real |
| `6a93a2` | 200 uL of ethanol into a 100 uL well, reported as a start volume | real |
| `3bc25d` | 200 uL of ethanol into a 100 uL well, reported as a start volume | real |
| `26c304` | draws 820 uL with the tip at 12 mm and 1,000 uL left, so it runs dry; reported as an overflow | real |
| `1ef67e` | 13 uL with a P1000; its line on 570 mL is wrong, as a pause has that tube replaced | real |
| `06da40` | 101 to 103 uL in a 100 uL well | true, minor |
| `979d28-normalization` | 0.93 uL with a pipette specified from 1 uL | true, minor |
| `3b3f1c` | 80 uL with a P1000, 125 times; the floor it touches is on purpose, `bottom(-2)` | true, minor |
| `omega-biotek-xpress` | 1.25 uL with a P300, the remainder of a draw to waste | true, minor |
| `2aee74-48-3` | 5 uL with a P300, extra taken before 46 uL draws | true, minor |
| `0fdc01` | `bottom(-2)` throughout | on purpose |
| `1d6d1b` | pins pressed on blotting paper | on purpose |
| `35269b` | delivers from 10.6 mm above the rim | on purpose |
| `11bb6a-part-8` | last draws from an emptied well, to clear it | on purpose |
| `sci-omegabiotek-extraction` | the same tally, so 197 mL goes into 195 mL; the deliveries into the corners of the well are on purpose | real |
| `macherey-nagel-nucleomag-size-select` | the small draws are air near the rim, and a rinse | false alarm |
| `0f3b60` | says 131.7 uL in a 100 uL well; it is about 100, as the liquid removed before was not counted | false alarm |

# The 14 that partial tip pick-up opened

Every protocol that 0.46.0 followed only in part and 0.48.0 follows to the end with findings, on commit
0688250. Not a random sample. Again one reading each, by the assistant that wrote the checks.

| Protocol | What the source shows | Verdict |
|---|---|---|
| `2df9f8` | one tip of eight in a tube rack: the empty channels go 2.2 mm below its top, on every sample | real |
| `3607d5-4` | the same at the pool tube, 5.9 mm; its other line is 205 uL in a 200 uL well | real |
| `058124` | every dilution scheme is sent to the same columns of the plate, one on top of the other; reported as an overflow | real |
| `2cc59d` | 270 and 300 uL into 200 uL wells, and washes of 260 uL | real |
| `295c73` | 180 uL of ethanol into 100 uL wells; its lines on collisions and on start volumes are wrong | real |
| `5b16ef-pt2` | 200 uL of ethanol onto 126 uL in a 200 uL well, as the beads' supernatant is never taken off; empty channels come down on the rack in front | real |
| `1f96ca-part-2` | 15.4 mL of ethanol and more from a 15 mL well; its lines on collisions are wrong | real |
| `059126` | twelve times 5 uL into a 50 uL well | real |
| `quintara_onsite_nanopore_pooling` | 220 and then 130 uL into a 300 uL well | real |
| `6d901d-2` | 1, 3 and 7 uL with a P300, in the example it comes with | real |
| `69486f` | 0.7 uL with a pipette specified from 1 uL | true, minor |
| `gsdx` | declares 1 uL in wells it draws 30 uL from; the declaration is only shown in the app. The tip beside the tube is an offset set on purpose | true, minor |
| `30450c-part-2` | says 550 uL in a 320 uL well. The rack it parks one tip in is empty, and the replay took eight from it; and a pause asks for a new sample plate each time | false alarm |
| `standard-biotools-da-192` | 150 uL into wells its labware file gives 8 uL; the file has one capacity for every well | false alarm |

Three faults of the replay came out of it, none fixed yet:

- A rack that tips are parked in is taken to be empty only at the places used, not as a whole.
- An empty channel over other labware is judged at deck height also when the plate it works in stands on a
  module, which lifts it clear.
- The allowance for the frame of a tip rack is too small for a rack of 20 uL filter tips.

The last two made 2 of the 5 protocols with an empty channel in a collision wrong on that point (`295c73`, `1f96ca-part-2`).
