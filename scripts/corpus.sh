#!/bin/sh
set -eu
mkdir -p data
cd data
test -s contract-nli.zip || curl -fsSL --retry 3 https://stanfordnlp.github.io/contract-nli/resources/contract-nli.zip -o contract-nli.zip
echo "e03fc77bbf8b53e2976a250e81d8a294bc3d5e5fb014521e477dee9340d6287b  contract-nli.zip" | shasum -a 256 -c -
unzip -oq contract-nli.zip 'contract-nli/*.json'
