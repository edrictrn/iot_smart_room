"""Capture real USB Serial with UTC host timestamps; use PlatformIO's Python (pyserial)."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import time
import serial

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--port', required=True)
parser.add_argument('--seconds', type=float, default=65)
parser.add_argument('--output', type=Path, default=Path('docs/evidence/room-serial.log'))
args = parser.parse_args()
args.output.parent.mkdir(parents=True, exist_ok=True)
with serial.Serial(args.port, 115200, timeout=1) as usb, args.output.open('a', buffering=1) as log:
    deadline = time.monotonic() + args.seconds
    while time.monotonic() < deadline:
        line = usb.readline().decode(errors='replace').strip()
        if line:
            record = f'{datetime.now(timezone.utc).isoformat(timespec="milliseconds")} {line}\n'
            log.write(record)
            print(record, end='', flush=True)
