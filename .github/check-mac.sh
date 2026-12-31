#!/bin/sh
# usage: check-mac.sh PROGRAM ARCH: the program must start, be for ARCH, accept macOS 15 and need only system libraries
set -eu
"./$1" --version
[ "$(lipo -archs "$1")" = "$2" ]
vtool -show-build "$1" > build.txt; cat build.txt
grep -qE 'minos 15(\.0)?$' build.txt
otool -L "$1" > libraries.txt; cat libraries.txt
if sed 1d libraries.txt | grep -vE '^[[:space:]]*(/usr/lib|/System/Library)/'; then exit 1; fi
rm build.txt libraries.txt
