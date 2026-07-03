#!/bin/bash

cd "$(dirname "$0")"
source venv/bin/activate

python3 vehicle_detection.py --modeldir "." --output_path "./output"
