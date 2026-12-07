# Atomic clock laser: PyVISA + pytest example

Example test for a clock-laser subsystem (698 nm, Sr-type) with lock
controller and frequency counter, talking SCPI through PyVISA. Runs against a
built-in simulator by default, or against real hardware with `--resource`.

## Layout

```
config/limits.yaml        spec limits + simulator parameters (data)
tests/fake_instrument.py  simulated SCPI instrument (behaviour)
tests/conftest.py         fixtures: config, limits, laser (simulator or real)
tests/test_clock_laser.py the tests
pytest.ini                markers, test path
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
pytest -v                                   # simulator, all tests
pytest -v -m "not slow"                     # skip the stability test
pytest -v --resource "TCPIP0::192.168.1.50::5025::SOCKET" --junitxml=report.xml
```

## Tests

| Test | Checks |
|---|---|
| `test_identity` | device answers and is the expected model |
| `test_power_setpoint` | setpoint vs averaged readback, no error in queue |
| `test_lock_acquisition` | lock within the timeout |
| `test_frequency_stability` | Allan deviation below the limit |

Limits live in `config/limits.yaml`. Command strings (`LASER:POW`, `LOCK:STAT`,
`COUN:FREQ`) are placeholders: adapt them to your instrument's manual.
