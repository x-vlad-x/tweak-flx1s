# Copyright (C) 2026 Vladislav Shadiuk xvladx@protonmail.com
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
"""Standalone predecessors of integrated services.

Both versions would act on the same processes or audio streams, so the
integrated service must not be enabled while the standalone one runs.
"""
import subprocess

from tweak_flx1s.const import SERVICE_OFFLINE_PAUSE, SERVICE_RINGTONE

STANDALONE_UNITS = {
    SERVICE_OFFLINE_PAUSE: "offline-pause.service",
    SERVICE_RINGTONE: "ringtone-volume.service",
}

STANDALONE_HINT = ("Stop the standalone version before enabling the integrated "
                   "service. See /usr/share/doc/tweak-flx1s/.")


class StandaloneServiceRunning(RuntimeError):
    pass


def standalone_running(unit):
    """The active standalone unit that conflicts with unit, or None."""
    legacy = STANDALONE_UNITS.get(unit)
    if legacy is None:
        return None
    try:
        active = subprocess.run(["systemctl", "--user", "is-active", "--quiet", legacy],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return None
    return legacy if active else None


def refuse_while_standalone_runs(unit):
    """A ServiceSwitch prepare step: fails before enabling unit when needed."""
    def prepare():
        legacy = standalone_running(unit)
        if legacy is not None:
            raise StandaloneServiceRunning(f"{legacy} is running. {STANDALONE_HINT}")
    return prepare
