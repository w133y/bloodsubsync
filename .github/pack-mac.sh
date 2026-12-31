#!/bin/sh
# usage: pack-mac.sh PROGRAM ARCH BLOOD_LICENSES: writes bloodsubsync-VERSION-macos-ARCH.tar.gz
set -eu
name="bloodsubsync-$("./$1" --version | cut -d' ' -f2)-macos-$2"
mkdir -p "$name/licenses-of-blood"
install -m 755 "$1" "$name/bloodsubsync"
cp README.md LICENSE THIRD_PARTY_NOTICES.md "$name/"
cp "$3/LICENSE" "$3/THIRD-PARTY-NOTICES.md" "$3/UNICODE-LICENSE.txt" "$name/licenses-of-blood/"
COPYFILE_DISABLE=1 tar -czf "$name.tar.gz" "$name"
shasum -a 256 "$name.tar.gz"
