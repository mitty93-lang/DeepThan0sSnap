#!/usr/bin/env bash
# Run from the exact extracted package on a disposable Linux x86-64 CPU runner.
# Downloader is deliberately separate; stage exact official archives/files named below first.
set -euo pipefail
deps="$(realpath "$1")"
out="$(realpath "$2")"
mkdir -p "$out"
cd -- "$(dirname -- "$0")"
sha256sum -c SHA256SUMS
printf '%s  %s\n' 59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b "$deps/runtime.tgz" 175781202ddace36fc99c5f7ea3d610bb43a6e0bebe318ac61fd4480b0d3f693 "$deps/chrome.zip" 2a31195d3769c0b0fd0a4906201666108834848db768af11de1d2cef7cd35e65 "$deps/model.gguf" 7e943f7c53f0382a6fc41b6ee0c2def63ba4fded9ab8ed039cc9e2ab905e0edd "$deps/projector.gguf" | sha256sum -c -
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
tar -xf "$deps/runtime.tgz" -C "$stage"
unzip -q "$deps/chrome.zip" -d "$stage"
mapfile -d '' -t matches < <(find "$stage" -type f -name llama-server -print0)
test "${#matches[@]}" -eq 1
export VH_RUNTIME="${matches[0]}" VH_MODEL="$deps/model.gguf" VH_PROJECTOR="$deps/projector.gguf" VH_BROWSER="$stage/chrome-headless-shell-linux64/chrome-headless-shell"
python -B -m unittest -v
args=(--runtime "$VH_RUNTIME" --model "$VH_MODEL" --projector "$VH_PROJECTOR")
python -B visionharbor.py "${args[@]}" evaluate cases/plan.json > "$out/legacy-cli.jsonl"
python -B browser_acceptance.py > "$out/multiturn-browser.json"
python -B score.py "$out/legacy-cli.jsonl" > "$out/legacy-score.json"
python -B breadth_trial.py "${args[@]}" > "$out/breadth-score.json"
