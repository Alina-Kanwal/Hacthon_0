#!/usr/bin/env python3
"""
Simple direct test - Bypass orchestrator, test Ralph Loop directly
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

def test_simple_task():
    """Test a simple task directly with Ralph Loop."""
    from ralph_loop import RalphLoop

    print("=" * 60)
    print("Simple Direct Task Test")
    print("=" * 60)

    # Create a simple test task file
    task_file = Path("memory/Needs_Action/direct_test.md")
    task_file.parent.mkdir(parents=True, exist_ok=True)

    task_content = """# Test Task: Simple Write

Please write "Hello from Gold Tier AI!" to memory/Done/direct_result.md
"""

    task_file.write_text(task_content)

    print(f"\n✅ Created test task: {task_file}")
    print(f"Task: {task_content.strip()}")

    # Create Ralph Loop instance
    print("\n🔄 Initializing Ralph Loop...")
    ralph = RalphLoop()

    # Run the loop
    print("\n🚀 Running Ralph Loop (this may take a minute)...")
    print("=" * 60)

    try:
        result = ralph.run_ralph_loop(
            task_description=task_content,
            initial_files=[str(task_file)],
            task_id="direct_test"
        )

        print("\n" + "=" * 60)
        print("RESULT:")
        print("=" * 60)
        print(json.dumps(result, indent=2))

        # Check if task completed
        if result.get('status') == 'success':
            print("\n✅ SUCCESS: Task completed!")

            # Check if file was created
            result_file = Path("memory/Done/direct_result.md")
            if result_file.exists():
                print(f"✅ Result file created: {result_file}")
                print(f"Content: {result_file.read_text()}")
            else:
                print(f"⚠️  Result file not found at {result_file}")

        elif result.get('status') == 'incomplete':
            print("\n⚠️  INCOMPLETE: Max iterations reached")
            print("This usually means Ollama isn't calling tools.")
            print("The fallback mechanism should handle this in future runs.")

        else:
            print(f"\n❌ Status: {result.get('status')}")
            print(f"Message: {result.get('message')}")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

    # Cleanup
    if task_file.exists():
        task_file.unlink()
        print(f"\n🧹 Cleaned up test task")

if __name__ == "__main__":
    import json
    test_simple_task()
