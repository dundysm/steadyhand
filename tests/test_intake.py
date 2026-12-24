"""Intake: a model's draft is only accepted once it reads and checks like any other protocol."""

import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from steadyhand.cli import main
from steadyhand.intake import (
  GUIDE,
  ModelError,
  anthropic_model,
  command_model,
  draft,
  extract_yaml,
  labware_catalogue,
  openai_model,
)

GOOD = """steadyhand: 0.1
name: Simple transfer
notes: ["Assumed a Corning 96-well plate; the text did not name one."]
labware:
  plate: {type: Cor_96_wellplate_360ul_Fb}
liquids:
  sample: {in: plate/A1, volume: 100 uL}
steps:
  - transfer: {from: plate/A1, to: plate/A2, volume: 50 uL}
"""
BAD = GOOD.replace("volume: 50 uL", "volume: 500 uL")  # takes more than the well holds


def scripted(*replies):
  """A stand-in model that gives its replies in order and remembers what it was sent."""
  calls = []

  def model(messages):
    calls.append([dict(m) for m in messages])
    return replies[len(calls) - 1]

  model.calls = calls
  return model


def test_a_good_draft_is_accepted_in_one_round():
  model = scripted(GOOD)
  result = draft("Move 50 uL from A1 to A2.", model)
  assert result.ok and result.rounds == 1
  assert result.checked.protocol.notes == ["Assumed a Corning 96-well plate; the text did not name one."]
  system, user = model.calls[0]
  assert system["role"] == "system" and "Cor_96_wellplate_360ul_Fb" in system["content"]
  assert "Move 50 uL from A1 to A2." in user["content"]


def test_yaml_is_pulled_out_of_a_chatty_reply():
  assert extract_yaml("Here you go:\n```yaml\n" + GOOD + "```\nHope that helps.") == GOOD
  assert extract_yaml("Sure.\n\n" + GOOD) == GOOD


def test_problems_are_sent_back_and_the_fix_is_accepted():
  model = scripted(BAD, GOOD)
  result = draft("Move 50 uL from A1 to A2.", model)
  assert result.ok and result.rounds == 2
  second_request = model.calls[1]
  assert second_request[-2] == {"role": "assistant", "content": BAD}
  assert "takes 500 uL from plate/A1, which holds 100 uL" in second_request[-1]["content"]


def test_a_draft_that_never_checks_out_is_refused():
  model = scripted(BAD, "not: [valid", BAD)
  result = draft("Move 50 uL from A1 to A2.", model, max_rounds=3)
  assert not result.ok and result.rounds == 3
  assert result.problems
  assert len(model.calls) == 3


def test_catalogue_lists_plates_with_shape_and_capacity():
  catalogue = labware_catalogue()
  assert "Cor_96_wellplate_360ul_Fb: 96 wells (8 rows x 12 columns), 360 uL each" in catalogue
  assert len(catalogue.splitlines()) > 40


def test_command_model_pipes_the_conversation_through_a_command(tmp_path):
  script = tmp_path / "model.py"
  script.write_text("import sys\nprompt = sys.stdin.read()\nprint('GOT', len(prompt), '[user]' in prompt)\n")
  reply = command_model(f"{sys.executable} {script}")([{"role": "user", "content": "hello"}])
  assert reply.startswith("GOT") and reply.strip().endswith("True")
  failing = tmp_path / "failing.py"
  failing.write_text("import sys; sys.exit(3)")
  with pytest.raises(ModelError):
    command_model(f"{sys.executable} {failing}")([{"role": "user", "content": "x"}])


@pytest.fixture
def stub_api():
  """A local server that records what it is sent and answers like each API does."""
  seen = []

  class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
      body = json.loads(self.rfile.read(int(self.headers["content-length"])))
      seen.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
      if self.path == "/v1/messages":
        reply = {"content": [{"type": "text", "text": GOOD}]}
      elif self.path == "/v1/chat/completions":
        reply = {"choices": [{"message": {"role": "assistant", "content": GOOD}}]}
      else:
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"no such path")
        return
      data = json.dumps(reply).encode()
      self.send_response(200)
      self.send_header("content-type", "application/json")
      self.send_header("content-length", str(len(data)))
      self.end_headers()
      self.wfile.write(data)

    def log_message(self, *args):
      pass

  server = HTTPServer(("127.0.0.1", 0), Handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_port}", seen
  server.shutdown()


