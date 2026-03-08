@echo off
echo Testing Ollama Connection...
echo.

curl -s -X POST http://localhost:11434/api/chat -d "{\"model\": \"llama3.2\", \"messages\": [{\"role\": \"user\", \"content\": \"Say hello\"}], \"stream\": false}"

echo.
echo.
if %errorlevel% equ 0 (
    echo [OK] Ollama is working!
) else (
    echo [ERROR] Ollama not responding
    echo Run: restart_ollama.bat
)

pause
