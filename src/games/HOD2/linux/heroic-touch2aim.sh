#!/bin/sh
set -eu
cd "$(dirname "$0")/../../../common/linux"
exec /usr/bin/python3 -B ./gog.py --hod2 "$@"
