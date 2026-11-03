# Copyright (C) 2026 alaraajavamma aki@urheiluaki.fi
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import subprocess

from tweak_flx1s.utils import logger, run_command


class ServiceSwitch:
    """The on/off state of one tweak's systemd user service.

    A switch is on when the unit is enabled, and when the feature keeps an
    enabled flag of its own, when that flag agrees. Both are written together
    from what the user asked for, so they cannot drift apart on their own.

    Whether the service is running right now is deliberately not part of it: a
    monitor that has nothing to do exits straight away, and a monitor that
    crashed is about to be restarted, so reading "active" back would make the
    switch flick itself off behind the user.
    """

    def __init__(self, unit, read_enabled=None, write_enabled=None,
                 prepare=None, cleanup=None):
        self.unit = unit
        self.read_enabled = read_enabled
        self.write_enabled = write_enabled
        self.prepare = prepare
        self.cleanup = cleanup

    def is_enabled(self):
        """Whether systemd will start the unit for this user at login."""
        try:
            return subprocess.call(
                ["systemctl", "--user", "is-enabled", "--quiet", self.unit]) == 0
        except Exception as e:
            logger.warning(f"Failed to read enablement of {self.unit}: {e}")
            return False

    def is_active(self):
        """Whether the unit is running, for display only, never for the switch."""
        try:
            return subprocess.call(
                ["systemctl", "--user", "is-active", "--quiet", self.unit]) == 0
        except Exception as e:
            logger.warning(f"Failed to read activity of {self.unit}: {e}")
            return False

    def is_on(self):
        if not self.is_enabled():
            return False

        if self.read_enabled is None:
            return True

        try:
            return bool(self.read_enabled())
        except Exception as e:
            logger.warning(f"Failed to read the config flag for {self.unit}: {e}")
            return False

    def turn_on(self, before_start=None):
        """Returns (on, detail). The config flag is set first so a service that
        reads it at startup sees the new value, and is put back if enabling
        fails, which keeps the switch from claiming something that is not true."""
        if self.write_enabled is not None:
            self.write_enabled(True)

        if self.prepare is not None:
            try:
                self.prepare()
            except Exception as e:
                logger.error(f"Failed to prepare {self.unit}: {e}")
                if self.write_enabled is not None:
                    self.write_enabled(False)
                return False, "could not be set up"

        run_command(f"systemctl --user enable {self.unit}", check=False)
        run_command("systemctl --user daemon-reload", check=False)

        if not self.is_enabled():
            logger.error(f"{self.unit} did not enable")
            if self.write_enabled is not None:
                self.write_enabled(False)
            return False, "could not be enabled"

        # Runs while the unit is enabled but not yet started, which is where
        # the data monitor enforces a limit that is already exceeded: doing it
        # here means this loop owns the alert and the daemon's first check
        # finds the work done instead of racing it.
        if before_start is not None:
            try:
                before_start()
            except Exception as e:
                logger.error(f"Failed to run the pre-start step for {self.unit}: {e}")

        run_command(f"systemctl --user start {self.unit}", check=False)
        return True, "on"

    def turn_off(self):
        """Returns (on, detail). Stopping is allowed to fail: a service that is
        already gone must not stop the disable that follows it, which is how a
        unit used to stay enabled behind a switch that read off."""
        run_command(f"systemctl --user stop {self.unit}", check=False)
        run_command(f"systemctl --user disable {self.unit}", check=False)
        run_command("systemctl --user daemon-reload", check=False)

        if self.is_enabled():
            logger.error(f"{self.unit} is still enabled after disabling it")
            return True, "could not be disabled"

        if self.write_enabled is not None:
            self.write_enabled(False)

        if self.cleanup is not None:
            try:
                self.cleanup()
            except Exception as e:
                logger.warning(f"Failed to clean up after {self.unit}: {e}")

        return False, "off"

    def apply(self, wanted_on, before_start=None):
        if wanted_on:
            return self.turn_on(before_start=before_start)
        return self.turn_off()

    def restart_if_on(self):
        """Picks up edited settings without starting a service the user has off:
        restart would start a disabled unit."""
        if not self.is_on():
            return

        run_command("systemctl --user daemon-reload", check=False)
        run_command(f"systemctl --user restart {self.unit}", check=False)
