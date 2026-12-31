set -e
pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -q transformers==5.27.1 opencv-python-headless pillow || pip install -q transformers opencv-python-headless pillow
curl -sfL --retry 4 -o big-lama.pt https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt
python actor/masks.py private out/masks
