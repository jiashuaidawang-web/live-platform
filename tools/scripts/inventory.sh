#!/bin/sh
# Read-only. Do not collect addresses, serial numbers or environment variables.
uname -sm
for tool in java javac mvn git node npm cmake c++ python3 docker ffmpeg flutter nvidia-smi; do
  if command -v "$tool" >/dev/null; then
    case "$tool" in
      ffmpeg) "$tool" -version | head -1 ;;
      nvidia-smi) "$tool" --query-gpu=name,driver_version --format=csv ;;
      *) "$tool" --version 2>&1 | head -1 ;;
    esac
  else echo "$tool NOT_FOUND"; fi
done
