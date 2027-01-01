set -e
curl -fsSL https://ollama.com/install.sh | sh > /dev/null 2>&1; (ollama serve > /dev/null 2>&1 &) ; sleep 6; ollama pull $EYE > /dev/null 2>&1; ollama list
python ownmotion/eye.py out/eye.json "$@"
