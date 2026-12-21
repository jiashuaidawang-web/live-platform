#!/usr/bin/env bash
set -eu
pids=()
trap 'for pid in "${pids[@]}"; do kill "$pid" || true; done' EXIT
for file in services/*/*bootstrap/target/*.jar; do
  java -jar "$file" &
  pids+=("$!")
done
for port in 8080 8081 8082; do
  curl -fsS --retry 25 --retry-delay 2 --retry-connrefused "http://127.0.0.1:$port/health"
done
python3 tests/e2e/health.py
