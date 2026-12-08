"""USB identity shared by the numbered builds and emulator control tool."""

LEGACY_SERIAL = "99000101"
MANUFACTURER = "Tangential"
PRODUCT = "KnobX1 Element-Mf transport"


def serial_for_label(label):
    if type(label) is not int or not 1 <= label <= 0xffffffff or str(label) == LEGACY_SERIAL:
        raise ValueError("Use a positive 32-bit label distinct from the shared legacy serial")
    return str(label)


def is_emulator_identity(manufacturer, product, serial):
    if manufacturer != MANUFACTURER or product != PRODUCT:
        return False
    if not (serial.isascii() and serial.isdecimal() and 1 <= len(serial) <= 10):
        return False
    number = int(serial)
    return 0 < number <= 0xffffffff and str(number) == serial
