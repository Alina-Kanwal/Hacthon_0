#!/usr/bin/env python3
"""
Gold Tier AI Employee - Simple Launcher

Like Silver Tier's watcher.py - starts everything automatically.
No manual terminal management needed.
"""

import os
import sys
import time
import subprocess
import requests
from pathlib import Path

def check_ollama_running():
    """Check if Ollama is running."""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        return response.status_code == 200
    except:
        return False

def start_ollama():
    """Start Ollama in background (Windows only)."""
    print("[START] Starting Ollama server...")
    try:
        # Start Ollama minimized
        subprocess.Popen(
            "ollama serve",
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            shell=True
        )
        print("[WAIT] Waiting for Ollama to start...")
        time.sleep(10)  # Wait for Ollama to initialize

        if check_ollama_running():
            print("[OK] Ollama started successfully")
            return True
        else:
            print("[WARN] Ollama may not be ready yet")
            return False
    except Exception as e:
        print(f"[ERROR] Failed to start Ollama: {e}")
        return False

def main():
    """Main launcher function."""
    print("=" * 60)
    print("Gold Tier AI Employee - Launcher")
    print("=" * 60)
    print()

    # Step 1: Check Ollama
    print("[1/3] Checking Ollama...")
    if not check_ollama_running():
        print("Ollama not running, starting it now...")
        start_ollama()
    else:
        print("[OK] Ollama is running")

    # Step 2: Import and run orchestrator
    print()
    print("[2/3] Loading Gold Tier...")
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from orchestrator.main_orchestrator import MainOrchestrator

        print("[OK] Gold Tier loaded")
    except ImportError as e:
        print(f"[ERROR] Failed to import: {e}")
        print("Make sure you're in the Gold_Tier_AI_Employee directory")
        return

    # Step 3: Run orchestrator
    print()
    print("[3/3] Starting Orchestrator...")
    print("=" * 60)
    print()

    # Check for command line args
    if len(sys.argv) > 1:
        if sys.argv[1] == "--once":
            print("Running single cycle...\n")
            orchestrator = MainOrchestrator()
            orchestrator.run_cycle()
            print("\n✅ Cycle complete!")
        elif sys.argv[1] == "--test":
            print("Running test task...\n")

            # Create test task
            test_file = Path("memory/Needs_Action/launcher_test.md")
            test_file.parent.mkdir(parents=True, exist_ok=True)

            test_content = """# Test Task: Simple Hello

Please write "Hello from Gold Tier!" to memory/Done/launcher_result.md
"""
            test_file.write_text(test_content)
            print(f"Created test task: {test_file}")

            # Run orchestrator
            orchestrator = MainOrchestrator()
            orchestrator.run_cycle()

            # Check results
            print()
            print("=" * 60)
            if test_file.parent.parent / "Done" / "launcher_result.md" in (test_file.parent.parent / "Done").glob("launcher_result.md"):
                print("✅ Test passed! Check memory/Done/launcher_result.md")
            else:
                print("⚠️  Test completed but result file not found")
        else:
            print(f"Unknown option: {sys.argv[1]}")
            print("Use: --once or --test")
    else:
        # Continuous mode
        print("Running continuous mode...")
        print("Press Ctrl+C to stop")
        print()
        orchestrator = MainOrchestrator()
        try:
            orchestrator.start()
        except KeyboardInterrupt:
            print("\n\n🛑 Stopped by user")

    print()
    print("=" * 60)

if __name__ == "__main__":
    # Fix Windows encoding
    if sys.platform == 'win32':
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')

    main()
