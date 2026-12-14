#!/bin/sh
set -eu
mkdir -p .local models
if [ ! -s .local/token ]; then (umask 077; openssl rand -hex 32 > .local/token); fi
base=https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
for file in tokenizer.json onnx/model.onnx; do
  path=models/$(basename "$file")
  if [ ! -s "$path" ]; then
    curl -fsSL --retry 3 "$base/$file" -o "$path.part"
    mv "$path.part" "$path"
  fi
done
echo '828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35  models/model.onnx
d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66  models/tokenizer.json' | shasum -a 256 -c -
test -s .local/token
