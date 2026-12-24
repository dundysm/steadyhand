# Intake, measured

The tool was called drybench when every run below was made. The prompts a model sees now differ from
those runs only in that one word; no run has been repeated under the new name.

All runs are on 13 to 16 Nov 2026 with Claude models. The first nine sections and sections eleven to nineteen are the only tests on text the guide
was not tuned on. Of the rest, the latest is the one that counts: the guide and the checks changed
between runs.

## Other people's protocols: all 833 in Opentrons' library

The rest of the same library (commit 2f447c9), run on 22 Dec 2026 the same way as the pilot below. The
793 protocols outside the pilot had no part in the rules when they were first run.

| 793 outside the pilot | first run (5849249) | after fixes (a7d5e85) | 0.46.0 (1f22200) | partial pick-up (0688250) |
|---|---|---|---|---|
| Clean | 364 | 412 | 426 | 444 |
| Findings | 315 | 288 | 274 | 288 |
| Followed in part | 79 | 58 | 58 | 26 |
| Opentrons' analysis objects | 35 | 35 | 35 | 35 |

All 833 with partial tip pick-up: 472 clean, 298 with findings, 27 followed in part, 36 objected to. On
0.46.0 it was 453, 284, 60 and 36. None crashed or ran out of time.

- **The first column is the outside test, and its findings include false alarms.** The fixes came from
  reading these same protocols, so the others are not outside tests. The fixes in the second: labware swapped
  into a slot was drawn inside what stood there, liquid in tapered wells was guessed too high, racks for
  parking tips were taken to be full, and rows 8.9 mm apart failed a spacing check.
- **About half of the findings are real.** Of 24 drawn at random and read against the source, 13 have a
  problem worth fixing, 5 are true but minor, 4 are on purpose and 2 are false alarms. With 24 read, the
  share worth fixing could be anywhere from about 35% to 72%. Each one is in
  [library/read.md](library/read.md).
- **A real protocol can still carry a wrong line.** 2 of the 13 also had a false line, and in 3 more the
  problem is there but is reported as another.
- **Fixed in 0.46.0, after the 24 were read:** small draws that are thrown away or put straight back,
  pauses that ask for a named well to be refilled or the waste emptied, and washes thrown into a plain
  well. 21 protocols went from findings to clean and 6 the other way. The 24 were drawn before this,
  so what share of the later findings is real has not been measured.
- **Known and not fixed:** those 6 fail where a last draw asks for more than is left in the well, which
  a volume worked out for the well used to hide. In at least two it looks like a way to get everything
  out, and would be better as a note. They are `00f7b1_part5`, `090c2e`, `18d6a1`, `6f4e2c`,
  `dynabeads_plate_prep_1` and `onsite-circlelabs`. A pause that asks for a new plate is not acted on.
- **Partial tip pick-up:** 33 of the 60 that 0.46.0 followed in part are now followed to the end, 19 of
  them clean and 14 with findings. No other protocol changed its result. Of the 14, read
  against the source, 10 have a problem worth fixing, 2 are true but minor and 2 are false alarms. In 2 of
  the 10 the lines about empty channels are wrong, and in one the problem is reported as another. Each one,
  and what is wrong in the replay, is in [library/read.md](library/read.md).
- **Still followed in part, 27:** 17 send 8 channels to labware that does not take them, 7 go to a place
  where the replay has no tip left, and 3 go to a plate joined to its adapter.

**What this does not show.** The 24 were read once, by the assistant that wrote the checks. Two protocols
that went from clean to findings after the fixes, `979d28` and
`sci-bead-based-elisa-for-sars-cov-2-surrogate-virus-neutralization-test`, were not read to the end. No clean
result was read, so nothing here says how much is missed. No robot ran any of them.

## Other people's protocols: a pilot of 40 from Opentrons' library

