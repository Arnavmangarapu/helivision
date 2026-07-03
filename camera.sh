#!/bin/bash

cd "$(dirname "$0")"
source venv/bin/activate

python3 cleanup_service.py &
python3 camera_service.py
