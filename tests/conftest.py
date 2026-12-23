import pytest


@pytest.fixture(autouse=True)
def no_ot2_environment_of_your_own(monkeypatch, tmp_path_factory):
  """What `steadyhand setup-ot2` has set up on this machine must not change what a test sees."""
  monkeypatch.setenv("STEADYHAND_HOME", str(tmp_path_factory.getbasetemp() / "no-steadyhand-home"))
