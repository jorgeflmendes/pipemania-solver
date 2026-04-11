#!/bin/bash

set -euo pipefail

python -m pytest tests "$@"
