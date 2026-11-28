#!/usr/bin/env python3
"""Send programs from a .g1m file to a Casio fx-9750GII / fx-9860G over USB.

Unofficial FA-124 replacement. Speaks Casio's "Protocol 7.00" as documented by
the open-source Cahute project (https://cahuteproject.org).

Usage:
    python send_to_calc.py g1m/ALL.g1m          send every program in the file
    python send_to_calc.py g1m/QUAD.g1m --dry-run   show packets, no calculator needed

Needs:  pip install pyusb libusb-package   (on Windows also the WinUSB driver via Zadig)
"""
import argparse
import struct
import sys
import time

VENDOR_ID, PRODUCT_ID = 0x07CF, 0x6101

T_COMMAND, T_DATA, T_CHECK, T_ACK, T_NAK, T_TERM = 0x01, 0x02, 0x05, 0x06, 0x15, 0x18
CHUNK = 256  # raw bytes per data packet (conservative; works on all OS versions)


# ---------------------------------------------------------------- g1m reading
def read_g1m(path):
    """Return a list of (group, directory, name, datatype, data) from a g1m file."""
    raw = open(path, "rb").read()
    header = bytes(~b & 0xFF for b in raw[:32])
    if header[:8] != b"USBPower" or header[8] != 0xF3:
        sys.exit(f"{path}: not a main-memory .g1m file")
    count = struct.unpack(">H", header[30:32])[0]
    pos, files = 32, []
    while len(files) < count:
        group = raw[pos:pos + 16].rstrip(b"\0").decode()
        n = struct.unpack(">I", raw[pos + 16:pos + 20])[0]
        pos += 20
        for _ in range(n):
            directory = raw[pos:pos + 8].rstrip(b"\0").decode()
            name = raw[pos + 8:pos + 16].rstrip(b"\0").decode()
            datatype = raw[pos + 16]
            length = struct.unpack(">I", raw[pos + 17:pos + 21])[0]
            pos += 24
            files.append((group, directory, name, datatype, raw[pos:pos + length]))
            pos += length
    return files


# ---------------------------------------------------------- packet encoding
def hx(n, width=2):
    return f"{n:0{width}X}".encode()


def checksum(body):
    return hx((-sum(body)) & 0xFF)


def pad(data):
    """0x5C padding: escape bytes < 0x20 and backslash."""
    out = bytearray()
    for b in data:
        if b < 0x20:
            out += bytes([0x5C, b + 0x20])
        elif b == 0x5C:
            out += b"\x5C\x5C"
        else:
            out.append(b)
    return bytes(out)


def basic_packet(ptype, subtype):
    body = hx(subtype) + b"0"
    return bytes([ptype]) + body + checksum(body)


def extended_packet(ptype, subtype, data):
    data = pad(data)
    body = hx(subtype) + b"1" + hx(len(data), 4) + data
    return bytes([ptype]) + body + checksum(body)


def command_packet(code, overwrite, datatype, filesize, *params):
    p = [x.encode() for x in params] + [b""] * (6 - len(params))
    payload = hx(overwrite) + hx(datatype) + hx(filesize, 8) + b"".join(hx(len(x)) for x in p) + b"".join(p)
    return extended_packet(T_COMMAND, code, payload)


def data_packets(code, data):
    chunks = [data[i:i + CHUNK] for i in range(0, len(data), CHUNK)] or [b""]
    for i, c in enumerate(chunks, 1):
        yield extended_packet(T_DATA, code, hx(len(chunks), 4) + hx(i, 4) + c)


