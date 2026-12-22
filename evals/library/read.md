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