def test_anthropic_model_request_and_reply(stub_api):
  url, seen = stub_api
  model = anthropic_model("some-model", api_key="test-key", base_url=url)
  result = draft("Move 50 uL from A1 to A2.", model)
  assert result.ok
  sent = seen[0]
  assert sent["path"] == "/v1/messages"
  assert sent["headers"]["x-api-key"] == "test-key" and sent["headers"]["anthropic-version"] == "2023-06-01"
  assert sent["body"]["model"] == "some-model"
  assert "RULES" in sent["body"]["system"]
  assert [m["role"] for m in sent["body"]["messages"]] == ["user"]


def test_openai_compatible_model_request_and_reply(stub_api):
  url, seen = stub_api
  model = openai_model("some-model", api_key="test-key", base_url=url + "/v1")
  assert draft("Move 50 uL from A1 to A2.", model).ok
  sent = seen[0]
  assert sent["path"] == "/v1/chat/completions"
  assert sent["headers"]["authorization"] == "Bearer test-key"
  assert [m["role"] for m in sent["body"]["messages"]] == ["system", "user"]


def test_api_errors_are_reported_plainly(stub_api):
  url, _ = stub_api
  with pytest.raises(ModelError, match="answered 404"):
    openai_model("m", api_key="k", base_url=url + "/wrong")([{"role": "user", "content": "x"}])


def test_anthropic_model_needs_a_key(monkeypatch):
  monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
  with pytest.raises(ModelError, match="ANTHROPIC_API_KEY"):
    anthropic_model("some-model")


def test_draft_command(tmp_path, capsys):
  reply = tmp_path / "reply.yaml"
  reply.write_text(GOOD)
  notes = tmp_path / "notes.txt"
  notes.write_text("Move 50 uL from A1 to A2.")
  out = tmp_path / "protocol.yaml"
  code = main(
    ["draft", str(notes), "-o", str(out), "--model-command", f"{sys.executable} -c \"print(open(r'{reply}').read())\""]
  )
  printed = capsys.readouterr().out
  assert code == 0, printed
  assert out.read_text().strip() == GOOD.strip()
  assert "A model wrote this file" in printed
  assert main(["draft", str(notes), "-o", str(out)]) == 1
  capsys.readouterr()


def test_command_model_reports_an_error_printed_on_stdout():
  # some tools, the claude CLI among them, print their error on stdout and leave stderr empty
  with pytest.raises(ModelError, match="not signed in"):
    command_model(f"{sys.executable} -c \"print('not signed in'); raise SystemExit(1)\"")([{"role": "user", "content": "x"}])


def test_draft_keeps_the_problems_found_after_each_round():
  replies = iter(["steadyhand: 0.1\nname: x\n", GOOD])
  result = draft("anything", lambda messages: next(replies))
  assert result.ok and result.rounds == 2
  assert len(result.history) == 2 and result.history[0] and not result.history[1]


def test_the_catalogue_offers_only_plates_the_deck_can_hold_and_the_guide_examples_run():
  import asyncio

  from steadyhand.intake import GUIDE, _problems_of, labware_catalogue
  from steadyhand.planner import plan, rehearse_plan

  offered = labware_catalogue()
  assert "Cor_96_wellplate_360ul_Fb:" in offered and "thermo_AB_96_wellplate_300ul_Vb_MicroAmp:" in offered
  first = GUIDE.split("EXAMPLE 1")[1].split("\n", 1)[1].split("\nEXAMPLE 2")[0]
  second = GUIDE.split("EXAMPLE 2")[1].split("\n", 1)[1]
  for text in (first, second):
    checked, problems = _problems_of(text, None)
    assert not problems, problems
    assert asyncio.run(rehearse_plan(plan(checked))).ok


NORMALIZE = """steadyhand: 0.1
name: Normalize DNA
labware:
  stock:      {type: Azenta4titudeFrameStar_96_wellplate_200ul_Vb}
  normalized: {type: Azenta4titudeFrameStar_96_wellplate_200ul_Vb}
  reservoir:  {type: nest_12_troughplate_15000uL_Vb}
liquids:
  water: {in: reservoir/A1, volume: 4 mL}
  dna:   {in: stock/A1:D1, volume: 60 uL}
samples: {file: readings.csv, labware: stock, well: Well, concentration: "ng per uL", unit: ng/uL}
steps:
  - normalize: {from: stock, to: normalized, diluent: reservoir/A1, target: 20 ng/uL, final_volume: 50 uL}
"""