# ---------------------------------------------------------------- USB link
class Link:
    def __init__(self):
        try:
            import usb.core
            import usb.util
        except ImportError:
            sys.exit("pyusb is not installed. Run:  pip install pyusb libusb-package")
        backend = None
        try:  # bundled libusb binaries (needed on Windows, handy elsewhere)
            import libusb_package
            backend = libusb_package.get_libusb1_backend()
        except ImportError:
            pass
        try:
            dev = usb.core.find(idVendor=VENDOR_ID, idProduct=PRODUCT_ID, backend=backend)
        except usb.core.NoBackendError:
            sys.exit("libusb not found. Run:  pip install libusb-package")
        if dev is None:
            sys.exit("Calculator not found. Check the cable, and on the calculator\n"
                     "open LINK and press RECV (Receive) before running this.")
        try:
            if dev.is_kernel_driver_active(0):
                dev.detach_kernel_driver(0)
        except Exception:
            pass
        try:
            dev.set_configuration()
        except usb.core.USBError as e:
            sys.exit(f"Could not open the calculator ({e}).\n"
                     "On Windows, install the WinUSB driver for it with Zadig (see README).\n"
                     "On Linux, try running with sudo.")
        intf = dev.get_active_configuration()[(0, 0)]
        out_ep = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT)
        in_ep = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_IN)
        try:  # "enable Protocol 7" control request; harmless if not needed
            dev.ctrl_transfer(0x41, 0x01, 0, 0, None, 300)
        except Exception:
            pass
        self.dev, self.out_ep, self.in_ep, self.buf = dev, out_ep, in_ep, b""

    def _read(self, n, timeout=10000):
        while len(self.buf) < n:
            self.buf += bytes(self.in_ep.read(4096, timeout))
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def exchange(self, packet):
        """Send a packet and return the reply as (type, subtype, data)."""
        for attempt in range(3):
            self.out_ep.write(packet, 10000)
            head = self._read(4)
            ptype, subtype, ext = head[0], int(head[1:3], 16), head[3:4] == b"1"
            data = b""
            if ext:
                size = int(self._read(4), 16)
                data = self._read(size)
            self._read(2)  # checksum
            if ptype == T_NAK and subtype == 0x01:  # calculator asks for a resend
                continue
            return ptype, subtype, data
        sys.exit("Link error: the calculator kept rejecting a packet.")


class DryLink:
    """Prints packets instead of sending them, and pretends the calculator ACKs."""
    def exchange(self, packet):
        shown = packet if len(packet) < 120 else packet[:110] + b"..."
        print("  ->", shown)
        return T_ACK, 0, b""


# ---------------------------------------------------------------- main flow
def expect_ack(reply, what):
    ptype, subtype, _ = reply
    if ptype != T_ACK:
        reasons = {0x04: "generic error", 0x05: "memory full"}
        sys.exit(f"Calculator refused {what} (reply type {ptype:#x}, {reasons.get(subtype, f'code {subtype:02X}')}).")


def send_file(link, group, directory, name, datatype, data):
    reply = link.exchange(command_packet(0x25, 0x02, datatype, len(data), directory, name, group))
    if reply[0] == T_NAK and reply[1] == 0x02:  # "already exists, overwrite?"
        reply = link.exchange(basic_packet(T_ACK, 0x01))
    expect_ack(reply, f"program {name}")
    for pkt in data_packets(0x25, data):
        expect_ack(link.exchange(pkt), f"data for {name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("g1m", nargs="+", help=".g1m file(s) to send")
    ap.add_argument("--dry-run", action="store_true", help="print packets, don't use USB")
    args = ap.parse_args()

    files = [f for path in args.g1m for f in read_g1m(path)]
    link = DryLink() if args.dry_run else Link()

    expect_ack(link.exchange(basic_packet(T_CHECK, 0x00)), "the connection")
    print("Connected.")
    for group, directory, name, datatype, data in files:
        print(f"Sending {name} ({len(data)} bytes)...", flush=True)
        send_file(link, group, directory, name, datatype, data)
        time.sleep(0.05)
    try:
        link.exchange(basic_packet(T_TERM, 0x00))
    except Exception:
        pass
    print(f"Done: {len(files)} program(s) sent. Press EXIT on the calculator, then open PRGM.")


if __name__ == "__main__":
    main()
