from pathlib import Path

import pytest
import pyvisa
import yaml
"""Pytest configuration and shared fixtures.

How `conftest.py` works:
    Pytest automatically discovers any file named `conftest.py` in the test
    folder. Any hooks or `@pytest.fixture` functions defined here become
    available to ALL test files in the folder without needing `import` statements.
"""

from fake_instrument import FakeClockLaser
# CONFIG is the path to limits.yaml
# __file__ is the location of conftest.py itself (.../atomic-clock-tests/tests/conftest.py).
CONFIG = Path(__file__).resolve().parent.parent / "config" / "limits.yaml"

# custom command-line option (--resource) for pytest, allowing you to switch 
# between your simulated instrument and real hardware without changing your test code.
def pytest_addoption(parser):
    """Register a custom `--resource` CLI flag for pytest.

    Usage:
        `pytest` -> uses FakeClockLaser simulator
        `pytest --resource "TCPIP0::192.168.1.50::5025::SOCKET"` -> uses real hardware
    """
    parser.addoption("--resource", default=None,
                     help="VISA address; omit to use the built-in simulator")

@pytest.fixture(scope="session")
def config():
    """Load `limits.yaml` once per entire test session and return as a dict."""
    with open(CONFIG) as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def limits(config):
    """Extract only the `limits` sub-dictionary from `config`."""
    return config["limits"]

# checks whether the --resource flag is passed. 
#Flag given (pytest --resource "TCPIP0::192.168.1.50::5025::SOCKET"):
#This function picks the content of config dic under the limit?
#Flag absent: addr is None, so the fixture builds FakeClockLaser, passing it the "simulator" numbers from the YAML.
# function laser(request, config): 1. request gives you the address discussed above, and config is a dictionary
# created using info in the Yaml file
@pytest.fixture(scope="session")
def laser(request, config):
    """Provide either a simulated or physical clock laser to the tests.

    Everything BEFORE `yield` runs during test setup.
    Everything AFTER `yield` runs during teardown (even if a test fails).
    """
    addr = request.config.getoption("--resource")
    # Mode 1: Software Simulator (no --resource flag passed)
    if addr is None:
        yield FakeClockLaser(config["simulator"])
        return
    # Mode 2: Physical Hardware via PyVISA
    rm = pyvisa.ResourceManager()
    # Wait up to 5000 ms (5 s) for instrument replies
    # Strip trailing newline from instrument responses
    # Append newline to every command sent
    inst = rm.open_resource(addr, timeout=5000,
                            read_termination="\n", write_termination="\n")
    # Put hardware into a known clean state before testing
    inst.write("*RST")
    inst.write("*CLS")
    try:
        yield inst
    finally:  # safe state even if a test blew up
        # Safe teardown: always unlock and disable laser emission when tests finish
        inst.write("LOCK:STAT 0")
        inst.write("LASER:OUTP OFF")
        inst.close()
        rm.close()