def test_a_samples_file_is_described_to_the_model_and_read_by_steadyhand(tmp_path):
  from steadyhand.intake import describe_samples

  table = tmp_path / "readings.csv"
  table.write_text("Well,ng per uL,note\nA1,80\nB1,40\nC1,100\nD1,25\n")
  said = describe_samples(table, rows=2)
  assert "readings.csv" in said and "4 rows" in said and "Well, ng per uL, note" in said
  assert "A1, 80" in said and "C1, 100" not in said  # a few rows to read the columns by, not the data

  seen = []

  def model(messages):
    seen.append(messages[1]["content"])
    return NORMALIZE

  result = draft("Normalize my four preps to 20 ng/uL in 50 uL.", model, samples=table)
  assert result.ok, result.problems
  assert "A samples file is offered with this text" in seen[0]
  volumes = {str(m.source): m.volume for m in result.checked.moves if m.kind == "transfer" and m.source.labware == "stock"}
  assert volumes == {"stock/A1": 12.5, "stock/B1": 25.0, "stock/C1": 10.0, "stock/D1": 40.0}


def test_the_guide_describes_normalize_and_the_samples_section():
  assert "- normalize: {from: <labware>, to: <labware>, diluent: <one well>" in GUIDE
  assert "samples:" in GUIDE and "never copy concentrations into the protocol" in GUIDE


def test_cli_wants_the_protocol_written_next_to_its_samples_file(tmp_path, capsys):
  table = tmp_path / "data" / "readings.csv"
  table.parent.mkdir()
  table.write_text("Well,ng per uL\nA1,80\nB1,40\nC1,100\nD1,25\n")
  notes = tmp_path / "notes.txt"
  notes.write_text("Normalize to 20 ng/uL in 50 uL.")
  script = tmp_path / "model.py"
  script.write_text("import sys\nsys.stdin.read()\nprint(" + repr(NORMALIZE) + ")\n")
  command = ["draft", str(notes), "--samples", str(table), "--model-command", f"{sys.executable} {script}"]
  assert main(command + ["-o", str(tmp_path / "protocol.yaml")]) == 1
  assert "write it next to" in capsys.readouterr().out
  assert main(command + ["-o", str(table.parent / "protocol.yaml")]) == 0
  assert main(["rehearse", str(table.parent / "protocol.yaml"), "--no-render", "--out", str(tmp_path / "out")]) == 0


def test_the_same_file_sent_again_ends_the_drafting_and_hands_the_problem_over(tmp_path, capsys):
  overflow = BAD  # the text itself asks for more than the well holds
  asked = []

  def model(messages):
    asked.append(messages[-1]["content"])
    return overflow

  result = draft("anything", model, max_rounds=5)
  assert not result.ok and result.left_for_a_person and result.rounds == 2 and len(asked) == 2
  assert "send the same file again instead" in asked[1]

  notes = tmp_path / "notes.txt"
  notes.write_text("fill the wells past the brim")
  script = tmp_path / "model.py"
  script.write_text("import sys\nsys.stdin.read()\nprint(" + repr(overflow) + ")\n")
  assert main(["draft", str(notes), "-o", str(tmp_path / "p.yaml"), "--model-command", f"{sys.executable} {script}"]) == 1
  assert "The model kept the file as it is" in capsys.readouterr().out


def tiny_pdf(path, pages):
  """A PDF with one line of plain text per page, written by hand so the test needs no PDF writer."""
  objects = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
  kids = []
  for text in pages:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET" if text else ""
    objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objects.append(
      f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objects)} 0 R "
      "/Resources << /Font << /F1 3 0 R >> >> >>"
    )
    kids.append(f"{len(objects)} 0 R")
  objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
  out, offsets = "%PDF-1.4\n", []
  for number, body in enumerate(objects, start=1):
    offsets.append(len(out))
    out += f"{number} 0 obj\n{body}\nendobj\n"
  start = len(out)
  out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
  out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
  path.write_bytes(out.encode("latin-1"))


