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

import gi
gi.require_version('Gio', '2.0')
from gi.repository import Gio, GLib
from loguru import logger

BUS_NAME = "io.FuriOS.Biomd"
ROOT_PATH = "/io/FuriOS/Biomd"
FACE_PATH = "/io/FuriOS/Biomd/Face"
FACE_IFACE = "io.FuriOS.Biomd.Face"

CALL_TIMEOUT_MS = 3000


class FaceManager:
    """Reports what biomd offers for face authentication.

    The bus policy admits root and the owner account, so these run from the
    app without a helper. Enrollment itself belongs to Settings; this only
    answers whether the hardware and a face are there to authenticate with.
    """

    def bus(self):
        """Returns the system bus, or None when it cannot be reached."""
        try:
            return Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        except GLib.Error as e:
            logger.error(f"Failed to reach the system bus: {e.message}")
            return None

    def check_face_supported(self):
        """Checks whether biomd offers a face module on this device."""
        bus = self.bus()
        if not bus:
            return False
        try:
            res = bus.call_sync(BUS_NAME, ROOT_PATH, BUS_NAME, "GetSupportedModules",
                                None, GLib.VariantType("(as)"),
                                Gio.DBusCallFlags.NONE, CALL_TIMEOUT_MS, None)
            return "Face" in res.unpack()[0]
        except GLib.Error as e:
            logger.warning(f"Failed to list biomd modules: {e.message}")
            return False

    def check_face_enrolled(self):
        """Checks whether a face is enrolled to authenticate against."""
        bus = self.bus()
        if not bus:
            return False
        try:
            res = bus.call_sync(BUS_NAME, FACE_PATH, "org.freedesktop.DBus.Properties",
                                "Get", GLib.Variant("(ss)", (FACE_IFACE, "FaceEnrolled")),
                                GLib.VariantType("(v)"),
                                Gio.DBusCallFlags.NONE, CALL_TIMEOUT_MS, None)
            return bool(res.unpack()[0])
        except GLib.Error as e:
            logger.warning(f"Failed to read FaceEnrolled: {e.message}")
            return False
