#!/bin/bash
# Installs what the other scripts need. Safe to run twice.
for p in gs:ghostscript potrace:potrace pdftoppm:poppler-utils; do
  which ${p%%:*} >/dev/null || { apt-get install -y -qq ${p#*:} || { apt-get update -qq; apt-get install -y -qq ${p#*:}; }; } >/dev/null 2>&1
done
python3 -m pip install --break-system-packages -q pymupdf pikepdf img2pdf fonttools uharfbuzz reportlab pillow numpy opencv-python-headless psd-tools zxing-cpp 2>&1 | grep -v WARNING
which gs potrace && python3 -c "import pymupdf,pikepdf,img2pdf,fontTools,uharfbuzz,reportlab,cv2,psd_tools,zxingcpp;print('ready')"