def test_a_pdf_is_read_page_by_page_and_pages_can_be_chosen(tmp_path):
  from steadyhand.intake import SourceError, pages_from, read_source

  manual = tmp_path / "manual.pdf"
  tiny_pdf(manual, ["Kit contents and storage", "Add 50 uL reagent to each well", "", "Troubleshooting"])
  everything = read_source(manual)
  assert everything.count("[page ") == 3 and "[page 2]\nAdd 50 uL reagent to each well" in everything
  assert read_source(manual, "2") == "[page 2]\nAdd 50 uL reagent to each well"
  assert "Kit contents" in read_source(manual, "1-2") and "Troubleshooting" not in read_source(manual, "1-2")
  assert pages_from("3-5, 8,4", 9) == [3, 4, 5, 8]
  with pytest.raises(SourceError, match="not in a document of 4 pages"):
    read_source(manual, "4-6")
  with pytest.raises(SourceError, match="write them like 3-5,8"):
    read_source(manual, "two")
  with pytest.raises(SourceError, match="scanned PDF needs OCR"):
    read_source(manual, "3")
  notes = tmp_path / "notes.txt"
  notes.write_text("plain notes")
  assert read_source(notes) == "plain notes"
  with pytest.raises(SourceError, match="only applies to a PDF"):
    read_source(notes, "1")


