#!/usr/bin/env bash
# One-time simulator setup for EMBER Revision K. Run inside WSL Ubuntu or Linux:
#   sudo apt-get install -y g++ python3-venv     (once)
#   bash software/EmberK/sim/setup.sh
#   sudo ~/ember-sitl/venv/bin/python -m playwright install-deps chromium     (once, for make e2e)
# Downloads the official ArduCopter stable SITL build and its default parameters into
# ~/ember-sitl, and installs pymavlink there in a virtual environment.
set -euo pipefail
DIR="${EMBER_SITL_DIR:-$HOME/ember-sitl}"
BASE=https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu
mkdir -p "$DIR"
cd "$DIR"
curl -sSf -m 300 -o arducopter "$BASE/arducopter"
curl -sSf -m 60 -o git-version.txt "$BASE/git-version.txt"
chmod +x arducopter
HASH=$(grep -oE '[0-9a-f]{40}' git-version.txt | head -1)
# Default parameters from the same commit as the binary.
curl -sSf -m 60 -o copter.parm \
  "https://raw.githubusercontent.com/ArduPilot/ardupilot/$HASH/Tools/autotest/default_params/copter.parm"
[ -x venv/bin/python ] || python3 -m venv venv
./venv/bin/pip -q install pymavlink playwright
./venv/bin/python -m playwright install chromium   # the browser for make e2e
# The same MAVLink headers the XIAO sketch builds with (Arduino library "MAVLink" 2.0.36).
if [ ! -f MAVLink/MAVLink.h ]; then
  curl -sSf -m 120 -o mavlink.zip https://downloads.arduino.cc/libraries/github.com/okalachev/MAVLink-2.0.36.zip
  rm -rf mavlink-tmp MAVLink && mkdir mavlink-tmp
  python3 -m zipfile -e mavlink.zip mavlink-tmp
  mv "$(dirname "$(find mavlink-tmp -name MAVLink.h | head -1)")" MAVLink
  rm -rf mavlink-tmp mavlink.zip
fi
cat git-version.txt
sha256sum arducopter copter.parm
./venv/bin/python -c 'import pymavlink; print("pymavlink", pymavlink.__version__)'
