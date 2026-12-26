#!/bin/bash
# Runs the terminal and restarts it after a crash; gives up after 10 quick crashes in a row.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
n=0
while [ $n -lt 10 ]; do
  s=$SECONDS; python3 robco.py 2>> error.log; r=$?
  case $r in 0|143) exit;; esac
  echo "$(date) stopped with code $r" >> error.log
  [ $((SECONDS-s)) -gt 60 ] && n=0 || n=$((n+1)); sleep 1
done
