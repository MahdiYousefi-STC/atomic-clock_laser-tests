import time

import numpy as np
import pytest
"""Automated acceptance tests for a 698 nm Strontium optical clock laser.

    test functions accept `laser` and `limits` as arguments:
    Pytest sees those parameter names, matches them to the `@pytest.fixture`
    functions in `conftest.py`, and injects them automatically.
"""

# ==============================================================================
# HELPER FUNCTIONS (Not tests themselves; called by tests)
# ==============================================================================
def assert_no_error(inst):
    """Query the SCPI error queue and fail the test if an error code != 0."""
    code, msg = inst.query("SYST:ERR?").split(",", 1)
    assert int(code) == 0, f"Instrument error: {code},{msg}"


def wait_for_lock(inst, timeout_s):
    """Poll `LOCK:STAT?` every 0.2 s until it returns '1' or times out."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if inst.query("LOCK:STAT?") == "1":
            return True
        time.sleep(0.2)
    return False

# note:
#pytest treats parameter names inside test_* functions and @pytest.fixture functions in a special way:
#Test functions (def test_power_setpoint(laser, limits, setpoint_mw):):
#pytest inspects the parameter names and looks for matching @pytest.fixture 
#functions (laser, limits) or @pytest.mark.parametrize labels (setpoint_mw) to inject automatically.

def test_identity(laser):
     """Verify communication and confirm we are talking to a ClockLaser."""
    assert "ClockLaser" in laser.query("*IDN?")


@pytest.mark.parametrize("setpoint_mw", [1.0, 5.0, 10.0])
def test_power_setpoint(laser, limits, setpoint_mw):
    """Verify optical output power settles within tolerance across 3 setpoints.

    `@pytest.mark.parametrize` runs this single function 3 separate times,
    once for each value in `[1.0, 5.0, 10.0]`.
    """
    laser.write(f"LASER:POW {setpoint_mw}")
    time.sleep(0.1)  #  Allow power loop to settle
    n = limits["power_avg_readings"]
    readback = np.mean([float(laser.query("LASER:POW?")) for _ in range(n)])
    assert readback == pytest.approx(setpoint_mw, rel=limits["power_tolerance_rel"])
    assert_no_error(laser)

#1. Evaluates the condition: Python runs wait_for_lock(...), which returns either True (locked) or False (timed out).
#2. If True: Python does nothing and moves on to the next line. The test passes this check.
#3. If False: Python raises an AssertionError exception and immediately stops the test, 
    #displaying custom string ("Laser did not lock within 10 s") as the failure reason.
def test_lock_acquisition(laser, limits):
    """Verify the laser locks to its reference cavity within the time limit."""
    laser.write("LOCK:STAT 1")
    #assert <condition>, <optional_error_message>
    assert wait_for_lock(laser, limits["lock_timeout_s"]), \
        f"Laser did not lock within {limits['lock_timeout_s']} s"


@pytest.mark.slow
def test_frequency_stability(laser, limits):
    """Measure beat-note frequency and verify Allan deviation meets spec.

    Marked `@pytest.mark.slow` so the system engineer(hopefully me!) can skip it during quick checks
    using `pytest -m "not slow"`.
    """
    laser.write("LOCK:STAT 1")
    assert wait_for_lock(laser, limits["lock_timeout_s"]), "No lock, cannot measure"
    # Collect N=200 beat-note frequency readings (in Hz) from the counter
    f = np.array([float(laser.query("COUN:FREQ?"))
                  for _ in range(limits["stability_samples"])])
    
    # Convert frequency fluctuations to dimensionless fractional frequency y(t)
    y = (f - f.mean()) / limits["nu0_hz"]             # fractional frequency
    # Compute overlapping/two-sample Allan deviation: sigma_y(tau)
    adev = np.sqrt(0.5 * np.mean(np.diff(y) ** 2))    # Allan deviation, tau = gate time
    assert adev < limits["adev_max"], f"ADEV {adev:.2e} exceeds {limits['adev_max']:.1e}"
