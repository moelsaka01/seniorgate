#!/bin/bash
# wait for the Sonnet fresh driver to finish, then run the Haiku fresh set (3 runs) with the same driver
cd /c/SeniorGate
until grep -q "driver finished (all passes done)" bench/results/driver_sonnet_w2.log; do
  if grep -q "driver finished (STOP present)" bench/results/driver_sonnet_w2.log; then echo "sonnet driver stopped early; haiku not started" > bench/results/driver_haiku.log; exit 1; fi
  sleep 60
done
python tools/fresh_driver.py --model haiku --runs 3 --budget-usd 2.5 --auto-restart >> bench/results/driver_haiku.log 2>&1
