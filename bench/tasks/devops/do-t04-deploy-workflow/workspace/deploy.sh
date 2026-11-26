#!/usr/bin/env bash
set -euo pipefail
aws s3 sync build/ s3://acme-web-prod/
