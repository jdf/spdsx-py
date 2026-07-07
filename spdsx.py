"""
spdsx.py — minimal driver for talking to a Roland SPD-SX PRO over its
USB CDC-ACM serial port using the confirmed DT1 protocol.

Confirmed from live captures:
  frame:    F0 41 10 00 00 00 00 16 12 <6-byte addr> <data...> <cksum> F7
  cmd 0x12: DT1 (write data to address)
  checksum: (128 - (sum(addr+data) mod 128)) & 0x7F      [verified]
  model id: 00 00 00 00 16   device id: 10

  kit num:  value=(kit-1); data = [value>>4, value&0x0F]  [verified 3..200]

NEXT: learn per-parameter addresses (pad link, layer type, level, wave
assign, ...) by changing ONE thing in the app and capturing its DT1 write.
Each new address just gets a helper method like select_kit() below.
"""

import serial  # pyserial;  pip install pyserial

DEVICE_ID = 0x10
MODEL_ID = [0x00, 0x00, 0x00, 0x00, 0x16]
DT1 = 0x12
RQ1 = 0x11


def checksum(body):
    """Roland checksum over address+data bytes. Verified against captures."""
    return (128 - (sum(body) % 128)) & 0x7F


def dt1(address, data):
    """Build a DT1 write message. address+data are lists of 7-bit ints."""
    body = list(address) + list(data)
    return bytes([0xF0, 0x41, DEVICE_ID] + MODEL_ID + [DT1]
                 + body + [checksum(body), 0xF7])


def encode_kit(kit):
    """Kit number (1-200) -> two data bytes.
    Confirmed: value=(kit-1), high=value>>4, low=value&0x0F.
    Verified against captures: kit3->00 02, 128->07 0f, 200->0c 07."""
    if not 1 <= kit <= 200:
        raise ValueError("kit must be 1-200")
    v = kit - 1
    return [(v >> 4) & 0x7F, v & 0x0F]


# Address of the "current kit" select parameter, from captures.
KIT_SELECT_ADDR = [0x00, 0x00, 0x00, 0x00, 0x00, 0x00]


class SPDSX:
    def __init__(self, port="/dev/cu.usbmodem113101", baud=115200, settle=0.3):
        # Open the CDC-ACM port in a fully raw configuration. macOS cu.* ttys
        # otherwise apply flow control / modem-line behavior that can swallow
        # or reorder bytes of a binary SysEx stream.
        import time
        self.ser = serial.Serial()
        self.ser.port = port
        self.ser.baudrate = baud          # CDC ignores baud, but set a sane value
        self.ser.bytesize = serial.EIGHTBITS
        self.ser.parity = serial.PARITY_NONE
        self.ser.stopbits = serial.STOPBITS_ONE
        # no software flow control (F7/etc safe)
        self.ser.xonxoff = False
        self.ser.rtscts = False         # no hardware flow control
        self.ser.dsrdtr = False
        self.ser.timeout = 0.2
        self.ser.write_timeout = 1.0
        self.ser.open()
        try:
            self.ser.dtr = True           # some CDC firmwares gate on DTR/RTS
            self.ser.rts = True
        except Exception:
            pass
        self.ser.reset_input_buffer()
        self.ser.reset_output_buffer()
        # let the line settle before first write
        time.sleep(settle)

    def write_param(self, address, data):
        self.ser.write(dt1(address, data))
        self.ser.flush()                  # push it out now, don't buffer

    def read_reply(self, timeout=0.3):
        """Read whatever the device sends back (for diagnostics)."""
        import time
        self.ser.timeout = timeout
        end = time.time() + timeout
        buf = b""
        while time.time() < end:
            chunk = self.ser.read(64)
            if chunk:
                buf += chunk
            elif buf:
                break
        return buf

    def select_kit(self, kit):
        self.write_param(KIT_SELECT_ADDR, encode_kit(kit))

    def set_pad_link(self, kind, index, group):
        """Assign a pad or trigger to a pad-link group in the CURRENT kit.
        kind: 'pad' (index 1-9) or 'trig' (index 1-8). group: link-group number."""
        self.write_param(pad_link_addr(kind, index), [group & 0x7F])

    def close(self):
        self.ser.close()


# ---- pad-link addressing (decoded from captures) -----------------------
# addr = 07 0e <object> <param> ; data = group number (literal)
#   object: pad N = 0x1F+N (verified pad7=0x26); trig N = 0x28+N (verified trig6/7)
#   param : 0x0C for triggers, 0x0D for pads (the pad-link-group field)
PAD_LINK_PREFIX = [0x07, 0x0E]


