#!/bin/bash
# Gold Tier Auto-Start Script - Linux/macOS
# Preloads Ollama model and starts the orchestrator

echo "============================================================"
echo "Gold Tier AI Employee - Auto Start"
echo "============================================================"
echo ""

# Check if Ollama is running
echo "[1/4] Checking Ollama server..."
if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "ERROR: Ollama not running!"
    echo "Please start Ollama first: ollama serve"
    exit 1
fi
echo "OK: Ollama is running"
echo ""

# Preload model
echo "[2/4] Preloading llama3.2 model..."
echo "This may take 30-60 seconds on first run..."
ollama run llama3.2 "Hi" &>/dev/null &
OLLAMA_PID=$!
sleep 5
kill $OLLAMA_PID 2>/dev/null
echo "OK: Model preloaded"
echo ""

# Clean up old test tasks
echo "[3/4] Cleaning up old tasks..."
rm -f memory/Needs_Action/test_*.md 2>/dev/null
echo "OK: Cleanup complete"
echo ""

# Start orchestrator
echo "[4/4] Starting orchestrator..."
echo "Monitor with: tail -f memory/Logs/$(date +%Y-%m-%d).json"
echo ""
python orchestrator/main_orchestrator.py --once

echo ""
echo "============================================================"
echo "Orchestrator completed. Checking results..."
echo "============================================================"
echo ""

sleep 3

if ls memory/Done/*.txt 2>/dev/null | head -1 > /dev/null; then
    echo "SUCCESS: Tasks completed!"
    ls -1 memory/Done/*.txt
    echo ""
    echo "Check results in: memory/Done/"
else
    echo "Tasks may still be processing or failed."
    echo "Check logs: memory/Logs/"
fi

echo ""
