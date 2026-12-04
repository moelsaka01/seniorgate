#!/bin/bash
# after the usage window resets (02:12 on this machine), run the last missing Haiku fresh rows
cd /c/SeniorGate
until [ "$(date +%H%M)" -ge 0212 ] && [ "$(date +%H%M)" -lt 0600 ]; do sleep 30; done
rm -f bench/STOP
python tools/orchestrate.py --split fresh --model haiku --conditions A --workers 4 --runs 3 --tag fresh >> bench/results/orch_fresh_haiku.log 2>&1
