#!/usr/bin/env python3
"""
rawwrite.py — absolute-minimum write test. No pyserial, no config, just open
the device node and write one known-good message, then try to read a reply.
This removes every abstraction to test whether bytes reach the device at all.

    python3 rawwrite.py /dev/cu.usbmodem113101
"""
import os, sys, time, termios

port = sys.argv[1] if len(sys.argv) > 1 else "/dev/cu.usbmodem113101"

# kit 5, trigger 7 -> group 11  (byte-for-byte the message that should work)
msg = bytes.fromhex("f0411000000000161204082f0c0b2ef7")

fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
try:
    # put the tty in fully raw mode via termios (cfmakeraw equivalent)
    attrs = termios.tcgetattr(fd)
    iflag, oflag, cflag, lflag, ispeed, ospeed, cc = attrs
    iflag = 0
    oflag = 0
    lflag = 0
    cflag |= (termios.CLOCAL | termios.CREAD)
    cflag &= ~termios.CRTSCTS if hasattr(termios, "CRTSCTS") else cflag
    termios.tcsetattr(fd, termios.TCSANOW, [iflag, oflag, cflag, lflag, ispeed, ospeed, cc])

    os.write(fd, msg)
    print("wrote", len(msg), "bytes:", msg.hex(" "))

    # also send the status poll and see if ANYTHING comes back
    poll = bytes([0xF0,0x41,0x6A,0x03,0x16] + [0x00]*11 + [0xF7])
    os.write(fd, poll)
    print("wrote poll:", poll.hex(" "))

    time.sleep(0.3)
    try:
        reply = os.read(fd, 256)
        print("READ BACK:", reply.hex(" ") if reply else "<empty>")
    except BlockingIOError:
        print("READ BACK: <nothing available>")
finally:
    os.close(fd)
