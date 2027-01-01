#!/bin/sh
# clang for Linux release builds: set BLOOD_CC to the absolute path of this file.
# It leaves out packed relative relocations, because programs that use them need glibc 2.36 or later.
for a do
  shift
  [ "$a" = "-Wl,-z,pack-relative-relocs" ] || set -- "$@" "$a"
done
# Pass --version through unchanged: Blood requires one unambiguous Clang banner.
exec clang "$@"
