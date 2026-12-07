"""Software stand-in for a SCPI clock-laser controller 698 nm clock laser.

Mimics PyVISA (write, query) so tests cannot
tell it apart from real hardware. Behaviour lives in code; only the tunable
numbers come from config/limits.yaml.
"""
import random


class FakeClockLaser:
    """ultra-stable, narrow-linewidth laser used in optical atomic clocks
    to probe and drive specific "clock" transitions between energy states 
    in cooled atoms or ions."""
    def __init__(self, sim):
        """Initialize internal instrument state from YAML simulator settings."""
        self.sim = sim
        self.power = 0.0
        self.lock_req = 0
        self._polls = 0
        self.errors = []

    @property
    def locked(self):
        """Simulates locking delay: locks only after N=3 status polls."""
        return bool(self.lock_req) and self._polls > self.sim["lock_delay_polls"]

    def write(self, cmd):
        """Simulate PyVISA `inst.write(cmd)`: sends a command with no return value."""
        if cmd.startswith("LASER:POW "):
            # Parse target power (e.g., "LASER:POW 5.0" -> 5.0)
            self.power = float(cmd.split()[1])
        elif cmd.startswith("LOCK:STAT "):
            # Reset poll counter whenever a new lock state is commanded
            self.lock_req, self._polls = int(cmd.split()[1]), 0
        elif cmd == "*RST":
            # Standard SCPI Reset command: return instrument to safe defaults
            self.power, self.lock_req, self._polls = 0.0, 0, 0
        elif cmd == "*CLS":
            # Standard SCPI Clear Status command: empty the error queue
            self.errors.clear()
        elif cmd == "LASER:OUTP OFF":
            pass
        else:
            # Standard SCPI error code -113 for unrecognized commands
            self.errors.append(f'-113,"Undefined header: {cmd}"')

    def query(self, cmd):
        """Simulate PyVISA `inst.query(cmd)`: sends a command and returns a string."""
        if cmd == "*IDN?":
            return "ACME,ClockLaser-698,SN001,1.0"
        if cmd == "SYST:ERR?":
            # Pop the oldest error, or report 0,"No error" if empty
            return self.errors.pop(0) if self.errors else '0,"No error"'
        if cmd == "LASER:POW?":
            return f"{self.power + random.gauss(0, self.sim['power_noise_mw']):.4f}"
        if cmd == "LOCK:STAT?":
            self._polls += 1
            return "1" if self.locked else "0"
        if cmd == "COUN:FREQ?":
            # Frequency jitter drops dramatically once the laser is locked
            noise = (self.sim["beat_noise_locked_hz"] if self.locked
                     else self.sim["beat_noise_unlocked_hz"])
            return f"{self.sim['beat_nominal_hz'] + random.gauss(0, noise):.3f}"
        self.errors.append(f'-113,"Undefined header: {cmd}"')
        return ""
