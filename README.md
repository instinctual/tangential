# Tangential

Public repository: [instinctual/tangential](https://github.com/instinctual/tangential), default branch `main`.

Tangential makes a Binepad KnobX1 act as an Element Mf transport panel. Firmware v0.12 alternates between Jog and fast scrubbing every time you tap the small button. One indicator lights for each page. Clockwise moves forward and counterclockwise moves backward on all four pages.

| Page | Behavior | Native Mf control |
| --- | --- | --- |
| 1 | Jog | Outer ring |
| 2 | Fast scrub | Trackball X, labelled Shuttle |
| 3 | Jog (same as page 1) | Outer ring |
| 4 | Fast scrub (same as page 2) | Trackball X, labelled Shuttle |

On every page, tap and release the large knob for Play or hold it for 300 ms for Stop. The small button wraps from page 4 to page 1. Power-on starts on page 1 and USB reconfiguration preserves the selected page. Page changes discard buffered motion from the previous page.

Pages 2 and 4 reproduce the real Mf's Shuttle-labelled control. Flame's shipped profile translates it to larger Jog steps. Scrubbing stops when you stop turning. Continuous playback-speed control was deferred after comparing the real panel. [Real Mf observations](artifacts/element-mf-20261118T201737Z/live-behavior/conclusion.json)

The device uses Flame's shipped Tangent profile, with no custom map, keyboard shortcut layer, or workstation bridge. All 37 Mf modes in the inspected 2027.2 default map use these controls consistently. Captures show native Tangent Transport and Play/Stop actions. The previous v0.11 layout was tested in Flare `2027.2.case26507689`. Earlier transport tests used Flame and Flare 2027.2.

For frame-by-frame review in Flare 2027.2.1, open the clip from the Timeline or its Fullscreen Player. In Batch Play, the real Element Mf's Play and Stop buttons worked, but turning the ring or rolling the trackball left the stopped playhead stationary. [Batch Play comparison](artifacts/diagnostics/batch-player-20261207T200659Z/findings.md)

Play is sent only after a short release. A hold sends Stop without first sending Play. These explicit gestures require no playback-state tracking. Both bottom RGB LEDs are set to `(2, 2, 2)` out of 255 per channel, under 1% PWM level. Levels 12 and 3 were too bright. Their color is written once at startup and remains steady.

An earlier Element Kb prototype established USB/Hub recognition and working rotation and large-button input. It is superseded because the default Kb profile maps those controls to grading parameters. The original KnobX1 application has been read back twice and preserved. See [HANDOFF.md](HANDOFF.md) for the installed firmware and test state.

The v0.12 hardware check verified both directions on each page and the full loop back to page 1 using the fresh knob's USB reports. [v0.12 firmware](artifacts/firmware-candidates/element-mf-v0.12/) · [Installation record](artifacts/knobx1-install-20261207T195359589353Z/installation.json) · [Physical page verification](artifacts/knobx1-install-20261207T195359589353Z/page-verification.json)

The earlier v0.11 layout used Jog, reversed Jog, fast scrub, and reversed fast scrub. [v0.11 firmware](artifacts/firmware-candidates/element-mf-v0.11/) · [v0.11 operator test](artifacts/hardware-test-element-mf-v0.11/operator-acceptance.json) · [Original four-page commit](https://github.com/instinctual/tangential/commit/60e5d67dad6c6e8bc4147c1b1ac30897f9a55f7e)

Build manifests describe the image at build time. Installation and verification records document subsequent hardware results. [v0.10 image](artifacts/firmware-candidates/element-mf-v0.10/) · [v0.5 transport verification](artifacts/hardware-test-element-mf-v0.5/verification.json)

## Build and test

Setup requires Linux x86_64, Python 3.12+, a native C compiler, Make, pkg-config, and libusb development headers. The hardware inspection CLI itself uses only Python's standard library.

```bash
make setup
make test
make firmware
```

`make setup` downloads checksum-pinned ARM compiler, USB-library, and DFU-tool sources into `.cache/` and builds the local dependencies. It installs no system packages. Sources and checksums are in [build-lock.json](build-lock.json).

`make test` runs Python protocol/command tests and native C tests for report encoding, jog scaling, quadrature direction, tap/hold boundaries, alternating pages and wraparound, indicators, button-release handling, descriptors, and USB reconfiguration. Recorded Kb and real Mf traffic provides offline fixtures.

`make firmware` produces `build/tangential-knobx1-element-mf.{bin,elf,json}`. It checks the application vectors, size, and DFU suffix. The linker reserves the existing bootloader at `0x08000000–0x08001fff`; the application starts at `0x08002000`. Build commands do not flash hardware.

### Numbered knobs

Ask the operator for the sticker number on the connected knob before each installation. Build that knob's image with `python3 scripts/build_firmware.py --label 1`, substituting its actual label. The binary and manifest are in `build/unit-1/`. The manifest records the label, USB serial and image checksum. The unnumbered `make firmware` image retains the shared development serial `99000101`.

After reboot, use `python3 scripts/emulator_control.py status --serial 1` for label 1. Verify the expected serial, revision 12 and configured USB. Earlier units share the same serial, so present them one at a time for assignment. Tangent Hub stores panel serials as decimal numbers.

Labels 1 through 6 have been programmed and verified. Hub automatically registered serials `3` through `6` in the same Element Mf slot when the knobs were connected in turn. [Numbered installation records](artifacts/hardware-test-element-mf-v0.12-rollout-20261208T021629872347Z/rollout-through-6.json)

## Inspect and capture

```bash
python3 scripts/inspect_knobx1.py inspect --output artifacts/baseline-NEW.json
python3 scripts/inspect_knobx1.py monitor --seconds 120 --output artifacts/inputs-NEW.jsonl
python3 scripts/summarize_usb_capture.py CAPTURE.pcap --output artifacts/decoded-NEW.json
```

Use fresh output filenames. The KnobX1 inspector applies to the original VIA/Vial firmware and permits only documented getters. Tangent Hub claims panel interfaces, so use passive Linux `usbmon` captures to observe their traffic. Select only the intended bus/device and coordinate movements on a disposable Flame setup. `scripts/summarize_tipc_capture.py` decodes captured native Hub/application traffic offline; it does not send controls.

## Firmware entry and recovery

`scripts/enter_knobx1_bootloader.py` is a separate state-changing tool: it uses Vial's physical-unlock flow and then requests the existing bootloader. It checks the saved keyboard UID and requires the operator to hold the large knob. It has no flash-write, EEPROM-reset, or remapping command. A timed-out unlock may require a normal unplug/reconnect to cancel the volatile state.

The bootloader identifies as `1eaf:0003`; alternate setting 2 addresses `0x08002000`. The original application/settings bytes are preserved under `artifacts/research/firmware/`. Both independent 120 KiB reads match, but restoring them has not yet been tested. The bootloader itself is outside the backup.

The firmware has guarded vendor USB diagnostics and a bootloader request, accessed through `python3 scripts/emulator_control.py status` or `bootloader`. Diagnostics include the current page starting with revision 11. The helper checks the emulator manufacturer and serial before issuing a request and never flashes. Bootloader entry through this helper has worked repeatedly. Disconnecting USB at the knob for five seconds and reconnecting while holding the small button also worked. A short small-button release changes page. The separate two-second hold requests the bootloader and still needs a hardware check. Page indicators illuminate when USB is configured.

Tangent Hub can claim the emulator without a service restart. In this session, restarting Hub left Flare's old TCP connection in CLOSE-WAIT; the operator had to restart Flare. Plan any further Hub restart accordingly.

## Tangent connection troubleshooting

If the knob responds to `emulator_control.py status` but Flame ignores it, inspect `sudo ss -tnp '( sport = :64246 or dport = :64246 )'`. Autodesk background processes can retain an abandoned application's Tangent socket after exit or logout, leaving Hub routing controls to the old session. In the [recorded incident](artifacts/diagnostics/flame-connection-20261117T025606Z/resolution.json), closing the confirmed abandoned connection restored all three controls in Flame without restarting Hub or changing firmware. Identify current process owners before closing a connection; recorded ports are historical. See `HANDOFF.md` for the evidence and recovery details.

## Layout

- `src/firmware/`: STM32 application and linker script.
- `src/tangential/`: offline report and usbmon parsers.
- `scripts/`: inspection, build, setup, and bootloader-entry tools.
- `tests/`: offline Python and C tests.
- `artifacts/`: captures, baselines, recovery files, and vendor research.

The firmware links [libopencm3](https://github.com/libopencm3/libopencm3); its GPIO assignments follow the published [QMK KnobX1 definition](https://github.com/qmk/qmk_firmware/tree/master/keyboards/binepad/knobx1). Vendor source archives retain their original licenses.

