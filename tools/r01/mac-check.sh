#!/bin/sh
set -eu
host=$1
printf 'Testing OBS TCP and viewer on %s\n' "$host"
nc -zw 4 "$host" 1935
curl --noproxy '*' -fsS --max-time 5 "http://$host:8088/api/lab"
printf '\nOpen http://%s:8088/ in Safari or Chrome.\n' "$host"
