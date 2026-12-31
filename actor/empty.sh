set -e
df -h . | tail -1; nproc; grep -m1 "model name" /proc/cpuinfo; free -g | sed -n 2p
pip install -q torch --index-url https://download.pytorch.org/whl/cpu
pip install -q "diffusers>=0.37" transformers accelerate safetensors pillow sentencepiece
python actor/empty.py private out/empty "$@"