def pad_link_addr(kind, index):
    if kind == "pad":
        if not 1 <= index <= 9:
            raise ValueError("pad index 1-9")
        return PAD_LINK_PREFIX + [0x1F + index, 0x0D]
    elif kind == "trig":
        if not 1 <= index <= 8:
            raise ValueError("trigger index 1-8")
        return PAD_LINK_PREFIX + [0x28 + index, 0x0C]
    raise ValueError("kind must be 'pad' or 'trig'")


def bulk_link_all_kits(port, group=11, first=1, last=200,
                       pairs=(("trig", 7), ("pad", 7)), dry_run=True,
                       settle=0.15, gap=0.05):
    """Put the given (kind,index) objects into `group` for every kit first..last.
    dry_run=True prints the messages instead of sending — ALWAYS run that first."""
    import time
    lines = []
    spd = None if dry_run else SPDSX(port)
    try:
        for kit in range(first, last + 1):
            sel = dt1(KIT_SELECT_ADDR, encode_kit(kit))
            lines.append(f"kit {kit:3d} select : {sel.hex(' ')}")
            if spd:
                spd.select_kit(kit)
                time.sleep(settle)
            for kind, idx in pairs:
                msg = dt1(pad_link_addr(kind, idx), [group & 0x7F])
                lines.append(f"        {kind}{idx} grp{group}: {msg.hex(' ')}")
                if spd:
                    spd.write_param(pad_link_addr(kind, idx), [group & 0x7F])
                    time.sleep(gap)
        if spd:
            spd.select_kit(first)
    finally:
        if spd:
            spd.close()
    return lines


if __name__ == "__main__":
    # smoke test: build the exact kit-3 select message we captured and
    # confirm it matches byte-for-byte.
    cases = {
        3:   "f0 41 10 00 00 00 00 16 12 00 00 00 00 00 00 00 02 7e f7",
        128: "f0 41 10 00 00 00 00 16 12 00 00 00 00 00 00 07 0f 6a f7",
        129: "f0 41 10 00 00 00 00 16 12 00 00 00 00 00 00 08 00 78 f7",
        130: "f0 41 10 00 00 00 00 16 12 00 00 00 00 00 00 08 01 77 f7",
        131: "f0 41 10 00 00 00 00 16 12 00 00 00 00 00 00 08 02 76 f7",
        200: "f0 41 10 00 00 00 00 16 12 00 00 00 00 00 00 0c 07 6d f7",
    }
    allok = True
    for kit, hexstr in cases.items():
        captured = bytes.fromhex(hexstr.replace(" ", ""))
        built = dt1(KIT_SELECT_ADDR, encode_kit(kit))
        ok = built == captured
        allok &= ok
        print(f"kit {kit:3d}: {'MATCH' if ok else 'MISMATCH'}   {built.hex(' ')}")
    print("\n--- pad-link captures ---")
    padlink = {
        "trig7 grp1":  ("trig", 7, 1,  "f0 41 10 00 00 00 00 16 12 07 0e 2f 0c 01 2f f7"),
        "trig7 grp2":  ("trig", 7, 2,  "f0 41 10 00 00 00 00 16 12 07 0e 2f 0c 02 2e f7"),
        "trig6 grp1":  ("trig", 6, 1,  "f0 41 10 00 00 00 00 16 12 07 0e 2e 0c 01 30 f7"),
        "trig6 grp2":  ("trig", 6, 2,  "f0 41 10 00 00 00 00 16 12 07 0e 2e 0c 02 2f f7"),
        "pad7 grp1":   ("pad",  7, 1,  "f0 41 10 00 00 00 00 16 12 07 0e 26 0d 01 37 f7"),
        "pad7 grp11":  ("pad",  7, 11, "f0 41 10 00 00 00 00 16 12 07 0e 26 0d 0b 2d f7"),
    }
    for name, (kind, idx, grp, hexstr) in padlink.items():
        cap = bytes.fromhex(hexstr.replace(" ", ""))
        built = dt1(pad_link_addr(kind, idx), [grp])
        ok = built == cap
        allok &= ok
        print(f"{name:12s}: {'MATCH' if ok else 'MISMATCH'}   {built.hex(' ')}")

    print("\n--- target messages for your task (group 11) ---")
    print("trig7 ->11:", dt1(pad_link_addr("trig", 7), [11]).hex(" "))
    print("pad7  ->11:", dt1(pad_link_addr("pad",  7), [11]).hex(" "))

    print("\nALL MATCH" if allok else "\nSOME MISMATCH")
