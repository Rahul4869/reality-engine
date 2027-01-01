set -e
pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -q transformers==5.27.1 opencv-python-headless pillow || pip install -q transformers opencv-python-headless pillow
python actor/masks.py private out/masks