def test_a_long_pdf_is_refused_until_pages_are_named(tmp_path):
  from steadyhand.intake import MAX_SOURCE, SourceError, read_source

  manual = tmp_path / "long.pdf"
  tiny_pdf(manual, ["x" * 900] * (MAX_SOURCE // 900 + 2))
  with pytest.raises(SourceError, match="name the pages with the protocol on them"):
    read_source(manual)
  assert read_source(manual, "1").startswith("[page 1]")


def test_cli_drafts_from_a_pdf(tmp_path, capsys):
  manual = tmp_path / "manual.pdf"
  tiny_pdf(manual, ["Storage", "Move 50 uL from A1 to A2"])
  script = tmp_path / "model.py"
  script.write_text("import sys\nseen = sys.stdin.read()\nassert '[page 2]' in seen and 'Storage' not in seen\nprint(" + repr(GOOD) + ")\n")
  command = ["draft", str(manual), "--pages", "2", "-o", str(tmp_path / "p.yaml"), "--model-command", f"{sys.executable} {script}"]
  assert main(command) == 0
  assert "read 33 characters from" in capsys.readouterr().out
  assert main(["draft", str(manual), "--pages", "9", "-o", str(tmp_path / "p.yaml"), "--model-command", "true"]) == 1
  assert "not in a document of 2 pages" in capsys.readouterr().out


def test_the_volume_that_covers_a_tip_is_only_given_where_the_well_shape_is_known():
  import warnings

  import pylabrobot.resources as resources

  from steadyhand.intake import _volume_to_cover

  with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    flat = resources.Cor_96_wellplate_360ul_Fb(name="flat").get_item("A1")
    tapered = resources.nest_12_troughplate_15000uL_Vb(name="trough").get_item("A1")
  # 1 mm in a round flat well 6.86 mm across is 37 uL, given rounded up to two figures.
  assert 30 < _volume_to_cover(flat, 1.0) <= 40 and _volume_to_cover(flat, 1.0) % 1 == 0
  assert _volume_to_cover(tapered, 1.0) is None  # its floor is not known on a PyLabRobot deck


@pytest.mark.parametrize(
  "robot, labware",
  [
    ("", "nest_12_troughplate_15000uL_Vb"),
    ("", "nest_1_troughplate_195000uL_Vb"),
    ("", "Cor_96_wellplate_360ul_Fb"),
    ("opentrons-flex", "nest_12_reservoir_15ml"),
    ("opentrons-flex", "nest_1_reservoir_195ml"),
    ("opentrons-flex", "nest_96_wellplate_100ul_pcr_full_skirt"),
    ("opentrons-ot2", "corning_96_wellplate_360ul_flat"),
  ],
)
def test_what_the_labware_list_calls_out_of_reach_is_what_the_rehearsal_enforces(robot, labware):
  from steadyhand import opentrons_robots
  from steadyhand.intake import labware_catalogue, rehearsal_problems
  from steadyhand.protocol import check, loads

  if not opentrons_robots.opentrons_installed():
    pytest.skip("the shapes come from Opentrons' labware definitions")
  line = next(line for line in labware_catalogue(robot).splitlines() if line.startswith(labware + ":"))
  reach = float(re.search(r"last ([\d.]+) uL out of reach", line).group(1))
  plate = "corning_96_wellplate_360ul_flat" if robot else "Cor_96_wellplate_360ul_Fb"

  def stopped(volume, draw=2.0):
    text = (
      "steadyhand: 0.1\nname: reach\n" + (f"robot: {robot}\n" if robot else "")
      + f"labware:\n  source: {{type: {labware}}}\n  plate: {{type: {plate}}}\n"
      + f"liquids:\n  buffer: {{in: source/A1, volume: {volume:g} uL}}\n"
      + f"steps:\n  - transfer: {{from: source/A1, to: plate/A12, volume: {draw:g} uL}}\n"
    )
    return rehearsal_problems(check(loads(text)), robot)

  assert stopped(reach + 2) == []  # with that much left after the draw, the tip stays in the liquid
  low = stopped(reach * 0.8)  # less than that to start with: the tip is above the liquid
  assert len(low) == 1 and "draws air" in low[0].message and f"about {reach:g} uL" in low[0].message
  if reach <= 100:  # a plate well: one draw can take it from covered to well below the tip
    short = stopped(reach * 1.5, reach)  # starts covered, ends below the tip, and the liquid is kept
    assert len(short) == 1 and "of what it moves on is air" in short[0].message
    assert f"about {reach:g} uL left in it after the draw" in short[0].message


def test_what_the_text_left_open_is_listed_apart_from_the_notes():
  from steadyhand.protocol import check, loads

  text = """
steadyhand: 0.1
name: choices
notes: ["The vortex step was left out."]
chose: ["The text gives no number of samples; 8 in column 1 were chosen.", "Protocol 1 of three was written."]
labware:
  plate: {type: Cor_96_wellplate_360ul_Fb}
liquids:
  water: {in: plate/A1, volume: 100 uL}
steps:
  - transfer: {from: plate/A1, to: plate/A2, volume: 50 uL}
"""
  checked = check(loads(text))
  assert checked.ok and checked.protocol.chose[1] == "Protocol 1 of three was written."
  report = checked.report()
  assert "  note: The vortex step was left out." in report
  assert "  chose: The text gives no number of samples; 8 in column 1 were chosen." in report


def test_the_guide_covers_plates_with_fewer_than_eight_rows():
  from steadyhand.intake import GUIDE

  assert "on a plate with fewer\n  than eight rows 8 with their replicates, from A1 down each column in turn" in GUIDE
  assert '"in duplicate or triplicate"' in GUIDE and "the one it gives first, or the next where the first" in GUIDE
  assert "500 uL in a 24-well, 1 mL in a 12-well, 2 mL in a\n  6-well" in GUIDE
  assert "a dilution of 1:50 in the well is one part in 50 of what the well then holds" in GUIDE
  assert '"prepare 3 mL per well"' in GUIDE and "one sentence, under 200 characters" in GUIDE
  assert "are a list of wells and\n  ranges, taken in the order written: [plate_1/A1:D6, plate_2/A1:D6, plate_3/A1:B2]" in GUIDE
  assert "procedures that follow one another in one\n  assay" in GUIDE and "is passed over." in GUIDE
  assert "A timed incubation at that temperature is a\n  pause all the same, however short." in GUIDE
  assert "is made by a person before the run and starts on the deck ready to use" in GUIDE
  assert "A standard series and dilutions of the samples are the robot's" in GUIDE
  assert '"freshly prepared", "do not store"' in GUIDE and "or before the first one once the assay has begun" in GUIDE


def test_the_guide_settles_what_the_eighteenth_set_left_open():
  from steadyhand.intake import GUIDE, guide_for

  for guide in (GUIDE, guide_for("opentrons-flex"), guide_for("opentrons-ot2")):
    flat = " ".join(guide.split())
    # A mix a numbered step makes is the robot's, also when the text wants it fresh.
    assert "is made on the deck at that step, in the text's proportions" in flat
    assert "made at that step, it is" in flat and "a dried vial that has to be dissolved, is a person's" in flat
    assert "A reagent that a person makes and not the robot" in flat
    # A kit's contents are not what stands on the deck.
    assert "what a kit's list of contents says a vial or bottle holds" in flat and "how many kits it takes" in flat
    # Wells asked for only under a condition; standards with no count.
    assert "only under a condition nothing in it settles" in flat and "or for the standards" in flat
    # A sample range made up to a total, an amount too small to pipette, sample preparation.
    assert "take half that total" in flat and "less than the smallest volume the robot pipettes" in flat
    assert "also where the text numbers it as the first step of the assay" in flat
    assert "DMSO and DMF do not" in flat and "once for each whole mix volume" in flat


def test_the_guide_says_how_much_each_deck_holds_and_the_planners_agree():
  import warnings

  from steadyhand import opentrons_robots as ot
  from steadyhand import planner
  from steadyhand.intake import GUIDE, guide_for
  from steadyhand.protocol import check, loads

  hamilton = planner.SITES * (planner.DECK_RAILS // planner.CARRIER_RAILS - 1) - 1
  assert f"- The deck holds {hamilton} plates and troughs beside the tips and the waste." in GUIDE
  assert "write the file for as many whole\n  plates as fit" in GUIDE
  for robot, profile in (("opentrons-flex", ot.FLEX), ("opentrons-ot2", ot.OT2)):
    assert f"- The deck holds {len(profile.slots) - 2} plates and reservoirs beside the tips and the waste." in guide_for(robot)

  def file_with(count):  # that many pieces of labware, every one used, and liquid thrown away
    plates = "".join(f"  plate_{n}: {{type: Cor_96_wellplate_360ul_Fb}}\n" for n in range(1, count))
    wells = ", ".join(f"plate_{n}/A1:H1" for n in range(1, count))
    return (
      f"steadyhand: 0.1\nname: a full deck\nlabware:\n{plates}  trough: {{type: nest_1_troughplate_195000uL_Vb}}\n"
      f"liquids:\n  buffer: {{in: trough/A1, volume: 100 mL}}\nsteps:\n"
      f"  - transfer: {{from: trough/A1, to: [{wells}], volume: 20 uL}}\n"
      f"  - transfer: {{from: [{wells}], to: waste, volume: all}}\n"
    )

  with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    assert planner.plan(check(loads(file_with(hamilton)))).ok
    assert not planner.plan(check(loads(file_with(hamilton + 1)))).ok
    if ot.opentrons_installed():
      for profile in (ot.FLEX, ot.OT2):
        assert ot.plan(check(loads(file_with(len(profile.slots) - 2))), profile).ok
        assert not ot.plan(check(loads(file_with(len(profile.slots) - 1))), profile).ok


def test_what_the_person_decides_is_sent_after_the_text_and_the_guide_says_it_outranks_the_defaults():
  from steadyhand.intake import GUIDE, draft, messages_for

  plain = messages_for("Add 50 uL of water to each sample.")
  decided = messages_for("Add 50 uL of water to each sample.", decided="  24 samples in columns 1 to 3; no DNase step ")
  assert plain[0] == decided[0]  # the guide is the same either way
  assert "THE PERSON ADDS" not in plain[1]["content"]
  assert decided[1]["content"].endswith("\nTHE PERSON ADDS\n24 samples in columns 1 to 3; no DNase step\n")
  assert "THE PERSON ADDS" in GUIDE and "the number of samples, when the text gives none: 8, in column 1" in GUIDE
  seen = []

  def model(messages):
    seen.append(messages[1]["content"])
    return "not yaml: ["

  draft("Add 50 uL of water.", model, max_rounds=1, decided="16 samples")
  assert seen[0].endswith("THE PERSON ADDS\n16 samples\n")


def test_only_the_ot2_guide_says_it_holds_two_pipettes():
  from steadyhand.intake import guide_for

  assert "holds two pipettes" in guide_for("opentrons-ot2")
  # its 300 uL pipette only has 200 uL tips: the guide has to say what the planner will do
  assert "1 to 20 uL, 20 to 200 uL and 100 to 1000 uL" in guide_for("opentrons-ot2")
  assert "no mix is over 200 uL" in guide_for("opentrons-ot2")
  assert "holds two pipettes" not in guide_for("opentrons-flex")
  assert "holds two pipettes" not in guide_for()
