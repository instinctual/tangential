#!/usr/bin/env python3
"""Read emulator diagnostics or request its existing bootloader. No flashing."""
import argparse
import ctypes
import ctypes.util
import json
import struct

from knobx1_identity import is_emulator_identity


def string_descriptor(lib, handle, index):
    buffer = ctypes.create_string_buffer(128)
    size = lib.libusb_get_string_descriptor_ascii(handle, index, buffer, len(buffer))
    return buffer.raw[:size].decode("ascii", errors="replace") if size >= 0 else ""


def open_emulator(lib, ctx, requested_serial):
    devices = ctypes.POINTER(ctypes.c_void_p)()
    count = lib.libusb_get_device_list(ctx, ctypes.byref(devices))
    if count < 0:
        raise RuntimeError("Cannot enumerate USB devices")
    matches = []
    try:
        for index in range(count):
            device = devices[index]
            descriptor = ctypes.create_string_buffer(18)
            if lib.libusb_get_device_descriptor(device, descriptor) != 0:
                continue
            if struct.unpack_from("=HH", descriptor.raw, 8) != (0x04d8, 0xfa1a):
                continue
            handle = ctypes.c_void_p()
            if lib.libusb_open(device, ctypes.byref(handle)) != 0:
                raise RuntimeError("Cannot open an attached Element Mf to check its identity")
            manufacturer, product, serial = [
                string_descriptor(lib, handle, i) for i in descriptor.raw[14:17]
            ]
            if is_emulator_identity(manufacturer, product, serial) and (
                    requested_serial is None or serial == requested_serial):
                matches.append((handle, serial))
            else:
                lib.libusb_close(handle)
        if not matches:
            raise RuntimeError("No accessible KnobX1 emulator matches the selected serial")
        if len(matches) != 1:
            raise RuntimeError("Multiple knobs match. Select --serial or connect one at a time.")
        return matches.pop()
    finally:
        for handle, _ in matches:
            lib.libusb_close(handle)
        lib.libusb_free_device_list(devices, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "bootloader"))
    parser.add_argument("--serial", help="select one KnobX1 by its exact USB serial")
    args = parser.parse_args()
    lib = ctypes.CDLL(ctypes.util.find_library("usb-1.0"))
    pointer = ctypes.c_void_p
    lib.libusb_init.argtypes = [ctypes.POINTER(pointer)]
    lib.libusb_init.restype = ctypes.c_int
    lib.libusb_get_device_list.argtypes = [pointer, ctypes.POINTER(ctypes.POINTER(pointer))]
    lib.libusb_get_device_list.restype = ctypes.c_ssize_t
    lib.libusb_free_device_list.argtypes = [ctypes.POINTER(pointer), ctypes.c_int]
    lib.libusb_free_device_list.restype = None
    lib.libusb_get_device_descriptor.argtypes = [pointer, pointer]
    lib.libusb_open.argtypes = [pointer, ctypes.POINTER(pointer)]
    lib.libusb_get_string_descriptor_ascii.argtypes = [pointer, ctypes.c_uint8, pointer, ctypes.c_int]
    lib.libusb_get_string_descriptor_ascii.restype = ctypes.c_int
    lib.libusb_control_transfer.argtypes = [pointer, ctypes.c_uint8, ctypes.c_uint8,
        ctypes.c_uint16, ctypes.c_uint16, pointer, ctypes.c_uint16, ctypes.c_uint]
    lib.libusb_control_transfer.restype = ctypes.c_int
    lib.libusb_close.argtypes = [pointer]
    lib.libusb_exit.argtypes = [pointer]
    ctx = pointer()
    if lib.libusb_init(ctypes.byref(ctx)) != 0:
        raise RuntimeError("libusb initialization failed")
    handle = None
    try:
        handle, serial = open_emulator(lib, ctx, args.serial)
        if args.command == "status":
            buffer = ctypes.create_string_buffer(12)
            result = lib.libusb_control_transfer(handle, 0xc0, 0x54, 1, 0x5831, buffer, 12, 2000)
            if result != 12:
                raise RuntimeError("Diagnostic request failed: " + str(result))
            a, b, milliseconds, configured, pressed, revision, page = struct.unpack("<HHIBBBB", buffer.raw)
            print(json.dumps({"serial":serial,"gpio_a":hex(a),"gpio_b":hex(b),"uptime_ms":milliseconds,
                              "small_button_down":not bool(a & 0x80),"large_button_down":not bool(a & 0x8000),
                              "usb_configured":bool(configured),"debounced_large_button":bool(pressed),
                              "revision":revision,"page":page if revision >= 11 else None},indent=2))
        else:
            result = lib.libusb_control_transfer(handle, 0x40, 0x54, 0x424c, 0x5831, None, 0, 2000)
            if result not in (0, -4):
                raise RuntimeError("Bootloader request failed: " + str(result))
            print("Bootloader request sent; verify 1eaf:0003 before using any DFU tool.")
    finally:
        if handle:
            lib.libusb_close(handle)
        lib.libusb_exit(ctx)


if __name__ == "__main__":
    main()
