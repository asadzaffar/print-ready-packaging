#!/bin/bash
# Installs what the other scripts need. Safe to run twice.
which gs >/dev/null || { apt-get update -qq; apt-get install -y -qq ghostscript; } >/dev/null 2>&1
python3 -m pip install --break-system-packages -q pymupdf pikepdf img2pdf fonttools uharfbuzz reportlab pillow numpy opencv-python-headless 2>&1 | grep -v WARNING
which gs && python3 -c "import pymupdf,pikepdf,img2pdf,fontTools,uharfbuzz,reportlab,cv2;print('ready')"
