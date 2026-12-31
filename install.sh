#!/bin/bash
set -eu
cd "$(dirname "$0")"
./build.sh
./scripts/replace-local.sh