`steadyhand rehearse my_protocol.py` had only been run on protocols of its own. This is 40 of the 833
folders in [Opentrons' public library](https://github.com/Opentrons/Protocols) (commit 2f447c9), drawn
at random and listed in [library/pilot.txt](library/pilot.txt), each with its parameters at their
defaults, run on 22 Dec 2026 with [library/run.py](library/run.py) and opentrons 9.0.0.

| | first run | heights put back | final |
|---|---|---|---|
| Clean | 32 | 18 | 24 |
| Findings | 0 | 19 | 13 |
| Followed in part | 7 | 2 | 2 |
| Opentrons' analysis objects | 1 | 1 | 1 |

- **The first run was worth nothing.** For protocols written for API 2.13 or before, Opentrons' analysis
  reports every draw at the top of its well. steadyhand took those for air gaps, checked nothing and
  said clean, for 31 of the 32. 817 of the 834 API levels declared in the library are that old. The real heights are now put back.
- **Then six findings were false alarms**, read against the source: wells emptied to waste by more than
  they hold, a `move_to` that touches a wall on purpose, and deliveries from 5 mm above the rim.
  These are notes now.
- **Findings that stand when read against the source**, for example: `029f5b` delivers at
  `d.bottom(z=-8)`, 8 mm under the floor of the wells its labware file describes; `022548` moves an
  8-channel head 5.55 mm sideways in a trough with about 4 mm to spare, and draws 2.3 uL with a P300;
  `pcr_prep_part_2` draws 2 uL with a P300, 12 times.

**What this does not show.** The rules were changed on these same 40, so the last column is not an
outside test. Not all 13 findings were read to the end: those that say a well would
overflow rest on the start volume steadyhand worked out, since none of the 40 declares its liquid, and `74312c`
and `010d6c` may only have a wrong capacity in a custom labware file. Clean means nothing was found,
not that the protocol is right. No robot ran any of them.

## An eighteenth set, from five makers: eight manuals drafted five ways (0.44.0)

Set 17 was all from one maker. This one is eight manuals from five (Promega, Thermo Fisher,
Cell Biolabs, BioVision, ScienCell), each drafted the same five ways as set 17: Flex, OT-2 and
Hamilton with nothing decided, Hamilton and Flex with `24 samples. Every sample in triplicate
wells.` Forty drafts, by five new Claude Opus 5.5 agents working at once. Before it, the guide
was told who makes what in a kit manual: what the reagent preparation makes is a person's,
before the run; standards, sample dilutions and whatever the numbered steps make are the
robot's. That was committed first (eb98ac6).

**A mistake of mine in the set.** I registered the two BioVision sheets with page 1 only. The
protocol of each runs on to page 2, and I had one under a wrong name (an ADP/ATP ratio kit; it
is the ATP colorimetric kit, K354). The ten drafts made from the cut text are void and not
counted. I registered both pages, and five more new agents drafted those two manuals again
from the whole text, the guide unchanged. The six other manuals were drafted once.

**The set.** `MANUALS_18` in [evals/heldout/fetch.py](heldout/fetch.py): GSH-Glo glutathione
(Promega), EnzChek Ultra phytase and EnzChek phosphatase (Thermo Fisher), total antioxidant
capacity (Cell Biolabs), lactate and ATP colorimetric (BioVision), glutathione peroxidase on a
48-well plate and calcium (ScienCell).

| | Flex | OT-2 | Hamilton | Hamilton, 24 x 3 | Flex, 24 x 3 |
|---|---|---|---|---|---|
| Reach a rehearsed protocol | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 | 6 of 8 |
| at the first attempt | 8 | 8 | 8 | 8 | 5 |
| Handed back to a person | 0 | 0 | 0 | 0 | 2 |

- **38 of 40 pass, 37 at the first attempt.** The one second round lowered a mix over cells
  from 70 to 60 uL. The two that do not pass are the lactate and ATP kits for 24 samples in
  triplicate on a Flex: the agent gave every sample well a background well, 162 wells with the
  standards, declared the kit's own 200 uL of probe, and the check found the probe run dry. It
  sent the same file again and the harness handed it to a person. That is a true finding, a
  100-assay kit does not fill 162 wells, but it comes from two things the guide leaves open
  (below).
- **The 38 do the manual's assay.** For all 40 I compared step kinds, volumes, counts and times
  across the five agents and against the pages; I read the steps of 11 drafts line by line
  (three phosphatase, two antioxidant, two glutathione, and one each of calcium, peroxidase,
  phytase and ATP). Every volume I checked is the page's: 5 uL of standard and 95 uL of working reagent for
  calcium; 50 and 50 uL for the phosphatase and phytase reactions, with Table 2's seven parts
  where the robot makes the phytase mixture; the antioxidant kit's 2 mM uric acid from 100 uL
  in 2.9 mL, its tube series, 20, 180, 50 and 50 uL, with a pause to read the plate before the
  copper; the peroxidase kit's 80, 640 and 80 uL on a 48-well plate, the mixture in the page's
  360 : 80 : 100 : 100 : 0.5; the glutathione kit's 1:100 and twofold series, medium taken off
  the cells, 100 uL, 30 min, 100 uL; the BioVision reaction mixes of 46 + 2 + 2 and
  44 + 2 + 2 + 2 per well.
- **The new rule split the agents in three manuals of eight.** Where a numbered step of the
  assay makes a working reagent and the text also wants it fresh, the rule on numbered steps
  says robot and the rule on fresh reagents says a pause for a person. Calcium: the robot made
  the working reagent in three drafts, a person before the run in two. Phosphatase ("just prior
  to performing the assay"): robot in two, a pause in three. Phytase ("use within 5 minutes"):
  robot in three, a pause in two. Both readings do the assay. Where the rule was plain the five
  agreed: all five made the peroxidase mixture and the BioVision reaction mixes on the deck,
  and all five left the glutathione kit's 1X reagent to a person at a pause.
- **Things the guide leaves open, as the agents met them.** Wells a text asks for under a
  condition ("for samples having high background"): three agents wrote them for every sample,
  one left them out, one wrote them and ran dry. A kit's contents list: some agents declared
  the vial sizes as the volumes on the deck, some declared what the run uses and 20%. A sample
  volume given as "2-50 uL, adjust to 50 uL with buffer": by "for a range, the larger" all
  ten BioVision drafts put 50 uL of sample in the well, so the buffer step vanishes and a
  spiked well holds 53 or 54 uL before the mix. A person who runs these kits would likely use
  less sample; the file says what it did in `chose`. A spike of 300 pmol is 0.3 uL of the 1 mM
  standard, under what a pipette delivers: the three agents that wrote spikes each diluted the
  standard tenfold on the deck and pipetted 3 uL, and said so.
- Other things a reader should know. No text gives a dilution for the phosphatase samples or
  the phytase standards' steps; the drafts chose tenfold and say so. The antioxidant kit's five
  minutes on a shaker is a wait on a deck that does not shake, and the notes say that. The
  Hamilton draft of the lactate kit for 24 samples in triplicate declares more probe than one
  kit holds and says the person may need a second vial.
- Over the 40: 5 removals, all `volume: all`; 51 steps take a list of ranges; 28 pauses. No draft named more
  labware than its deck holds (the most was 8).
- Every one of the 38 passes `steadyhand rehearse` on its robot, and the Opentrons ones
  Opentrons' simulator. Of the 14 Flex drafts that stand, 9 pass on the OT-2 with only the
  robot line changed; the planner refuses the other 5 because their volumes need three
  pipettes and an OT-2 holds two.
- Breaks of the brief, in the second run: none reported. Three agents read a prompt the tool
  had cut short from the tool's saved copy of it, which the brief allows; one reply carries
  YAML comments. For the first run I kept no list, so none is given here.

**After the write-up** the guide was changed in eight places. A working reagent, reaction mix
or master mix that a numbered step makes from liquids is the robot's, made at that step, also
where the text wants it fresh; what is weighed or dissolved from a dried vial stays a
person's. A kit's list of contents is not what stands on the deck, and a run that needs more
than one kit says how many. Wells asked for only under a condition are left out and noted.
Standards with no count get a sample's count. A sample volume given as a range and made up to
a total is half the total. An amount too small to pipette is diluted on the deck first. Sample
preparation is before the run, also where it is numbered as step 1. DMSO and DMF get no drip
note. The five manuals these touch (calcium, phosphatase, phytase, lactate, ATP) were drafted
again all five ways by five new agents (25 drafts, not an outside test): all 25 pass at the
first attempt, in the harness and with `steadyhand rehearse`. In all five drafts of each, the
robot now makes the working reagent or reaction mixture; the phytase drafts stop once for a
person to dissolve the dye. The BioVision drafts put 25 uL of sample and 25 uL of buffer in a
well, leave the background wells out and say so, and keep the spiked wells at 50 uL. The two
that were handed back now pass and say the run takes three kits. Still open, from the agents:
no rule gives a dilution factor where a text says only "dilute the samples" (every draft chose
tenfold and said so) or a starting strength for the phytase standard; with 24 samples in
triplicate the phytase mixture goes into some 235 wells, which takes longer than the five
minutes the text allows, and both such drafts say that in their notes; and whether kits are
counted by what a run uses or by what it has standing on the deck. One agent ran a small
script to print repeated lines, which the brief does not allow.

## A seventeenth set, the widest: eight manuals drafted five ways (0.43.0)

The last three sets were staining kits. This one is eight manuals of different kinds, and each
was drafted five times: for the Flex, the OT-2 and the Hamilton with nothing decided, and for
the Hamilton and the Flex with `24 samples. Every sample in triplicate wells.` Forty drafts, by
five new Claude Opus 5.5 agents working at once. Before it, the guide was told how much a deck
holds (19 plates and troughs on the Hamilton, 9 on an Opentrons deck, each number checked
against its planner) and what to do when the samples need more; that was committed first.

**The set.** `MANUALS_17` in [evals/heldout/fetch.py](heldout/fetch.py), all from Cayman:
neutrophil elastase activity, lipid droplets (Nile Red), adipogenesis, protein synthesis (click
chemistry), a BRD4 TR-FRET binding assay on a 384-well plate, a mouse IL-6 sandwich ELISA, an Nrf2
transcription factor assay, and a COX inhibitor screen whose readout is a second ELISA.

| | Flex | OT-2 | Hamilton | Hamilton, 24 x 3 | Flex, 24 x 3 |
|---|---|---|---|---|---|
| Reach a rehearsed protocol | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 |
| at the first attempt | 7 | 7 | 6 | 7 | 7 |

- **All 40 pass, 34 at the first attempt.** The six second rounds have one cause: a step that
  empties a range of wells where some had been left out of the last addition (background wells
  that get no stain, blank wells that get no antibody) and so held nothing. Five of the six are
  the same step of the lipid droplets kit.
- **The five drafts of each manual agree.** Step for step, the kinds, volumes, counts and times
  are the same across the five agents for five of the eight manuals, and differ in one choice
  each in the other three (which protocol, who dilutes an antibody, a wait or a pause at 37 C). That is what I compared against the pages, for all 40; wells and
  layouts I read in full for the elastase and adipogenesis drafts only.
- **31 of the 40 do the manual's assay.** Elastase, lipid droplets (a pause for each of six
  spins), TR-FRET (5, 10 and 5 uL into a 384-well plate), the IL-6 ELISA (standards diluted by
  the robot, three rounds of four washes), the Nrf2 assay (three rounds of five washes) and
  protein synthesis match their pages. For protein synthesis four agents took the flow
  cytometry protocol, which the manual gives first, in a deep-well plate for its tubes; one
  judged that unwritable and took the plate protocol.
- **9 do only its first half, and that is the guide's fault.** "A text that holds several
  protocols: the first complete one" was written for manuals that offer alternatives. Here it
  cut an assay in two. All five adipogenesis drafts write the week of medium changes, with
  pauses of three and two days and the media standing on the deck, and stop before the staining
  that is the assay. Four of the five COX drafts write the enzyme reactions and stop before the
  ELISA that reads them; the fifth wrote both. Every agent flagged the rule.
- Other things a reader should know. Two COX drafts write the 10 and 2 minutes at 37 C as waits
  on a deck that is not heated, and the others as pauses: two rules of the guide pull against
  each other there. The lipid droplets kit draws 50 uL from a flat plate, which the guide
  advises against and the manual requires. With 24 samples in triplicate the ELISA on a Flex
  stops 17 times for fresh tips.
- All 266 removals are `volume: all`, and 301 steps take a list of ranges. No draft named more
  labware than its deck holds (the most was 12 on the Hamilton), so the new rule on what to do
  when the samples do not fit was not used.
- Every draft passes `steadyhand rehearse` on its robot, and the Opentrons ones Opentrons'
  simulator; the 16 Flex drafts with only the robot line changed pass on the OT-2 too.
- Breaks of the brief the agents reported: three piped one `prompt` through `tail` or `sed`, one
  ran a small script to print repeated lines, one wrote a reply with a shell heredoc before
  writing it again with the file tool, one left an unsubmitted draft beside the one it sent.
  None read a file of the repository.

**After the write-up** three things were changed. The guide now tells alternatives (plate
reader or flow cytometry: take the first) from stages of one assay (a reaction and the ELISA
that reads it, treatment and then staining: write them all, with culture over days before the
run). A step that empties a range passes over wells that hold nothing, so long as one of them
holds something. And a timed incubation at 37 C is a pause, however short. The three kits these
touched were drafted again all five ways by five new agents (15 drafts, not an outside test):
all 15 pass at the first attempt. All five adipogenesis drafts now write the staining, and all
five COX drafts write the reactions and the ELISA, with every 37 C step a pause. One of them, for
24 samples on a Flex, is the first use of the new deck rule: three ELISA plates and two wash
troughs do not fit nine places, so the file runs 12 samples and says it is run twice. Two
drafts write "let the wells dry completely" as a 30 min wait, a time the manual does not give.

**What this does not show.** One maker. Eight manuals, so the 40 drafts are not 40 independent
tests: where five agents agree, they agree on a reading of one text. Nobody who has run these
kits has read the drafts.

**What the agents found unclear:** stages of one assay against "several protocols"; a pause for
37 C against "pipetted as written"; whether the robot or a person makes a kit's dilutions; what
"8 samples" means when the samples are treatment groups or concentrations; "every well of the
plate"; controls a text only allows; a vial's stated contents as a volume; wells that hold
nothing when a range is emptied.

## A sixteenth set: one step over several ranges or plates (0.42.0)

After the fifteenth set a step still took one rectangle of wells on one plate, so 8 wells of a
12-well plate were two lines for every step and three plates were three. Now wells may be a
list of wells and ranges, taken in the order written, wherever wells are asked for (the start of
a dilution series apart), and the guide says to write one step over the list. Committed before
this set was read by a model.

**The set.** `MANUALS_16` in [evals/heldout/fetch.py](heldout/fetch.py): four more staining
kits, from ScienCell (Alizarin Red, 6-well plate), Cosmo Bio (calcified nodules, 24-well; alkaline
phosphatase, 12-well) and Wako (TRAP and ALP, 24-well). Two new Claude Opus 5.5 agents: the Flex
with nothing decided, the Hamilton with `24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol | 3 of 4 | 1 of 4 |
| at the first attempt | 3 | 1 |
| Handed back to a person | 1 | 3 |
| Drafts that needed a list and wrote one step over it | 1 of 1 | 4 of 4 |

- **Lists were used wherever they applied.** Every Hamilton draft lays its 72 wells over three
  to twelve plates and writes each step once over all of them (20 to 40 list steps a file); the
  Flex draft with 8 wells on a 12-well plate writes `[plate/A1:C2, plate/A3:B3]`. No draft wrote
  a step once for each range.
- **Two handed back for the deck.** On the Hamilton, 72 wells of a 6-well plate are twelve
  plates, and 72 wells of a 24-well plate with 2 mL washes are three plates and fourteen troughs.
  The plates and troughs alone fill a STARlet deck. That follows from the sentence I gave it, and
  the refusal is true, but its last words ("the planner cannot reload tips") pointed at the wrong
  thing.
- **Two handed back for a thin layer, and that one is steadyhand's.** The alkaline phosphatase
  kit puts 400 uL of stain in a well of a 12-well plate, about 1 mm deep, and then takes it off.
  From the surface, where the guide says to draw over cells, the tip cannot get under so thin a
  layer, and the rehearsal says so. A height of 0.5 mm does it and passes; the feedback named
  neither the step nor that way out, and both agents said they could not tell which step was
  meant.
- Read against the pages, the four drafts that pass do what the manuals ask: every wash and its
  count, the fixing and staining times (the shorter of a range), ice, -20 C and 37 C as pauses,
  solutions that must be fresh made at a pause. All 56 removals are `volume: all`. Things a reader
  should know: the Alizarin Red draft is the staining half only (the extraction half is scraping,
  heating and a centrifuge) and leaves out the gentle shaking; "wash until the buffer is clear"
  is three washes; the Wako draft takes the ALP stain and leaves the nuclear stain out as
  optional.
- The three Flex drafts with only the robot line changed pass on the OT-2 too. Every passing
  draft passes `steadyhand rehearse`, and the Flex and OT-2 ones Opentrons' simulator.
- Both agents reported breaks of the brief: a `prompt` piped through `tail` or `sed`, and reading
  back or comparing their own replies. Neither read a file of the repository.

**After the write-up** the feedback was changed: a rehearsal problem names the step of the file
it is about, and where the liquid is thrown away it offers a lower draw with a height to try.
The Hamilton's refusal says when the plates and troughs alone fill the deck. The alkaline
phosphatase kit, drafted again by two new agents (not an outside test), passes on both robots in
the second round: each changed the one step the feedback named to `draw_from: 0.5 mm`. Both
agents then said the general hint still spoke only of more liquid or narrower wells; it now
says a lower draw, where offered, is the fix.

**What this does not show.** Half the drafts did not pass, and the Hamilton column says more
about "24 samples in triplicate" on plates of 6 to 24 wells than about the format. Staining kits
again, three makers.

**What the agents found unclear:** which step a rehearsal problem is about; whether parts A, B
and C of one assay are several protocols; "when necessary" and "if required" as optional; "should
not be stored" as a reason for a pause; acetone and plastic; washes with no count; a range of
temperatures; nothing on how many plates or tips a deck holds.

## A fifteenth set: five staining kits on 6-, 12- and 24-well plates (0.41.0)

The fourteenth set was one manual. This one is five, from five makers, all staining kits written
for a plate with fewer than eight rows. Three defaults in the guide were written for 96 wells
and the agents had said so; they were changed and committed before this set was read by a model:
8 samples go from A1 down each column in turn where a plate has fewer than eight rows, or as
many as it holds; a choice the text leaves between two ("in duplicate or triplicate", "a 24-well
plate or a chamber slide") takes the first; the liquid already in a well is what the text gives
per well, else 500 uL in a 24-well plate, 1 mL in a 12-well, 2 mL in a 6-well.

**The set.** `MANUALS_15` in [evals/heldout/fetch.py](heldout/fetch.py): senescence staining
kits from Cayman and BioVision (12-well plate), Cell Biolabs (35 mm dishes) and Abcam (24-well
plate, read by flow cytometry), and an Oil Red O kit from Cosmo Bio (24-well plate). Two new
Claude Opus 5.5 agents: the Flex with nothing decided, the Hamilton with
`24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol | 3 of 5 | 4 of 5 |
| at the first attempt | 2 | 3 |
| Handed back to a person | 2 | 1 |

- **The three handed back.** The Abcam kit on the Flex: its first protocol moves the cells out of
  a flat 24-well plate, all 500 uL, and a tip 0.2 mm off the floor still leaves 48 uL; that is
  true of the plate, and the Hamilton draft got round it with a V-bottom 24-well plate. The
  BioVision kit on the Flex: the manual says "prepare 3 ml per well" of PBS, the draft took that
  as the amount on the deck, and nothing was left for what the reservoir cannot give up; the
  Hamilton agent read the same line as a preparation note and passed. That one is the guide's
  fault. The Cell Biolabs kit on the Hamilton: 72 wells of 35 mm are twelve 6-well plates, more
  than a STARlet deck holds; that follows from the sentence I gave it.
- **The second rounds.** Both Oil Red O drafts were sent back once for a pause longer than 200
  characters, a limit the guide never states. Also the guide's fault.
- **The new defaults were used as written.** On the Flex: 8 samples in A1:D2 of the 24-well
  plate, 8 sample wells and a control well on the 12-well plate, 6 on the 6-well plate "because
  8 do not fit"; medium declared at 500 uL, 1 mL and 2 mL and taken off first. The 35 mm dishes
  became a 6-well plate, and the draft says so.
- Read against the pages, the seven drafts that pass do what the manuals ask: every wash, its
  volume and count, the fixing times (the shorter of a range), the staining solution made by
  hand at a pause where the manual says to make it fresh, incubation at 37 C as a pause or left
  for after the run. All 136 removals are `volume: all`. Things a reader should know: the Oil
  Red O drafts fix overnight as a 16 h wait with formalin standing open on the deck, and write
  "repeat until the water is clean" as three washes; the Hamilton Abcam draft follows the
  suspension protocol with a deep-well plate for the tubes, a spin written as a pause before
  every change of liquid (the manual names one), and the cells treated in a deep 24-well block.
- The three Flex drafts with only the robot line changed pass on the OT-2 too. Every passing
  draft passes `steadyhand rehearse`, and the Flex and OT-2 ones Opentrons' simulator.
- The Hamilton agent reported three breaks of the brief's rules: one `prompt` piped through
  `tail`, and reading back its own reply twice. It read no file of the repository.

**After the write-up** the guide was told the two things it had left out: how much a text says
to make or have ready ("prepare 3 ml per well", a recipe for a litre) is not the amount on the
deck, and a pause is under 200 characters. The two Flex drafts they had cost, drafted again by a
new agent (not an outside test), both pass at the first attempt. The BioVision one shows what
the new default costs on a 12-well plate: 8 wells from A1 down each column are A1:C2 and A3:B3,
which one range cannot say, so every step is written twice.

**What this does not show.** Staining kits are one kind of protocol: wash, fix, wash, stain. Two
of the five are near twins. On the Hamilton, 24 samples in triplicate on plates of 6 to 24 wells
means three to seven plates and hundreds of tips; those runs pass, one with a tip reload, but nobody
would set one up that way.

**What the agents found unclear:** whether "prepare 3 ml per well", a recipe for a litre of
fixative, or a kit size is the amount on the deck; the pause length limit; "freshly prepared",
"while the cells are fixing" and "stable for 2 hours" as reasons for a pause; moving a whole
well on, where `volume: all` is for waste only; spins a text implies but does not write;
"for long-term storage" and "in addition" as optional steps; where controls go when the samples
alone take several plates; "repeat until clean".

## Plates with fewer than eight rows on an Opentrons deck, and a set of one (0.40.0)

The thirteenth set showed a gap in the list, not in the guide: the Flex draft of the apoptosis
kit used a 96-well plate where the manual asks for a 24-well plate, because steadyhand offered
the Opentrons robots no plate with fewer than 96 wells. Opentrons marks the spacing of its 6-,
12-, 24- and 48-well plates "irregular", and the list left every such plate out. They are worked
one well at a time, where spacing does not matter, so five of them are in now. The four Corning
Costar ones are the same product as the Hamilton's, to a third of a millimetre, so one file that
names them plans for all three robots. That was committed before the manual below was read by a
model.

**The set.** `MANUALS_14` in [evals/heldout/fetch.py](heldout/fetch.py): one Cayman manual not
used before (oxidized LDL uptake), whose microscopy protocol is written for a 24-well plate. Of
some 90 manuals searched for one, it is the only one not used before that pipettes in such a
plate. Three
new Claude Opus 5.5 agents, one per robot; each was told `The fluorescence microscopy protocol.`,
since the manual gives flow cytometry first, and the Hamilton also
`24 samples. Every sample in triplicate wells.`

| | Flex | OT-2 | Hamilton |
|---|---|---|---|
| Oxidized LDL uptake, first attempt | pass | pass | pass |
| on a 24-well plate | yes | yes | yes, three of them |
| Apoptosis kit from the thirteenth set, drafted again (not an outside test) | pass, 24-well plate | pass, 24-well plate | not redone |

- Read against the page, the three drafts do what the manual asks: the labelled LDL at 1:50 into
  the 500 uL in each well, a pause for the hours at 37 C, the medium off from the surface with
  `volume: all`, 500 uL of Hoechst solution. All three took 1:50 as 10.2 uL and the shorter
  time, 4 h, and say so.
- Two things a reader should know. The last step, 15 min at 37 C in the dark, comes after the
  last pipetting and is in the notes only. And the Hamilton draft needs 36 mL of Hoechst
  solution and 0.9 mL of labelled LDL for its 72 wells, where the kit is sold for one plate; that
  follows from the sentence I gave it, and no check knows what a kit holds.
- Both Opentrons drafts pass `steadyhand rehearse` and Opentrons' simulator; the Flex draft
  with only its robot line changed passes on the OT-2 too.

**What this does not show.** One manual, and a short protocol. The plates are in and a model
picks them when the text names them; that is all. Nothing here was run on 6-, 12- or 48-well
plates beyond a hand-written file for each on the Flex. The deep 24-well plate
(`nest_24_wellplate_10.4ml`) has wells whose inside shape steadyhand does not model, so its
liquid height is an estimate, as for one reservoir already on the list.

**What the agents found unclear:** "8 samples, in column 1" assumes a 96-well plate, where a
24-well column has four wells (both Opentrons agents put 8 samples in duplicate in A1:D4);
whether "duplicate or triplicate" falls under "the way given first"; whether "500 uL per well"
in a note on the vessel is the volume already in the wells; an in-well dilution given as a ratio
(10 uL or 10.2 uL); a step worded "to use X as an inhibitor" and not "optional"; one step
cannot name wells on two plates.

## A thirteenth set, and "take all of it" as one word (0.39.0)

What the agents asked about most in the last sets was how much to take when a well is to be
emptied: the amount put in, less what the tip cannot reach, less what earlier steps took. So the
format got a word for it. A transfer `to: waste` may say `volume: all`, and the check works the
amount out from what each well holds when the step comes; a well that holds nothing by then is a
problem with the step named. The guide says to write removals this way and to stop working the
amount out. Both were committed before this set was read by a model.

**The set.** `MANUALS_13` in [evals/heldout/fetch.py](heldout/fetch.py): four Cayman manuals not
used before, picked for wells that are emptied again and again (annexin V staining, apoptosis
staining of adherent cells, cell staining with antibodies, a WST-1 proliferation assay). Two new
Claude Opus 5.5 agents: the Flex with nothing decided, and the Hamilton with
`24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol | 4 of 4 | 4 of 4 |
| at the first attempt | 4 | 4 |
| Removals to waste written with `volume: all` | 20 of 20 | 26 of 26 |

- No draft worked a removal out by hand, and none was sent back for one. In the sets before,
  how much to take was the question the agents raised most, and a removal that would have
  carried air was one of the reasons for a second round.
- Three drafts from earlier sets were done again and are not outside tests: glucose uptake on
  both robots and the CYP3A4 reporter on the Hamilton. All three pass at the first attempt, with
  14 more removals, all `volume: all`.
- Read against the pages, the eight drafts do what the manuals ask: the volumes, the waits and
  the order match, and both antibody staining drafts keep all fifteen removals of their
  manual in order. Three things a reader should know. The Flex apoptosis draft uses a 96-well
  plate with 500 uL wells, because steadyhand's list for the Flex has no 24-well plate, where
  the manual asks for a 24-well plate or a chamber slide to put under a microscope; it says so in
  its notes. The Hamilton annexin draft takes supernatant off a pellet from 2 mm up in a
  V-bottom plate that lists no out-of-reach amount, and with `volume: all` the accounting counts
  the well as empty after, where a real well keeps what lies below the tip; the rehearsal
  says so, as aspirates that end with the liquid below the tip. And the WST-1 drafts write the two
  one-minute shakes as pipette mixes in wells with cells, as the rule on short shaking says.
- The Flex drafts are converted and run on the OT-2 as well; every draft here passes
  `steadyhand rehearse`, and the Flex and OT-2 ones Opentrons' simulator too.

**What this does not show.** Four manuals from one maker, chosen because they empty wells, so
this says the new word is used and holds, and little about kits of other kinds. `all` is
the amount the model of the well holds, not a sensed level: where the well really holds more
than was declared, some stays behind, and where it holds less, the tip draws air at the end.

## An eleventh set for the Hamilton and the OT-2, a wrong note of mine, and two manuals more (0.38.0)

Two changes went in before this set was read by a model. The rule on emptied wells was widened:
cells put "in" a new medium have the old one taken off first, also where the text does not say so.
And the OT-2's guide was told the robot holds two pipettes, so that drafts stop needing three.

**The set.** `MANUALS_11` in [evals/heldout/fetch.py](heldout/fetch.py): five Cayman manuals not
used before, cell assays again (cholesterol uptake, NAD/NADH in cells, a SEAP reporter gene assay,
a CYP3A4 induction reporter, glutathione detection). Two new Claude Opus 5.5 agents: the OT-2 with
nothing decided, which is the first outside drafting for the OT-2 beyond bead kits, and the
Hamilton with `24 samples. Every sample in triplicate wells.`

| | OT-2, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol | 4 of 5 | 5 of 5 |
| at the first attempt | 2 | 4 |
| Still failing after three rounds | 1 | 0 |

- **The failure is mine.** The note I wrote for the OT-2 said its middle pipette moves 20 to
  300 uL. The planner gives it 200 uL tips, so one stroke is at most 200 uL. The CYP3A4 draft
  followed the note, mixed 250 uL, was told three times that "the volumes here need 3 pipettes"
  with no word on which step, and ran out of rounds. A reporter kit from the tenth set, drafted
  again here, got through only in its third round by changing several things at once.
- **The widened rule held on fresh text.** The cholesterol uptake manual says to treat the cells
  "in 100 uL serum-free culture medium" and never says to take the old medium off. Both drafts
  take it off first and list the 100 uL they assumed under `chose`. The glucose uptake manual
  from the tenth set, drafted again, now does the same on both robots (not an outside test).
- Read against the pages, the nine drafts that pass do what the manual asks, with two things a
  reader should know. Both cholesterol drafts take the readout the manual gives first, flow
  cytometry, and move the cells to a V-bottom plate by pipette, which works for cells in
  suspension and not for cells stuck to the plate. And where a plate lists no out-of-reach
  amount, the Hamilton drafts take old medium off from 2 mm up and leave a tenth of it behind,
  as the rule for a pellet says; they say so.
- The other second and third rounds were the model's own slips, caught by the rehearsal: a
  white plate the tips collided with, a mix larger than the well held, a transfer that would
  have carried air.

**After the correction.** The note now takes its ranges from the planner's own table, and the
refusal names the step that ties the file to each pipette ("only p1000_single_gen2 does what
steps[9] mixes 250 uL"). That was committed, and `MANUALS_12` registered, before any of this:

| OT-2, a new agent | |
|---|---|
| Two more reporter kits not used before (EP2, orexin 1), first attempt | 2 of 2 |
| The two that had needed three pipettes, drafted again (not an outside test) | 2 of 2, first attempt |

All four make their 1:500 or 1:1,000 dilution with a 200 uL mix, five strokes. Read against the
pages, the two new drafts do what the manuals ask. Every draft that passes here passes
`steadyhand rehearse`, and the OT-2 ones Opentrons' simulator too.

**What the agents found unclear:** how "8 samples" and recommended triplicates combine; "the
way given first" when the first way is a 6-well plate the list does not have, or a readout the
plate does not suit; how much to take when all of a well's liquid should come off and some is
out of reach; whether a kit's "dilute 1:1,000" is for the robot; repeated samplings the text
recommends (24, 48 and 72 h); a manual that prints the assay before the stimulation.

**Caveats.** Seven manuals from one maker, one run each, one agent per robot per run, every case
of a run in one conversation; one agent said a later case was probably helped by an earlier
one's feedback. The two-manual set is small and both are close relatives of kits already
drafted. I read the drafts; nobody who runs these kits has. Nothing has run on a robot.

## Wells the text empties, tried on five cell assays (0.37.0)

In the ninth set two drafts added a reagent on top of medium the manual said to replace, because
the guide told the model to treat wells of unknown volume as empty. The rule was changed after
that write-up: when the text takes off or replaces what is in the wells, declare it at a
conventional volume, list that under `chose`, and write the removal. It was committed before this
set was read by a model.

**The set.** `MANUALS_10` in [evals/heldout/fetch.py](heldout/fetch.py): five Cayman manuals not
used before, all assays on cells in a plate, which is where medium is taken off and replaced (MTT
proliferation, glucose uptake, JC-1, ROS detection with DHE, a melanocortin-4 receptor reporter).
Two new Claude Opus 5.5 agents: Flex with nothing decided, Hamilton with
`24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol | 5 of 5 | 5 of 5 |
| at the first attempt | 4 | 4 |
| of the five, do what the manual asks | 5 | 4 |

The two second rounds were slips of the model's own, caught by the check: two ranges in one `to:`,
and a liquid declared over rows A to F where it meant A to H. All ten pass `steadyhand rehearse`
and the Flex drafts pass Opentrons' simulator. Read in full against the pages:

- **The rule held where the text says to remove.** The ROS manual says "aspirate off the culture
  media" and gives no volume; both drafts declare 100 uL, list it under `chose` and take it off.
  The reporter manual seeds in 200 uL and both drafts take 200 uL off. Nine drafts match their
  pages in every volume and well.
- **It did not reach a text that only implies it.** The glucose uptake manual says to "treat the
  cells in 100 uL of glucose-free medium" and never says to take the old medium off. The Flex
  draft replaces it. The Hamilton draft adds the treatment on top, which leaves glucose in a
  glucose uptake assay, and says so under `chose`. That is the same fault as in the ninth set,
  in a text one step less plain.
- The new rules from 0.36.0 again: "mix gently for one minute on an orbital shaker" became a
  pipette mix and a 1 min wait in both MTT drafts; "shake briefly" before the read became a
  closing pipette mix in both reporter drafts; the crystal dissolving solution, to be made
  "immediately before use", has its pause.
- **On the OT-2**, with the robot line changed, three of the five Flex drafts pass. One needs
  three pipettes. The other is a fault in steadyhand, not in the draft: the OT-2 has only a 20 uL
  single-channel pipette for one control well, so emptying that well is split into 20 uL draws, and
  the last of them starts above what is left and fails as "draws air". Taken in one draw, as on the
  Flex, the same removal is only noted as leaving a little behind. The two should be judged alike.
  **Fixed in 0.37.1:** a draw to waste that finds the liquid already below the tip, straight after
  another draw to waste from the same well, is noted like the single draw; that draft now passes
  on the OT-2, four of the five.

**The rule on the manual it came from** (not an outside test): `ldl_uptake` drafted again on both
robots. Both drafts now take 100 uL of medium off before the LDL solution goes on.

**What the agents found unclear:** a compound treatment on the assay day (inside the run, or
before it like seeding); "treat in" a new medium without a word about the old one; whether a
draw from the surface may take the whole well; ranges of concentration; controls for which the
text gives a minimum; that one step cannot address two separate ranges of wells.

**Caveats.** Five manuals from one maker, one run each, one agent per robot, every case of a run
in one conversation. Both agents piped one prompt before running it plainly. I read the drafts;
nobody who runs these kits has. Nothing has run on a robot.

## The rules the agents kept tripping on, and a ninth set (0.36.0)

Across the last runs the agents named the same clashes again and again. The guide now says each
thing once, and was committed before the ninth set was read by a model: shaking and timed mixing
are one rule (a short shake mixes what was just added, so it is a pipette mix, also as the last
step; a long one is an incubation); a liquid no trough holds is split into named parts over as
few of the largest troughs as hold it; every time the plate goes on the magnet it gets the
text's wait or 2 min, and a draw there that empties a well goes down to 0.5 mm; a premix the
writer makes is not made by the robot; warming to room temperature happens before the run; a
samples file that is not shown gets the columns `well` and `concentration`; how many samples fit
a plate is not a number of samples; a well that was emptied still counts as holding what it held.

**The set.** `MANUALS_9` in [evals/heldout/fetch.py](heldout/fetch.py): five manuals not used
before (Promega NAD/NADH-Glo and ROS-Glo, Cayman glutathione reductase, LDL uptake and the NETosis
elastase assay). Two new Claude Opus 5.5 agents: Flex with nothing decided, Hamilton with
`24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol, first attempt | 5 of 5 | 5 of 5 |
| of those, do what the manual asks | 4 | 4 |

All ten pass `steadyhand rehearse`; the Flex drafts also pass Opentrons' simulator on the Flex and
on the OT-2. Read in full against the pages:

- **Two passes that are wrong, and say so.** The LDL uptake manual says to *replace* the culture
  medium with the LDL solution. It gives no volume for the medium, the guide says wells the text
  gives no volume for are treated as empty, and so both drafts add the solution on top of whatever
  is in the wells and write in `notes` that the removal was left out. A person reading the notes
  would catch it; the rehearsal cannot. The rule is wrong for wells the text empties.
- The other eight match their pages in every volume and well.
- **The new rules on text they were not written from.** "Gently and briefly shake the plate to
  mix" (NAD/NADH-Glo) and "shake for a few seconds to mix" (glutathione reductase) are the last
  step, and all four drafts end on a pipette mix. Reagents to be made "immediately before use"
  or "just before use" (both Promega kits, three in the LDL kit) each get a pause that says what
  to make.
- In flat wells the LDL drafts take off the 66 uL a tip can reach of each 100 uL wash, so a third
  of every wash is carried into the next. They say so. A person would tilt the plate.

**The rules on the notes they came from** (not an outside test): six notes drafted again on both
robots, twelve drafts, eleven at the first attempt (one ELISA draft set a mix larger than its
well and fixed it in a second round). All four bead-cleanup drafts wait 2 min each time on the
magnet and draw at 0.5 mm from the first reply; the three shake-then-read notes end on a pipette
mix on both robots; both ELISA drafts split the wash buffer into three parts in three of the
largest trough; both qPCR drafts start from the premix. All twelve pass `rehearse`, the Flex ones
Opentrons' simulator too.

**What the agents found unclear:** wells that hold an unknown volume the text then removes (the
fault above); whether "as many wells as a sample gets" means one well or the replicate count;
whether "wash" and "incubate with" include taking off what was there; a volume range (75 to
100 uL), which the range rule covers only for times; a recipe table per number of wells; and, on
the ELISA note, "size comes first" against "no larger plate than the kind the text describes".

**Caveats.** Five manuals, one run each, one agent per robot, every case of a run in one
conversation. One agent piped a prompt once before running it plainly. I read the drafts; nobody
who runs these kits has. Nothing has run on a robot.

## The 31 notes the guide grew up on, drafted again after eight sets of changes (0.35.0)

The guide was last tried on its own 31 notes at 0.26.0. Since then it has been changed after each
of eight outside sets, and gained the magnet, pauses, `needs` and `chose`. This run asks whether
any of that broke what used to work. Four new Claude Opus 5.5 agents, 15 or 16 notes each, as at
0.26.0; nothing decided for them.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 28 of 31 | 28 of 31 |
| at the first attempt | 28 | 27 |
| Refused, as they should be | 3 | 3 |

- The same three are refused as before (`normalize_no_file`, `normalize_too_dilute`, `too_much`),
  each by sending the same file again once the check has said why.
- The 28 Hamilton drafts pass `steadyhand rehearse`. The 28 Flex drafts pass the physics replay and
  Opentrons' simulator on the Flex.
- **One step back.** `ampure_cleanup` on the Flex needed a second round: its first draft took 38 uL
  of a 40 uL eluate from the usual height, the rehearsal said the tip would draw air, and the second
  draft lowered the draw. At 0.26.0 the first draft already did that.
- **Two Flex drafts no longer carry over to the OT-2.** With the robot line changed, 26 of the 28
  pass there. The two bead cleanups now use the magnet and name a plate Opentrons gives no magnet
  height for on the OT-2's module, so the plan refuses them and says which plates it could be. At
  0.26.0 there was no magnet and all 28 passed on the OT-2.
- Not read against the notes this time. The drafts differ from the 0.26.0 ones wherever a newer
  rule applies (a `chose` list, magnet steps, a last wait dropped), and only the outcomes were
  compared.

**What the agents found unclear**, most of it more than once: a timed shake that is the last thing
before a read fits three rules (a wait, a pipette mix and a wait, or left out), and the agents
were not consistent, even within one run; a text that says "back on the magnet" and then moves
"the clear eluate" gives no wait; "take all of it" on the magnet against the few uL a tip cannot
reach; a liquid too big for any one trough (690 mL of wash buffer was split three ways by one
agent and five by the other); whether a premix the note says "I combine first" is made by the
robot; a room-temperature wait before the first step; column names for a samples file the note
never shows.

**Caveats.** This is a fit, not a test: these are the notes the guide was first written against.
One run per note and robot, many notes per agent in one conversation.

## Six rules made plainer, and an eighth set (0.34.0)

The seventh set left four things open: two drafts of one manual disagreed on whether "glass test
tubes" must be glass; a 10 mL stock was mixed with three strokes of 1 mL; two drafts made a
misprinted step fit by choosing a bigger plate than the manual's; and the robot seeded cells a day
before the assay. The rules, committed before the eighth set was read by a model: glass is needed
only where the text says plastic will not do or the liquid attacks plastic, and glass tubes named
for a dilution in buffer become a plate with a note; a liquid more than three times the mix volume
is mixed once per mix volume it holds, at most 10 times; wells the text recommends beside the
samples are included, with a sample's replicate count when none is given; a larger plate than the
kind the text describes is not chosen to make its volumes fit; cells seeded before the assay day
start on the plate; a timed mix on a shaker is a pipette mix and a wait.

**The set.** `MANUALS_8` in [evals/heldout/fetch.py](heldout/fetch.py): five Cayman manuals not
used before (uric acid, alanine transaminase, LDH cytotoxicity, xanthine oxidase, hemoglobin). Two
new Claude Opus 5.5 agents: Flex with nothing decided, Hamilton with `24 samples. Every sample in
triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol, first attempt | 5 of 5 | 5 of 5 |

All ten pass `steadyhand rehearse`; the Flex drafts also pass Opentrons' simulator on the Flex and
on the OT-2. Read in full against the pages, every volume and well in all ten matches. What the
rules did on text they were not written from:

- **Glass.** The xanthine oxidase manual makes its standards in "six clean glass test tubes". Both
  drafts use a plate and say so in `notes`; neither is refused.
- **A reagent made just before use.** The same manual's Assay Cocktail is to be used within 10
  minutes. Both drafts pause before its first use with the recipe in the pause.
- **Cells seeded beforehand.** Both LDH drafts start from a plate that already holds the cells and
  say so; the incubation whose length the manual leaves to the experiment is a pause that says so.
- **Heat between two pipetting steps.** Both ALT drafts pause for the 15 min at 37 C before the
  initiator.
- **Replicates of standards.** With "as many wells as a sample" one Hamilton draft would have
  needed 600 uL from a 500 uL standard; it kept the manual's duplicates and said why.

**The rules on the manuals they came from** (not an outside test), drafted again by the new agents:
both calcein (`mdr`) drafts now choose the manual's kind of plate, overflow it at the last step
(434 and 438 uL in 360 and 340 uL wells), send the same file again and are handed to a person, which
is the outcome the rule is for. Both `catalase_nohp` drafts pass: the Hamilton one no longer asks
for glass, and both mix the 10 mL stock ten times.

**What the agents still found unclear:** whether "31 samples can be assayed in triplicate" is a
number of samples (both took it as a capacity); whether a count shown only in a plate figure is a
count the text gives; whether medium-only background wells belong to seeding or to the run; an
assay "performed at 37 C" on a deck that is not heated; how much a draw from the surface should
take off a layer of cells; a dilution the text recommends only if a sample is out of range.

**Caveats.** Five manuals from one maker, one run each, one agent per robot, every case of a run in
one conversation. In the calcein case both agents read the end of a long prompt from their tool's
saved copy of its output; that is the same text. Counts for earlier sets stand as measured: the
seventh set's two calcein drafts are still counted as standing there, though 0.34.0 hands them
back. I read the drafts; nobody who runs these kits has. Nothing has run on a robot.

## The sixth set read against its pages, five rules from it, and a seventh set (0.33.0)

**The reading.** The sixth set's twelve drafts had only been counted. Read step by step against
their manual pages, every volume and every well in all twelve matches the page. Five things a
person who runs these kits would still change:

- `ascorbate` (both): the Developer must be made within five minutes of use; the drafts put it on
  the deck from the start and said so in a note.
- `ascorbate` (both): three quarters of every well is methanol, which drips from a tip. Nothing said so.
- `betaglo` (both): the file ended on a 30 s wait that does nothing.
- `h2o2` (Hamilton): with 24 samples in triplicate the kit's specificity wells were dropped for
  room, where `g6p` and `ascorbate` took a second plate.
- 25 C was written as a wait in one draft's `notes` and the other's `chose`.

**The rules**, committed before the seventh set was read by a model: a reagent the text says to
make just before use is declared as usual and gets a `pause` before its first use, telling the
person to make it and put it in its well; a file never ends on a `wait` or a `pause`; 20 to 25 C
is room temperature; blanks, backgrounds and controls are never dropped for room and go on a
second plate; a liquid that is half or more organic solvent gets one note that it can drip.

**The seventh set.** `MANUALS_7` in [evals/heldout/fetch.py](heldout/fetch.py): five Cayman
manuals not used before (a PAD4 inhibitor screen, catalase without hydrogen peroxide, an autotaxin
inhibitor screen, beta-hydroxybutyrate, a calcein multidrug-resistance assay). Two Claude Opus 5.5
agents as before: Flex with nothing decided, Hamilton with `24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol, first attempt | 5 of 5 | 4 of 5 |
| Handed back to a person | 0 | 1 (`catalase_nohp`: glass tubes) |

All nine pass `steadyhand rehearse`; the five Flex drafts also pass Opentrons' simulator on the
Flex and on the OT-2. Read in full against the pages, every volume and well matches, and:

- **One text, two readings of "glass".** The catalase manual makes its standards in "seven clean
  glass test tubes". The Hamilton draft listed glass under `needs` and was refused; the Flex draft
  used a deep-well plate and said so. The rule ("when the text demands it") does not say which.
- **A manual that contradicts itself.** Autotaxin step 5 leaves the positive-control wells out of
  the substrate addition while the page says every well ends at 190 uL. Both drafts add it there
  and say so in `notes`. That is the right call and it is a change to the text as written.
- **A manual step that is probably a misprint.** Read literally, the calcein assay's last three
  steps leave 400 uL in each well. Both drafts write it as stated, say so, and so choose a plate
  by volume that is not the black culture plate the manual asks for. Both also have the robot
  seed the cells and pause overnight. These two files pass and should not be run unread.
- **10 mL mixed with a 1 mL tip.** The Flex catalase draft makes a 10 mL stock and mixes it three
  times with 1000 uL, the most the rule allows. That is a weak mix.
- **Controls the text only suggests** (PAD4's positive control, Beta-Glo's background wells) are
  now included, in triplicate. The agents called this a guess each time.

**The rules on the manuals they came from** (not an outside test): `ascorbate` and `betaglo` on
both robots and `h2o2` on the Hamilton were drafted again, five drafts, all at the first attempt.
Both `ascorbate` drafts pause for the Developer after the 10 min wait and note the methanol; both
`betaglo` drafts end on the pipette mix; `h2o2` puts 72 catalase wells on a second plate. These
five were checked for the rule, not read in full.

**A slip in the harness.** The new catalase case first shared a name with one from the first set,
so both agents were told it was finished and drafted nothing. It was renamed `catalase_nohp` and
drafted by the same agents afterwards, in the same conversations.

**Caveats.** Five manuals from one maker, one run each, one agent per robot. The agents draft every
case of a run in one conversation. One agent saved a prompt to a file and edited a reply before
handing it in, both outside the letter of its brief; neither touches the result. I read the
drafts; nobody who runs these kits has. Nothing has run on a robot.

## Six fresh manuals: what the draft decided, and what the person decided (0.32.0)

Across every set the drafting agents reported the same thing: manuals leave choices open and the
model makes them alone. 0.32.0 does three things about it. A draft lists what the text left open
and it decided under `chose`, apart from `notes` (what it left out). The guide fixes a default for
the choices that recur: 8 samples in column 1, the first complete protocol on the page, optional
steps left out, the first of two offered methods, a timed mix as a pipette mix and a wait.
`draft --decide "..."` takes the person's own decisions in their words; they are sent after the
text and outrank the defaults. Committed before these manuals were read by a model.

**The set.** `MANUALS_6` in [evals/heldout/fetch.py](heldout/fetch.py): five Cayman assays (hydrogen
peroxide, a myeloperoxidase inhibitor screen, glucose-6-phosphate, L-lactate, ascorbate) and
Promega Beta-Glo. None gives a number of samples. Two Claude Opus 5.5 agents: one drafting for the
Flex with nothing decided, one for the Hamilton with `24 samples. Every sample in triplicate wells.`

| | Flex, nothing decided | Hamilton, "24 samples, in triplicate" |
|---|---|---|
| Reach a rehearsed protocol, first attempt | 6 of 6 | 6 of 6 |
| Plans for | 8 samples in column 1, in all six | 24 samples in triplicate, in all six |
| Choices listed under `chose` | 8 to 11 a draft | 6 to 12 a draft |

- **The default is followed and said.** Every Flex draft has the line "The number of samples is not
  given; 8 samples in column 1 ... were chosen".
- **The person's decision is followed.** Every Hamilton draft declares 24 samples and lays them out
  in triplicate. Two of them need a second assay plate for it and take one; one (`h2o2`) fills its
  plate with standards and samples and leaves out the kit's specificity wells, with a note.
- **A draft has about ten open choices.** Replicates, where reagents stand, a dilution within an
  offered range, which of two readouts, how much reagent to supply. That is what a person signs
  off, and it is now one list.
- The 6 Hamilton drafts pass `steadyhand rehearse`. The 6 Flex drafts pass the replay and
  Opentrons' simulator on the Flex; 4 pass on the OT-2, and `g6p` and `lactate` are refused at plan
  there (three pipettes).

**Read against the manuals afterwards.** At the time only the outcome, the sample counts and the
`chose` lists were checked. The steps and volumes were read against the pages for 0.33.0; see above.

**What the agents still found unclear:** sample preparation before the assay (which of it the robot
should do); a range of dilutions; replicate counts where a text and its figure differ; 25 C (a wait
or a pause); a reagent to be made minutes before use; a timed mix that comes last; controls that no
longer fit the plate once the person asks for more samples.

**Caveats.** Six manuals, five from one maker, one run each, one agent per robot, so the two
conditions are also two robots and two agents. Plate assays only. Nothing has run on a robot.

## The magnet on the other two robots, and a fault in the Hamilton's labware list (0.30.0, 0.30.1)

0.30.0 gives the Flex and the Hamilton a magnet a person carries the plate onto: a Magnetic Block in
a slot of its own on the Flex (the Opentrons app stops and asks for the move), a magnet adapter on
the plate carrier on the Hamilton (the script stops and asks). In the rehearsal the plate stands in
both of its places, and what its wells hold goes with it at each move. The same five bead kits as in
the next section were drafted for both robots by two Claude Opus 5.5 agents. They are not fresh: the
guide had one sentence changed since they were first drafted.

| | Flex, 0.30.0 | Hamilton, 0.30.0 | Hamilton, 0.30.1 |
|---|---|---|---|
| Reach a rehearsed protocol | 4 of 5 | 5 of 5, of which 3 do not stand | 5 of 5 |
| at the first attempt | 3 | 5 | 5 |
| Failed after three attempts | 1 | 0 | 0 |

- **Flex.** Four pass the replay and Opentrons' simulator, with `move_labware` onto the block and
  back. `viral_magbead` failed three rounds on one draw: a 20 uL mix of a 30 uL elution in a deep
  well that keeps 19 uL out of reach. What the model was told named the wells and not that the draw
  was a mix, and it changed the wrong transfer twice. 0.30.1 says "a mix draws the liquid below the
  tip ... mix a smaller volume there"; drafted once more, that kit passed at the first attempt.
- **Hamilton, first run: a result that does not stand.** Three of the five drafts put 600 to 800 uL
  in `eppendorf_96_wellplate_500ul_Vb`, which the labware list said holds 924 uL. PyLabRobot states
  the volume of a plate's outline for many plates. Fifteen plates on the Hamilton list were
  overstated by 15 to 85%, and others have no volume in their name to hold the figure against.
- **0.30.1:** a well holds no more than the volume in its definition's name; plates with no volume
  in their name are not offered to a model. Drafted again against that list, all five pass at the
  first attempt, in `Thermo_TS_96_wellplate_1200ul_Rb` or the 500 uL plate, both of which fit under
  the channels on the magnet adapter. No deep-well plate does: on the adapter it stands 257 mm high
  and the channels travel at 245 mm, and the plan refuses it with that reason.
- **Traced, as before.** In all ten accepted drafts liquid leaves the beads only with the plate on
  the magnet, and beads are resuspended only off it.
- **A fault that passes, on the Hamilton.** The guide's rule for a pellet (a height of 2 mm and a
  tenth less, where the surface cannot be followed) was applied to supernatant on the magnet. The
  KAPA draft leaves 40 uL of supernatant and 20 uL of each ethanol wash behind, about 80 uL in the
  well before a 50 uL elution. It rehearses clean. The guide now says that on the magnet the liquid
  is taken from the bottom, all of it (0.30.2).
- **Drafted a third time for the Hamilton (0.31.0), to check that.** All five pass at the first
  attempt again, the magnet is on and off where it should be, and every removal on the magnet now
  takes the whole volume: on paper nothing is left in a bead well after any of them, where the KAPA
  draft had left 80 uL. Three draftings of the same five kits is a fit to these kits, not a test.
- **The Flex Gripper (0.31.0).** With `--gripper` the written protocol moves the plate with
  `use_gripper=True`. The five accepted Flex drafts were planned again that way, not drafted again:
  all pass the replay and Opentrons' simulator, 3 gripper moves in the KAPA cleanup and 11 in each
  Zymo kit. The gripper's own path is not rehearsed.

**The earlier Hamilton numbers, corrected.** Under the capped capacities, 5 of the 37 Hamilton drafts
counted as passing in the first four sets overfill a plate and fail `check`: `elisa_il6`,
`nanoorange` and `sod` (first set), `dna_cleanup96` (second), `glycolysis` (third). They were
drafted from a list that told the model those plates were bigger; what it would have chosen from the
right list is not known. So 73 of the 94 drafts stand as rehearsed protocols, not 78. The Opentrons
lists take their capacities from Opentrons' own definitions and are not affected.

**Caveats.** Five kits, four from one maker, seen before. One run each. Every move onto a magnet is
by hand; no gripper is driven. The rehearsal follows the liquid, not the beads. Nothing has run on a
robot, and nobody has stood a plate on any of these magnets.

## Five bead kits, with a magnet (0.29.0)

Until 0.29.0 a bead cleanup was refused: nothing here had a magnet. 0.29.0 adds a `magnet` step
(`- magnet: {plate: beads, state: on}`). On the Opentrons OT-2 the plate stands on a Magnetic Module
GEN2 for the whole run, the rehearsal has it 82.25 mm up on the module, and the protocol that is
written calls `engage` and `disengage`, which Opentrons' simulator checks. The Hamilton and the Flex
refuse the step at plan: there the plate would have to be carried onto the magnet. The guide tells
the model to write magnet steps for a bead cleanup and never a wait in their place. Committed before
any of these manuals was read by a model.

**The set.** `MANUALS_5` in [evals/heldout/fetch.py](heldout/fetch.py): Roche KAPA Pure Beads
(cleanup) and four Zymo kits (Direct-zol-96 MagBead RNA, Quick-RNA MagBead, Quick-DNA/RNA Viral
MagBead, ZymoBIOMICS 96 MagBead DNA). Two Claude Opus 5.5 agents: one drafting for the OT-2, one
for the Flex.

| | OT-2 | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 5 of 5 | 0 |
| at the first attempt | 3 | |
| at the second | 2 | |
| Refused: no magnet on this robot | | 5 of 5 |

- **On the OT-2 all five pass** the physics replay with the plate on the module and Opentrons'
  simulator, run again here on the accepted files. The magnet goes on twice in the KAPA cleanup and
  six times in each Zymo kit.
- What sent two drafts back: mixing the bead reagent in its trough left the next draw short
  (`quickrna_magbead`), and a 10 uL bead volume beside larger ones needed a third pipette
  (`viral_magbead`). Both passed at the second attempt.
- **On the Flex all five are refused** with "steadyhand has no magnet for the Opentrons Flex yet",
  four in round 1. The fifth first put a second plate on the magnet, as its manual moves the beads
  to a new plate; a run has one magnet, and it used fresh wells of the same plate instead.

**Read against the manuals.** Every draft was traced step by step with the state of the magnet. In
all five, on the OT-2: liquid is taken off the beads only while the magnet is on; beads are
resuspended only while it is off; the eluate is drawn with the magnet on. No draft has a wait where
a magnet should be. The KAPA draft was compared line by line with its page and follows steps 1.2 to
1.17: beads at 3X, 10 min, magnet, two 80% ethanol washes on the magnet, dry, off the magnet, elute,
magnet, transfer.

**What this does not show.**
- That beads behave. The rehearsal knows where the liquid is, not where the beads are: whether
  2 min clears the liquid, whether a tip 1 mm above the floor takes beads with it, whether the
  ring of beads sits where this magnet height puts it. That needs a robot.
- The optional DNase steps were left out of the three kits that offer them, and noted.
- Heated elution, heated drying and steps before the first pipetting step (bead beating) were
  written as a wait, an air-dry or left out, each noted. The guide does not say which of two
  offered alternatives to take.
- Five kits, one run each, four of them from one maker, one agent per robot. The Hamilton was not
  drafted for; it refuses the step the same way.
- As far as the stored runs show, this is the first time drafts were written for the OT-2 directly;
  before, Flex drafts were re-planned for it. Its two-pipette limit is not in the guide: the model
  met it as a plan problem.

## A fourth, small set: spin plates and heat in mid-run (0.28.1)

The third set (next section) left two rules untested, because of the pages chosen and because its
heated steps all came last. This set of six is aimed at them: two Zymo spin-plate kits with their
purification pages (Quick-RNA 96, Quick-DNA Fungal/Bacterial 96), three Cayman assays with heat or
cold between pipetting steps (glycogen, free fatty acid, an 8-isoprostane ELISA), and a COX activity
assay. `MANUALS_4` in [evals/heldout/fetch.py](heldout/fetch.py). 0.28.1 added one sentence to the
guide (off a pellet, a height where the surface cannot be followed) and was committed first. Two
Claude Opus 5.5 agents, one per robot.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, first attempt | 3 | 2 |
| Refused for what it needs (a centrifuge to drain a spin plate) | 2 | 2 |
| Handed back to a person for a reason that is not good enough | 0 | 2 |
| Crashed steadyhand | 1 | 0 |

- **Spin-plate kits are refused, on both robots.** All four drafts name the centrifuge that drains
  the filter plate under `needs`. Three stop in round 1. The fourth (`quickrna96_full` on the Flex)
  also got two overflow problems, because the stand-in plate never drains in the ledger; it sent
  the file again and went to a person in round 2.
- **Heat and cold in mid-run are pauses, on both robots.** "Cover the plate, incubate it for 30 min
  at 37 C, then return it uncovered to the deck" in `glycogen` and `ffa`; 18 h at 4 C in the ELISA.
  In the second set the same kind of step was a wait on the deck.
- **A crash.** `cox_activity` on the Hamilton put 300 uL in `Eppendorf_96_wellplate_250ul_Vb`. The
  labware list said that plate holds 585 uL, which is what PyLabRobot states; its own height
  function stops at 262. `check` and `plan` passed and the rehearsal raised an error. Eight
  PyLabRobot plates state more than their height function accepts.
- **Two refusals for a trace of air.** `glycogen` and `ffa` on the Flex have a manual that uses all
  500 uL of a reagent. The last of a well is out of reach, and the rehearsal failed the run for
  0.09 to 1.8 uL of air in a 500 uL draw. The model could do nothing about it and both went to a
  person. On the Hamilton the same drafts pass, because the shape of that plate is not known there.
- The five accepted drafts pass `steadyhand rehearse` on their robots; the two Flex drafts pass
  Opentrons' simulator on the Flex and the OT-2.

**Fixed after this set (0.28.2), and checked on the stored drafts, not by drafting again.**
- A well's capacity is the lesser of what PyLabRobot states and what its height function accepts,
  in `check` and in the labware list, and a height function that refuses a volume no longer stops
  the rehearsal. The stored `cox_activity` draft is now refused at `check` for overfilling, which
  the model would have been sent.
- A draw that empties a well is noted, not failed, when the air is under 1% of the draw: less than
  a pipette can be held to. The first-round `glycogen` and `ffa` Flex drafts now pass on the Flex,
  with the trace of air listed.
- Taking those two to the OT-2 turned up a third fault: a transfer split into equal parts was
  rounded so that three parts of 16.6667 uL made 50.0001, and a well filled to exactly its capacity
  refused the last ten-thousandth. The last part now takes up the rounding, on every robot. Both
  drafts pass the replay and Opentrons' simulator on the OT-2.
- Drafting stops at once when a file names a need, whatever else is wrong with it.

**Caveats.** Six protocols, one run each per robot, one agent per robot. Chosen by the project to
exercise two rules, so not a sample of anything. Read at the level of outcomes and pauses only: the
steps of the five accepted drafts were not compared with their pages line by line. Nothing has run
on a robot.

## A third set from outside: refusing what cannot work (0.28.0)

The second set (next section) showed that the serious faults pass rehearsal. 0.28.0 answers with
`needs`, a list a protocol file can carry of what it cannot work without and no robot here gives (a
magnet under the plate, a filter plate drained by a spin, glass); `check` refuses such a file with
that reason, and drafting hands it to a person at once. The guide now tells the model to use it,
makes a step that does not happen on the deck a `pause` that names the temperature and the time,
turns a vortex mix of a liquid that is then drawn from into a pipette mix, and has smaller rules for
time ranges, quoted notes and fixed volumes in troughs. Committed before any of these 11 manuals was
read by a model; nothing changed until this was written.

**The set.** `MANUALS_3` in [evals/heldout/fetch.py](heldout/fetch.py): seven Cayman kits (glucose,
cholesterol, triglyceride, protein carbonyl, a COX inhibitor screen, a glycolysis cell assay, BCA),
Promega Dual-Glo and Steady-Glo, and two Zymo kits (Quick-DNA HMW MagBead, Quick-RNA 96). Four
Claude Opus 5.5 agents, two per robot, told this time to run no tool on a reply before handing it in.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 10 of 11 | 10 of 11 |
| at the first attempt | 10 | 10 |
| Refused in round 1 for what it needs | 1 | 1 |

- No draft was sent back for a second attempt on either robot.
- The 10 Flex drafts pass the physics replay and Opentrons' simulator on the Flex. Nine pass on the
  OT-2; `glucose` is refused at plan there (three pipettes, and an OT-2 holds two). 19 simulator
  runs. The 10 Hamilton drafts pass `steadyhand rehearse`.

**Did the fixes do their work?**
- **The bead kit is refused, for its real reason, on both robots.** `hmw_magbead` came back in round
  1 with "needs a magnet under the plate while the supernatant is taken off the beads", where the
  bead kit of the second set rehearsed clean. None of the other 20 drafts was refused: no false
  alarm in this set.
- **Hand steps are pauses.** `protein_carbonyl` (an hour in the dark, ice, six spins, a spatula) has
  10 pauses on the Hamilton and 8 on the Flex, each saying what to do, with the robot doing every
  addition and every supernatant between them. `dualglo` pauses for the first reading between its
  two reagents; a draft of the first set ran straight through a step like that. `glycolysis` pauses
  for its spin and then draws from the surface.
- **Dilutions are mixed** wherever a stock or standard is made and drawn from (`glucose`,
  `triglyceride`, `cholesterol`, `glycolysis`, the BCA working reagent), on both robots.
- **Not tested by this set:** a heated step in the middle of a run. The 37 C incubations here
  (`glucose`, `bca_cayman`) are the last step before the read, and are left out and noted, as the
  guide says for anything after the last pipetting step. The spin-plate rule is not tested either:
  see the caveats.

**Read against the manuals.** Steps and volumes of all 20 accepted drafts were compared with the
procedure section of their pages, by the project.

- All 20 follow the pipetting of the pages they were given.
- **A pellet drawn from the bottom.** `protein_carbonyl` on the Hamilton discards each supernatant
  from 1 mm above the floor, where the pellet is. `draw_from: surface` is not available in a
  deep-well plate there (its inside shape is not known), and the model did not think to give a
  height instead; the guide does not suggest it. The Flex draft draws from the surface. It passes
  rehearsal on both.
- Layouts, sample counts and which of two offered methods to run are still the model's choice in
  every draft, and are noted.

**What this shows.**
- Over the three outside sets, 68 of 72 drafts reach a rehearsed program, 59 at the first attempt,
  and 2 more are refused for a reason that is true. First attempts were 23 of 28, then 16 of 22,
  then 20 of the 20 not refused; the sets differ, so that is not a trend to lean on.
- The refusal works the one time it was called for. One bead kit is one bead kit.
- What a reader of a passing draft still has to check by hand: the layout and counts, anything
  the notes say was left out, and whether a draw over a pellet stays off it.

**Caveats.**
- **Two of the eleven excerpts were cut short by the pages the project chose.** `quickrna96` stops
  before the spin-plate purification and `cholesterol` stops at "prepare the reaction mix". Both
  drafts end where the text ends and pass. So this set says nothing about spin-plate kits, and
  those two passes are passes on a fragment.
- 11 protocols, one run each per robot, five or six per agent in a row. One agent saved the prompts
  to compare their guide sections.
- The reading is the project's, at the level of steps and volumes.
- Claude Opus 5.5 only. Nothing here has run on a robot.

## A second set from outside, after the fixes: 11 protocols (0.27.0)

The first outside set (next section) was spent once the guide was changed in answer to it. 0.27.0
holds those changes: a `pause` step for what a person does by hand, a tip long enough for a narrow
deep well, a hint for a labware name wrong only in its capital letters, and three guide rules (a
dilution the robot makes and then draws from is mixed; a mix is never more than a tip holds; a
necessary hand step between robot steps is a pause). It was committed before any of these 11 manuals
was read by a model, and nothing was changed until this was written.

**The set.** 11 manuals from four makers, read from the PDFs as before; the list is `MANUALS_2` in
[evals/heldout/fetch.py](heldout/fetch.py). It was chosen to reach past plate assays.

| Case | Manual | Pages |
|---|---|---|
| `oneglo` | Promega ONE-Glo luciferase assay | 4-5 |
| `lipo3000` | Thermo Fisher Lipofectamine 3000 transfection | 1-2 |
| `quickdna96` | Zymo Quick-DNA 96 kit (spin plate) | 6 |
| `magbead_dna` | Zymo Quick-DNA MagBead Plus kit | 8-9 |
| `dna_cleanup96` | Zymo ZR-96 DNA Clean-up kit (spin plate) | 6 |
| `tbars` | Cayman TBARS assay kit | 7-8 |
| `antioxidant` | Cayman antioxidant assay kit | 8-9 |
| `camp_elisa` | Cayman cyclic AMP ELISA kit (competitive) | 9-14 |
| `pge2_elisa` | Cayman prostaglandin E2 ELISA kit (competitive) | 10-13 |
| `lpo` | Cayman lipid hydroperoxide assay kit | 7-8 |
| `gpx` | Cayman glutathione peroxidase assay kit | 7-8 |

Drafted for both robots by four Claude Opus 5.5 agents, two per robot.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 10 of 11 | 11 of 11 |
| at the first attempt | 7 | 9 |
| at the second | 3 | 2 |
| Handed back to a person | 1 | 0 |

- The 11 Flex drafts pass the physics replay and Opentrons' simulator on the Flex and, with the robot
  line changed, on the OT-2: 22 simulator runs. The 10 Hamilton drafts pass `steadyhand rehearse`.
- What sent drafts back. Two were the model's own YAML: a note that begins with a quoted phrase, and
  a note with a colon in it. Three were liquid out of reach: both ELISAs on the Hamilton put the
  20 mL of developing reagent the manual fixes in a one-well trough that keeps 1.6 mL from the tip
  (the guide's own trough rule points there), and on the Flex a two-thirds mix of the bead well left
  the next draw short. All five passed at the second attempt.
- `quickdna96` on the Hamilton was handed back. The draft wrote the whole kit; the wells of the
  filter plate overflow, because nothing in the format says that a spin empties them. The model
  sent the same file again and the harness stopped.

**Did the fixes do their work?**
- Dilutions: in the first set five drafts left standards unmixed. Here every stock and standard the
  text says to dilute or prepare is mixed, on both robots (`tbars`, `antioxidant`, both ELISAs,
  `lipo3000`). Where the text says "vortex", the mix is still dropped: the `lpo` standards on both
  robots, the binding mix of `dna_cleanup96` on the Flex.
- `pause`: used once per robot, for the centrifuge in `tbars`, and used correctly; the draw after it
  is from the surface, off the pellet.
- The mix cap was used once (1000 uL in `lpo` on the Hamilton). The longer tip and the capital-letter
  hint were never triggered.

**Read against the manuals.** The spin kits, the bead kit and `tbars` were read in full, both
drafts beside the pages. For the other seven the steps and volumes were checked against the
procedure section and the notes were read. By the project, as before.

- Follow the manual's pipetting on both robots: `oneglo`, `antioxidant`, `gpx`, `tbars`, `lpo`,
  `lipo3000` (scaled up, since it lists 0.15 uL per well), both ELISAs (standards by serial
  dilution, the pipetting table, five rinses, developing reagent, tracer to the total-activity
  wells). The Flex ELISAs are in an ELISA plate this time.
- **A pass that covers a sliver of the protocol.** Three of the four spin-kit drafts stop after the
  first one or two additions and leave every spin, wash and elution to a person. They say so in
  their notes, and they pass. The one draft that wrote the whole kit was refused.
- **Heat and cold become waits on the deck.** 1 h at 95 C (`tbars`), 18 h at 4 C (both ELISAs) and
  2 days at 37 C (`lipo3000`) are written as waits, as the guide tells the model to. Each draft
  says the robot cannot heat or cool. Run as written, none of them does what the manual asks. Two
  of the four agents named this as a clash between the wait rule and the new pause.
- **A bead cleanup with no magnet.** `magbead_dna` follows all 19 steps in liquid terms on both
  robots, with a 2 min wait where the plate should stand on a magnet. There is no magnet. On a real
  robot each "remove the supernatant" would take the beads with it. It rehearses clean. The same
  holds for `ampure_cleanup` in the tuned set.
- **Solvent in plastic.** `lpo` runs in chloroform; the manual asks for glass tubes and a glass
  plate and warns that the solvent dissolves plastic covers. Both drafts use plastic plates, and
  note only that glass is not in the list. Nothing in steadyhand knows what a plate is made of.
- A reagent the manual makes fresh after an 18 h incubation is declared at the start, because the
  format cannot add a liquid in the middle of a run. Both ELISAs note it.

**What this shows.**
- Reaching a program that rehearses held up on a second outside set: 21 of 22, 16 at the first
  attempt. Over both sets, 48 of 50.
- The mixing fix held where it applies. The pause is used where the guide points to it, and not
  where it is needed most: the guide still turns heat, cold and a magnet into a wait.
- The serious failures in this set all pass rehearsal. A program that rehearses is not yet a
  protocol that works: the checks see liquid and collisions, not temperature, magnets, filters or
  materials. The drafts' notes say most of it; a reader has to read them.
- Next, none of it done yet: a timed step that needs heat, cold or a device becomes a pause that
  names the time; a pause that can say which wells a spin empties and which a person fills; "mix
  by vortexing" a liquid that is then drawn from becomes a pipette mix; a bead cleanup is refused,
  or said plainly not to work, until a magnet is supported; the trough rule and the rehearsal's
  hint disagree; time ranges ("10-15 min") have no rule.

**Caveats.**
- 11 protocols, one run each per robot, five or six per agent in a row.
- One Flex agent, after its YAML slip, parsed each later draft itself before handing it in. A
  model inside `steadyhand draft` cannot. No later draft of that agent needed it as far as the
  record shows, but its first-attempt count is not as clean as the others'.
- Two agents saved or compared the guide text across cases; none read another case's manual early.
- The pages and the reading are the project's. Seven of the eleven were read at the level of steps
  and volumes, not line by line.
- Claude Opus 5.5 only. Nothing here has run on a robot.

## The first test from outside: 14 protocols from manufacturers' manuals (0.26.1)

Everything below this section was measured on 31 notes that also guided the guide. This run is on
text the guide had never seen. The guide, the checks and the code were frozen at 0.26.1 before the
first manual was downloaded, and nothing was changed until this was written.

**The set.** 13 manuals from four makers, 14 protocols (one manual is drafted twice, the second time
with its dose-response page). Each PDF is downloaded from its maker and the protocol pages are read
by the same code `steadyhand draft manual.pdf --pages ...` uses: no retyping, no tidying. The pages
were chosen from the manuals' own headings before anything was drafted.
[evals/heldout/fetch.py](heldout/fetch.py) holds the list and rebuilds the text; the makers' text is
not kept here.

| Case | Manual | Pages |
|---|---|---|
| `accugreen` | Biotium AccuGreen High Sensitivity dsDNA quantitation | 1 |
| `ribogreen` | Thermo Fisher Quant-iT RiboGreen RNA assay | 2-5 |
| `cyquant` | Thermo Fisher CyQUANT cell proliferation assay | 4-5 |
| `nanoorange` | Thermo Fisher NanoOrange protein quantitation | 3-4 |
| `brightglo` | Promega Bright-Glo luciferase assay | 5 |
| `adpglo` | Promega ADP-Glo kinase assay | 14-15 |
| `adpglo_ic50` | the same manual, with the IC50 page | 14-15, 17 |
| `celltox` | Promega CellTox Green cytotoxicity assay, endpoint method | 12-13 |
| `gsh` | Cayman glutathione assay kit | 8-10 |
| `sod` | Cayman superoxide dismutase assay kit | 8-10 |
| `catalase` | Cayman catalase assay kit | 7-10 |
| `nitrate` | Cayman nitrate/nitrite colorimetric assay kit | 7-10 |
| `ssiv` | Thermo Fisher SuperScript IV first-strand synthesis | 3 |
| `elisa_il6` | Thermo Fisher human IL-6 ELISA | 13-15 |

Drafted for both robots by four Claude Opus 5.5 agents, two per robot, seven protocols each.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 14 of 14 | 13 of 14 |
| at the first attempt | 10 | 13 |
| at the second | 3 | 0 |
| at the third | 1 | 0 |
| Handed back to a person after three attempts | 0 | 1 |

- The 13 Flex drafts pass the physics replay and Opentrons' simulator on the Flex. With the robot
  line changed, 12 of them pass on the OT-2 as well; `nanoorange` is refused at plan there, because
  its volumes need three pipettes and an OT-2 holds two. 25 simulator runs. The 14 Hamilton drafts
  pass `steadyhand rehearse`.
- What sent the four Hamilton drafts back: a labware name typed in the wrong letter case (`ribogreen`,
  `nitrate`); a mix of 11 mL where the largest tip holds 1 mL (`gsh`); tips hitting a deep-well plate
  used for standards, 56 times (`sod`, and `nitrate` on its second attempt). All four were put right
  by the model from the message.
- `ssiv` on the Flex was handed back. The manual moves the whole 7 uL of reaction mix out of its
  well. A tip cannot take the last of a well, and at the lowest height the format allows (0.2 mm)
  about 0.1 uL of the draw would still be air. The model was shown the height hint, new in 0.26.0,
  and used it; it was not enough. On the Hamilton the same protocol passes only because the inside
  shape of that PCR plate is not known there, so the check cannot say.

**Read against the manuals.** A pass means the file runs. All 27 accepted drafts were then read
against their pages by the project, step by step.

- Follow the manual on both robots: `brightglo`, `adpglo`, `adpglo_ic50`, `ribogreen`, `accugreen`,
  `celltox`, `elisa_il6`, and the volumes, tables and order of `gsh`, `sod`, `catalase` and
  `nitrate`. Small differences, each noted in the draft: the Hamilton `accugreen` leaves out the
  vortex mix; the Hamilton `celltox` ends its no-cell column at 150 uL where the others hold 200.
- **Dilutions made without mixing.** On the Flex, `gsh`, `sod`, `catalase` and `nitrate` dilute their
  stocks and standards and do not mix them (one of them 10 uL into 9.99 mL); on the Hamilton
  `nanoorange` does the same with 30 uL into 5.97 mL. The manuals say "dilute" and leave the mixing
  unsaid, and the guide tells the model not to invent steps. Each draft says so in its notes. The
  Hamilton agent added a mix to the same four kits and said so. Run as written, the unmixed
  standards would give a wrong curve. Rehearsal cannot see this.
- **One draft departs from its manual.** `cyquant` on the Flex seeds the cells, waits, takes the
  medium off and lyses in one run. That skips the freeze the manual calls important, and leaves
  34 uL of medium in each well where the manual blots the plate dry. Both are in the draft's notes.
  The Hamilton draft starts from the thawed plate instead: a part of the manual's procedure,
  followed as written.
- `nanoorange`: the Hamilton draft keeps the manual's 2.5 mL assays in a deep-well plate; the Flex
  draft scales to a tenth, which the manual offers for microplates.
- Neither `elisa_il6` draft is planned in an ELISA plate. The kit's 400 uL wash is more than the
  one ELISA plate in the lists holds, and the guide puts size first. The Flex draft says the coated
  strips must be used on the real run.

**What this shows.**
- A model drafting from real manual pages reaches a program that rehearses 27 times in 28. That
  part held up outside the notes it was tuned on. First attempts held up on the Flex (13 of 13
  that passed) and less well on the Hamilton (10 of 14).
- The real gap is not whether the file runs. It is what the manuals leave out: none of the 13 says
  how many samples a run has, so every layout is the model's choice, and most leave mixing unsaid.
- Things to fix, none touched yet: whether a dilution made on the robot is mixed unless the text
  says otherwise; a labware name that is wrong only in its letter case gets no hint; the two-thirds
  mix rule asks for more than a tip holds in a reservoir; the collision in the deep-well standards
  plate on the Hamilton is not yet explained (`catalase` passed with the same plate); a transfer
  that must empty a well cannot pass on the Flex; the lists have no white or black plates, which
  luminescence and fluorescence assays are read in.

**Caveats.**
- 14 protocols, one run each per robot. Each agent drafted seven in a row, so later ones may have
  gained from earlier ones.
- The set leans to plate assays. No bead cleanup: the one manual tried could not be downloaded. One
  ELISA, from the second maker tried; the first refused the download.
- The pages were chosen by the project. A person choosing other pages, or more of them, would get
  other text.
- The reading was done by the project itself, not by an outside reader, and not by someone who has
  run these kits.
- Claude Opus 5.5 only, agents playing the model one turn at a time.
- Nothing here has run on a robot.

## A draw can name its height, and every note drafted again (0.26.0)

- A transfer can give `draw_from` a height above the floor of the well (`0.5 mm`; nothing under
  0.2 mm): lower than the usual 1 mm to take nearly all of a small volume, higher to stay off what has
  settled. It needs no knowledge of the well's shape. The rehearsal's message for a draw that takes air
  now names it as a way out.
- The guide: size comes before the kind of plate; a trough the list gives no amount for counts as
  2 mL; a wait asked for in words includes "until clear"; a mix with no count includes "mix briefly";
  `reuse` into wells that hold another liquid is refused.

All 31 notes were drafted again for both robots by four Claude Opus 5.5 agents.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 28 of 31 | 28 of 31 |
| at the first attempt | 28 | 28 |
| Refused, as they should be | 3 | 3 |

- The 28 Flex drafts pass the physics replay and Opentrons' simulator on the Flex and, with the robot
  line changed, on the OT-2: 56 runs. The 28 Hamilton drafts pass `steadyhand rehearse`.
- `ampure_cleanup`, handed back to a person in 0.24.0, passes on both robots: the model gave the
  38 uL eluate transfer `draw_from: 0.5 mm` in its first reply. `kit_manual` on the Hamilton did the
  same for its 20 uL of 22 uL. `ldh_release` uses `draw_from: surface` on both, as before.
- `sandwich_elisa` passes at the first attempt on the Flex again, in a 450 uL plate.
- The ELISA on the Flex pauses 14 times for tips and 3 for waste this time (7 and 3 on the OT-2).
- Read against the notes: every step that differs from the 0.24.0 and 0.25.0 drafts was read. None
  contradicts its note. The models now add a wait they choose where a note says "cool" or "bring to
  room temperature" (10 and 30 minutes), and say so in their notes.

**Caveats.**
- **This is a fit, not a test.** The guide has been changed four times in answer to these same 31
  notes. 28 of 28 at the first attempt says the guide now suits them. It says little about a note
  the guide has not seen.
- One run per note and robot; 15 or 16 notes per agent in one session. One agent printed the prompts
  of its later cases early, to compare their instruction sections, and says it did not read the notes
  in them then.
- No message from the new tip check or the new height hint was ever shown to a model in this run:
  nothing triggered them.
- Still unclear to the agents: whether "cool" or "back on the magnet" is a wait; what to do with a
  liquid too big for one reservoir (they split it, three or five ways); a "PCR plate" in the Hamilton
  list that holds 1240 uL; that emptying a flat well to waste passes although some of it is out of
  reach (it is noted, not failed); that a normalize note with no file gives no column names.

## A reused tip that carries liquid back is refused at check (0.25.0)

The reading under 0.24.0 found one draft that adds reagent with one reused tip to wells already
holding sample. `check` now refuses that: a reused tip may not go back into the well it draws from
after it has been in wells that held another liquid. The first message to the model is unchanged.

- Run over all 167 drafts accepted in the last three runs, the check stops exactly one: that draft.
  The shipped examples pass.
- That note (`pierce_660` on the Flex) was drafted again by one Claude Opus 5.5 agent. It passed at
  the first attempt, this time with fresh tips, so the new message was never shown to a model. The
  Flex count stays 27 of 31, 26 at the first attempt.
- It is a new planted mistake in all three suites: 24 of 26 stopped on the Hamilton, 18 of 21 on each
  Opentrons robot.
- What it does not see: liquids are told apart by the names they are declared under, so two different
  samples under one name are the same to it; a well emptied to nothing counts as clean; and a tip
  carried down a dilution series is not counted, since every well of the series holds the same
  liquids. That last one is still a planted mistake that gets through.

## Drawing near the surface, clearer rules, and every note drafted again (0.24.0)

What changed in the first message, following the reading below:

- A transfer can say `draw_from: surface`: the tip stays 1 mm under where the liquid stands once the
  draw is over. Both planners work the height out from the volume in the well; the replay checks it.
- A time given only in words gets a wait the model chooses and notes; a step that mentions no time
  gets none. The worked example that contradicted this was changed to fit.
- A timed action on something other than the plate ("vortex the reagent 30 s") is left out.
- A mix with no count is 3 times. A plate is chosen by the kind the text asks for. An undescribed
  trough is the one with the least out of reach. Plate colour is not in the list.

All 31 notes were then drafted again for both robots by four Claude Opus 5.5 agents, as in 0.22.0.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 28 of 31 | 27 of 31 |
| at the first attempt | 28 | 26 |
| at the second | 0 | 1 (`sandwich_elisa`) |
| Refused, as they should be | 3 | 3 |
| Handed back to a person | 0 | 1 (`ampure_cleanup`) |

- The 27 Flex drafts pass the physics replay and Opentrons' simulator on the Flex and, with the robot
  line changed, on the OT-2: 54 runs. The 28 Hamilton drafts pass `steadyhand rehearse`.
- **The Flex lost a note, and the reason is real.** `ampure_cleanup` moves 38 uL of a 40 uL eluate to a
  fresh plate. In the PCR plate the model chose, 3.1 uL sits under a tip that stops 1 mm above the
  floor, so the last 0.9 uL of the draw is air. That is the check added in 0.23.0. Both amounts are
  stated in the note, so the model could not change them and handed the file to a person, which is
  what the guide asks. In 0.22.0 the same note passed in a wider plate, before that check existed.
  On the Hamilton the same transfer passes only because the shape of that PCR plate is not known there.
  The honest fix is a lower tip for that draw, which the format cannot ask for yet.
- **The ELISA needed a second attempt on the Flex because of a rule added in this version.** "Choose
  one of the kind the text asks for" led the model to the list's ELISA plate, which holds 350 uL; the
  note's 400 uL wash overflows it. It switched to a 450 uL plate after the check said so.
- `ldh_release` now uses `draw_from: surface` on both robots, and it is the only note that does. In
  that plate the tip ends 1.17 mm above the floor instead of 1 mm: taking 50 uL out of 120 uL leaves
  a liquid 2.2 mm deep. The instruction is followed; what it buys in a well that shallow is small.
- `vague` now has the wait on both robots (1 minute, noted). `kit_manual` no longer turns "vortex
  30 s" into a wait.

**Read against the notes.** Every step that differs from the 0.22.0 drafts (12 Hamilton drafts,
13 Flex drafts) was read against its note; the unchanged steps were read in the section below. No
draft contradicts its note. Two things a reader should still know:

- `pierce_660` on the Flex adds the assay reagent with one reused tip to wells that already hold
  sample. The note says nothing about tips. The tip goes back into the reagent between wells, so
  sample is carried into it. Nothing in steadyhand checks what a tip has touched; this is the same
  gap as the planted mistake "one tip down the series", and it is next.
- The Hamilton ELISA draft chose a U-bottom plate so that the wells empty fully. A plate reader
  wants a flat bottom. The guide's remarks about what a tip cannot reach pushed it there.

**Caveats.**
- One run per note and robot; 15 or 16 notes per agent in one session.
- The 31 notes have now been used to change the guide three times. They are a development set, not a
  test of it. A set the guide has never seen is needed, best of all from real manuals.
- What the agents found unclear this time: whether a trough the list gives no out-of-reach amount
  for counts as none or as 2 mL; "whose wells hold the largest volume any well reaches" can be read
  as "the biggest plate"; "until clear" and "mix briefly" are neither times in words nor steps with
  no time; whether the kind of plate or its capacity wins when they clash.

## All 56 accepted drafts read against their notes (after 0.23.0)

A pass says the file runs. To see whether it says what the note says, every draft accepted in the
0.22.0 run (28 for the Hamilton, 28 for the Flex) was read line by line against its note: wells,
volumes, order, times, mixes, tip changes. The reading was done by the same assistant that builds the
tool, with the note and the draft side by side; it is not an independent review, and it does not check
what the planner then does with the file.

**53 of 56 carry every stated step, volume, well and order. 3 depart from the note, in one place each:**

- `ldh_release`, both robots. The note says to take the supernatant from near the top of the liquid so
  the cells are not disturbed. The format has no way to say where in the liquid a tip draws, so the
  program draws 1 mm above the floor of the well, which is where the cells are. Both drafts say in
  their notes that they could not express it; the Hamilton draft adds that it is "left to the robot's
  liquid-class settings", which is not true of the script steadyhand writes.
- `vague`, Hamilton. The note says "wait a bit" between adding and removing the wash. The draft leaves
  the wait out and says so; the Flex draft chose 1 minute. The guide says both: "a step with no time at
  all gets no wait", and a worked example that picks 1 minute for an unstated wash time.

**Where the two robots' drafts differ and the note leaves it open** (none of these contradicts a note):

- A drying time of "a few minutes": 5 minutes on one, 3 on the other.
- "Trough" taken as one well of a 12-well reservoir or as a single-well reservoir, which changes the
  amount supplied (240 uL or 1.6 mL out of reach) but not the steps.
- "Vortex 30 s" kept as a 30 second wait in both, although a wait does not vortex.
- A black or white plate asked for where the Opentrons list has only clear ones: a clear plate, noted.
- "New tips for every column" written as a fresh tip for every well, the stricter choice.
- A mix with no count is 3 times in every draft; a mix with no volume is two thirds of the well.

What follows from it: the format needs a way to draw near the surface, and the guide needs one rule
for a time given only in words.

## A delivered draw that takes air now fails (0.23.0)

The gap named under 0.22.0 is closed. A draw that starts in the liquid and takes it below the tip
fails the rehearsal when that liquid is then delivered to a well or mixed back; thrown away, it is
still only noted. The first message to the model is byte for byte the one 0.22.0 measured, so nothing
was drafted again.

- All 28 accepted drafts on the Hamilton and all 28 on the Flex were rehearsed again under the
  stricter check, and the Flex drafts planned again for the OT-2: every one still passes. None of them
  had such a draw: the 2,016 (Hamilton) and 2,160 (Flex) draws that end below the tip all go to waste.
- On the Hamilton, 48 more such draws are in wells whose shape is not known exactly. They are reported
  as possible and do not fail.
- The check did stop one thing: the project's own `examples/normalization.yaml`, which mixed 25 uL in
  50 uL in a flat well and drew samples down to a few microlitres. On a real robot both would have
  taken air. The example now starts with more sample and mixes less.

## Every note drafted again, with a labware list that says what a tip cannot reach (0.22.0)

Two changes to the first message, then all 31 notes drafted again from the start for the Hamilton and
for the Flex, by four Claude Opus 5.5 agents through `evals/step_intake.py` (two per robot, 15 or 16
notes each).

- **The labware list now says how much liquid is out of a tip's reach** in every well whose inside
  shape is known ("last 240 uL out of reach"): 45 of 46 lines for the Opentrons robots, 26 of 79 for
  the Hamilton. The guide's rule for an unstated volume became: 20% more than the steps use, plus that
  amount. Where the list says nothing, the old allowance stays (10 uL in a plate well, 2 mL in a trough).
- **The guide now says** that an amount given only as enough for some number of uses is not a stated
  volume. This rule was written after `pcr_setup` showed the need, so that note does not test it
  independently.
- The amount quoted is what the rehearsal enforces: the tip stops 1 mm above the floor and has to be
  0.05 mm under the surface. Before this the message after a failed rehearsal quoted the volume at
  1 mm exactly (230 uL where 240 uL is needed). A test now holds the two together on all three robots.

| | Hamilton | Flex |
|---|---|---|
| Reach a rehearsed protocol, no hand edits | 28 of 31 | 28 of 31 |
| at the first attempt | 27 | 28 |
| at the second | 1 (`vague`: the model's first file was not valid YAML) | 0 |
| Refused, as they should be | 3 | 3 |

- The 28 Flex drafts were then run through `steadyhand rehearse` on the Flex and, with the robot line
  changed, on the OT-2: all 56 runs pass the physics replay and Opentrons' simulator.
- `pcr_setup` passed at the first attempt on both robots with 420 uL of master mix (144 uL used,
  plus 20%, plus 240 uL out of reach). In 0.20.0 the same note ended with 2.2 mL on the Flex.
- Two drafts were read line by line against their notes (`pcr_setup` on the Hamilton,
  `griess_nitrite` on the Flex) and matched. All 56 were read later; see the section above.
- The ELISA draft for the Flex now pauses 18 times for tips and 3 times for waste (9 and 3 on the
  OT-2). The draft differs from the last one, so the pauses do too.

**Caveats.**
- One run per note and robot. Each agent drafted its notes one after another in one session, so a
  later note may have gained from an earlier one, although no agent on the Flex was ever sent a
  problem other than the three refusals.
- **The replay does not enforce the "out of reach" amount on a draw that starts in the liquid.** A
  draw that begins with the tip under the surface and takes the well below the tip is noted, not
  failed. That is right for emptying a well to waste and wrong for a transfer whose volume matters:
  a real tip would take air for the last part. One agent noticed that the checker lets through what
  the prompt implies it would stop. Fixed in 0.23.0, above.
- What the agents found unclear in the first message, none of it changed yet: "a few minutes" and
  "wait a bit" are neither a stated time nor no time; "vortex 30 s" falls under both "leave out
  vortexing" and "a timed step becomes a wait"; "room to spare" has no number; a mix with no count;
  "trough" can mean one well or twelve, which changes the amount supplied by a lot; the water for a
  normalize step depends on the file; the column names of a samples file that was not offered; no
  black or white plates in the list.

## Real well shapes on the Hamilton deck, and one worked example corrected (0.21.0)

On a Hamilton deck the three plates and reservoirs that Opentrons also ships now take their inside shape
from Opentrons' definition, so the liquid height in them is exact and a tip above it fails the run.

- **The 28 drafts that passed on the Hamilton were rehearsed again, not drafted again.** 27 still pass.
  The one that no longer does is `pcr_setup`: 180 uL of master mix in a 15 mL reservoir is too shallow
  for the tip, the same finding as on the Flex. Before this it was only reported as possible.
- **`pcr_setup` was drafted again from the start** by one Claude Opus 5.5 agent. Round 1: 180 uL, told
  the well "needs about 230 uL left in it". Round 2: **it passes check, plan and rehearsal** with 400 uL
  of master mix, and a note saying so. (On the Flex run the model chose 2.2 mL; this time it added only
  what the message asked for. One run each, so this is not a measured difference.)
- So on the Hamilton, 28 of 31 notes reach a rehearsed script with no hand edits: 27 at the first
  attempt, 1 at the second. The other 3 cannot work as written.
- **The first message to the model changed by one number**, for all three robots. The guide's second
  worked example left 1 mL in a 195 mL reservoir, which stands 0.84 mm deep: under the tip. On an
  Opentrons deck that example has failed rehearsal since 0.18.0 and no test caught it; it now starts
  with 6 mL, and a test rehearses every worked example on every robot. No note other than `pcr_setup`
  was drafted again with the corrected example.
- The agent that drafted `pcr_setup` reported that the first message does not say whether "enough for
  10 reactions" is a stated amount, and that the guide's rule for a reservoir (2 mL extra) and the
  rehearsal's message point to very different volumes. Both are open.

## The master-mix note once more, with better feedback (0.20.0)

The rehearsal's message to the model now says how much liquid the well needs for a tip to stay under the
surface, and that an amount given only as "enough for N uses" is left open. The first message to the
model is still unchanged. `pcr_setup` on the Flex was run again from the start by one Claude Opus 5.5 agent.

- **Round 1:** the same draft, 180 uL of master mix. It was told the tip draws air and that the well
  "needs about 230 uL left in it".
- **Round 2: it passes check, plan and rehearsal**, on the Flex and, planned again, on the OT-2. The
  model raised the master mix to 2.2 mL and rewrote its note to say so.
- **That is more than the run needs.** The steps use 144 uL; about 375 uL would have passed. The model
  followed the guide's rule for a reservoir (2 mL more than is used). The file runs, but a person has to
  read the notes to see that it asks for twelve times the master mix the note implied.
- With this, 28 of the 31 notes drafted for a Flex reach a rehearsed protocol with no hand edits: 27 at
  the first attempt, 1 at the second. The other 3 cannot work as written.

## Drafting that rehearses: the one draft the replay stopped, asked again (0.19.0)

`draft` now plans and rehearses each file that passes `check` and sends what stops it back to the model.
The first message to the model is unchanged, so the 27 drafts that rehearse clean would come out as before
and were not asked again. The one the replay stopped, `pcr_setup` on the Flex, was run again from the
start by one Claude Opus 5.5 agent through `evals/step_intake.py`.

- **Round 1:** the same draft as before, with 180 uL of master mix in a 15 mL reservoir. This time it
  was told: "in trough/A1 the tip stops up to 0.65 mm above the liquid and draws air".
- **Round 2:** it sent the same file again, which hands the problem to a person. Its reason: the note
  says the master mix is "enough for 10 reactions", which it read as a stated amount it may not change.
- So the result for that note is no longer a protocol that would draw air, but a draft returned with
  the reason. Whether "enough for 10 reactions" should count as a stated amount is a fair question the
  guide does not settle.
- The agent also noted that the labware list gives no well widths, so it could not tell which reservoir
  has narrower wells, which the feedback suggests as one way out.

## The Flex drafts with the liquid height known in every well (0.18.0)

No model was asked again. On an Opentrons deck the height of a volume now comes from the inside shape of
each well, so a tip above the liquid in a tapered well is a failure and no longer a "possibly".

- **27 of the 28 Flex drafts pass the replay on both robots, and none carries a "possibly" note now**
  (12 did at 0.17.0).
- **1 is now stopped at the replay, for a real reason: `pcr_setup`.** Its note says the master mix is
  "enough for 10 reactions" in a 12-column trough, and the draft declares 180 uL there. In that 15 mL
  reservoir 180 uL is under 1 mm deep, below where the tips stop, so all eight aspirates draw air.
  The same draft passes on the Hamilton, where the floor of that reservoir is not known.
- So of the 31 notes, drafted for a Flex: 27 reach a rehearsed protocol with no hand edits, 3 are
  refused at `check` because they cannot work as written, and 1 is stopped at the replay.
- The drafting loop only sends `check` problems back to the model. It was not told about the replay's
  finding, so it had no chance to add more master mix.

## The Flex drafts replayed in the physics scene (0.17.0)

No model was asked again. The 28 Flex drafts that pass `check` were planned for both robots, replayed in
the physics scene on a deck built from Opentrons' labware definitions, and run through Opentrons' simulator.

- **All 28 pass the replay and the simulator on both robots**: no collisions, no tip certainly out of
  the liquid, and PyLabRobot's trackers end with the volumes `check` predicted in every well.
- **12 of the 28 carry a "possibly out of the liquid" note** on each robot. Those are aspirates from
  V- or round-bottom wells, where the liquid height is not known exactly, so they are reported and do
  not fail.
- The replay is not just agreeing with itself: the fault suite for these robots stops 16 of 19 planted
  mistakes (`docs/faults-opentrons-flex.md`).

## The Flex drafts planned again once a tight deck makes room (0.16.0)

No model was asked again.

- **All 28 Flex drafts that pass `check` now plan and pass Opentrons' simulator on both robots**, the
  ELISA included.
- **The ELISA needs a person standing by**: 14 tip reloads and 3 stops to empty the waste on the Flex,
  7 and 3 on the OT-2. No other draft pauses.
- So of the 31 notes, 28 now reach a simulated Opentrons protocol with no hand edits; the other 3 cannot
  work as written. The drafts are the ones from the 0.13.0 run; only the planner changed.

## The Flex drafts planned again with 8-channel pipettes (0.15.0)

No model was asked again. The 28 Flex drafts below that pass `check` were planned again once the planner
could use 8-channel pipettes.

- **The same 27 plan and pass Opentrons' simulator on both robots**; `sandwich_elisa` is still refused for
  deck room.
- **24 of the 27 Flex plans use eight channels somewhere** (23 on the OT-2).
- **Commands across the 27 fall from 17,986 to 4,686 on the Flex** and from 18,122 to 5,038 on the OT-2.

## Drafted for an Opentrons Flex (31 notes), on the code released as 0.13.0

Two Claude Opus 5.5 agents played the model through `evals/step_intake.py` with
`STEADYHAND_EVAL_ROBOT=opentrons-flex`, on the same 31 notes as the full run below. The model was offered
Opentrons' labware in place of PyLabRobot's. Nothing it wrote was edited by hand.

- **27 of 31 passed draft, check, plan and Opentrons' simulator at the first attempt.**
- **The same 27 drafts also plan for an OT-2 and pass its simulator** (opentrons 9.0.0), with only the
  robot changed on the command line.
- **3 cannot work as written and were refused for the right reason**, each left for a person in round 2:
  `too_much`, `normalize_too_dilute`, `normalize_no_file`.
- **1 was refused at the plan: `sandwich_elisa`.** The draft passes `check`. Its seven plates and
  reservoirs plus four waste reservoirs fill all 11 slots, so there is none for tips. The same note
  runs on the Hamilton, whose deck is larger. The guide does not tell the model how many slots a robot has.

What this does and does not show:

- A pass means Opentrons' simulator ran the protocol. On these robots nothing checks collisions or
  whether a tip reaches the liquid.
- One draft, `bradford_assay`, was read against its note and matched. The others were not read.
- The agents kept to the two commands. After their first cases both read only the part of each prompt
  that differed from the last, having confirmed the guide was the same.
- Black and white assay plates are not in Opentrons' list; the model used the clear Corning plate.

## The same drafts on the Opentrons robots (0.12.0)

No model was asked again. The 28 drafts below that rehearse on the Hamilton were planned as written
for an Opentrons Flex and an OT-2, and each plan that came out was run through Opentrons' simulator
(opentrons 10.1.0 for the Flex, 9.0.0 for the OT-2).

- **4 of 28 plan for both robots, and all 4 pass the simulator on both**: `mtt_assay`, `reagent_add`,
  `serial_dilution`, `vague`.
- **24 are refused at the plan, all for the same reason**: they name PyLabRobot plates with no known
  Opentrons twin. The drafting guide only offers PyLabRobot labware, so this measures the labware gap,
  not the planner. Drafting for an Opentrons robot is not built yet.

## Full run (31 notes), on the code released as 0.10.0

Two Claude Opus 5.5 agents played the model through `evals/step_intake.py`: the 20 kit-protocol notes in
`acceptance/`, the 8 notes in `intake/`, and 3 notes that ask to normalize samples. Nothing the model
wrote was edited by hand.

- **28 of 31 passed draft, check, plan and rehearse at the first attempt.**
- The other 3 are notes that cannot work as written, and each was refused for the right reason:
  - `too_much`: 450 uL into a plate the note names as 360 uL. The model kept the stated volumes and
    flagged the overflow; `check` refused it.
  - `normalize_too_dilute`: one library at 3.1 ng/uL cannot be brought to 4 ng/uL. `check` named the well.
  - `normalize_no_file`: the note asks to normalize but gives no readings file. The draft names a
    samples file and says it is needed; reading it fails because the file is not there.
- In those three the model sent the same file back until the rounds ran out, as the guide told it to.
  Since this run, sending the same file again ends the drafting at once and the output says the problem
  is for a person to settle.

## Earlier runs

| run | notes | first-attempt pass | what it led to |
|---|---|---|---|
| `claude -p`, through `run_intake.py` | 4 | 4 drafted, 2 after a second round | the first proof that a real model can follow the format |
| Opus agents, run 1 | 8 | 7; 1 crashed steadyhand | unskirted plates refused at plan, `to: waste`, repeated problems folded, fuller guide |
| Opus agents, run 2 | 8 | 8 | small guide fixes |
| Opus agents, acceptance (0.6.0) | 20 | 17; 2 crashed, 1 would not plan | lids assumed off, tip reloads, extra waste reservoirs; see `acceptance/RESULTS.md` |

## What these numbers do and do not show

- A pass means the file runs through every check with no collision and no tip clearly out of the liquid.
  It does not mean the file matches the note. Two drafts were read against their notes by hand and
  matched; the rest were not.
- The agents drive the conversation by hand, one turn at a time, and are told not to read anything else
  in the repository. That is close to a bare API call but not the same thing.
- One model family. Nothing here says how a smaller or a different model does.
- The acceptance notes are our own descriptions of the manuals' pipetting steps, with layouts we chose.
- No robot has run any of these.
