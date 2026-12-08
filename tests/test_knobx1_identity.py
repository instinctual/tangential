import ctypes
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from emulator_control import open_emulator
from knobx1_identity import LEGACY_SERIAL, MANUFACTURER, PRODUCT, is_emulator_identity, serial_for_label


class UsbDevices:
    """Only the libusb calls needed to select a handle, using synthetic descriptors."""

    def __init__(self, identities):
        self.identities = identities
        self.devices = (ctypes.c_void_p * len(identities))(*range(1, len(identities) + 1))
        self.closed = []

    def libusb_get_device_list(self, ctx, result):
        ctypes.cast(result, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0] = self.devices
        return len(self.devices)

    def libusb_free_device_list(self, devices, unref):
        pass

    def libusb_get_device_descriptor(self, device, data):
        struct.pack_into("=HH", data, 8, 0x04d8, 0xfa1a)
        data[14:17] = bytes((1, 2, 3))
        return 0

    def libusb_open(self, device, result):
        ctypes.cast(result, ctypes.POINTER(ctypes.c_void_p))[0] = device
        return 0

    def libusb_get_string_descriptor_ascii(self, handle, index, buffer, length):
        value = self.identities[handle.value - 1][index - 1].encode("ascii")
        buffer.value = value
        return len(value)

    def libusb_close(self, handle):
        self.closed.append(handle.value)


class KnobIdentityTests(unittest.TestCase):
    def test_numbered_and_legacy_serials(self):
        for label in (1, 2, 3, 12):
            serial = serial_for_label(label)
            self.assertTrue(serial.endswith(str(label)))
            self.assertTrue(is_emulator_identity(MANUFACTURER, PRODUCT, serial))
        self.assertTrue(is_emulator_identity(MANUFACTURER, PRODUCT, LEGACY_SERIAL))
        for serial in ("", "0", "01", "INSknob01", "-1", "4294967296", "１２"):
            self.assertFalse(is_emulator_identity(MANUFACTURER, PRODUCT, serial))
        for label in (0, -1, False, 1.5, int(LEGACY_SERIAL), 2**32):
            with self.assertRaises(ValueError):
                serial_for_label(label)

    def test_selection_among_real_and_numbered_panels(self):
        first, second = serial_for_label(1), serial_for_label(2)
        lib = UsbDevices([("Tangent Wave Ltd.", "element-Mf", "55024780"),
                          (MANUFACTURER, PRODUCT, first), (MANUFACTURER, PRODUCT, second)])
        handle, serial = open_emulator(lib, None, second)
        self.assertEqual((handle.value, serial), (3, second))
        self.assertEqual(lib.closed, [1, 2])
        with self.assertRaisesRegex(RuntimeError, "No accessible KnobX1"):
            open_emulator(lib, None, "55024780")

    def test_ambiguous_legacy_serials_require_isolating_one_knob(self):
        device = (MANUFACTURER, PRODUCT, LEGACY_SERIAL)
        for selected in (None, LEGACY_SERIAL):
            lib = UsbDevices([device, device])
            with self.assertRaisesRegex(RuntimeError, "Multiple knobs"):
                open_emulator(lib, None, selected)
            self.assertCountEqual(lib.closed, [1, 2])
