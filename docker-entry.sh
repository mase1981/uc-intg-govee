#!/bin/bash

cd /usr/src/app
pip install --no-cache-dir -q -r requirements.txt
python3 -u -m uc_intg_govee