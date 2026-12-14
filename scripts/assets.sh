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
