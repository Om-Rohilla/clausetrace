#!/bin/sh
set -eu
mkdir -p .local
if [ ! -s .local/token ]; then (umask 077; openssl rand -hex 32 > .local/token); fi
test -s .local/token
