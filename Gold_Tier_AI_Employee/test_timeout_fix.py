#!/usr/bin/env python3
"""
Quick test for timeout fix
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

def test_timeout_fix():
    """Test if Ralph Loop works with new timeout settings."""
    from ralph_loop import RalphLoop

    print("=" * 60)
    print("Testing Ralph Loop with Timeout Fix")
    print("=" * 60)

    # Create simple task
    task_file = Path("memory/Needs_Action/timeout_test.md")
    task_file.parent.mkdir(parents=True, exist_ok=True)

    task_content = """# Test: Timeout Fix

Write 'TIMEOUT_FIX_OK' to memory/Done/timeout_result.md
"""

    task_file.write_text(task_content)
    print(f"\n✅ Created task: {task_file}")

    # Run Ralph Loop
    print("\n🔄 Running Ralph Loop...")
    print("This may take 1-3 minutes on first run (loading model)...")
    print("=" * 60)

    try:
        ralph = RalphLoop()
        result = ralph.run_ralph_loop(
            task_description=task_content,
            initial_files=[str(task_file)],
            task_id="timeout_test"
        )

        print("\n" + "=" * 60)
        print("RESULT:")
        print("=" * 60)

        # Show result
        print(f"Status: {result.get('status')}")
        print(f"Message: {result.get('message')}")
        print(f"Iterations: {result.get('iterations')}")
        print(f"Duration: {result.get('duration_seconds')}s")

        # Check if files were created
        print("\n" + "=" * 60)
        print("FILE CHECK:")
        print("=" * 60)

        result_file = Path("memory/Done/timeout_result.md")
        done_task = Path("memory/Done/timeout_test.md")

        if result_file.exists():
            print(f"✅ Result file created: {result_file}")
            print(f"Content: {result_file.read_text()}")
        else:
            print(f"❌ Result file NOT found: {result_file}")

        if done_task.exists():
            print(f"✅ Task moved to Done: {done_task}")
        else:
            print(f"⚠️  Task NOT in Done: {done_task}")

        # Final verdict
        print("\n" + "=" * 60)
        if result.get('status') == 'success' or result.get('status') == 'complete':
            print("🎉 SUCCESS! Timeout fix is working!")
        else:
            print("⚠️  Issue detected - check logs above")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_timeout_fix()
