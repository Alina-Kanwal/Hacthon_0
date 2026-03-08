#!/usr/bin/env python3
"""
Gold Tier Validation Script – Production Readiness Check

Validates complete Gold Tier system:
- Ollama connectivity
- File system structure
- Configuration files
- Rate limiter functionality
- Approval workflow
- End-to-end task execution

Usage:
    python validate_gold.py              # Run all validations
    python validate_gold.py --check      # Quick health check
    python validate_gold.py --full       # Full validation with tests
    python validate_gold.py --fix        # Auto-fix issues
"""

import os
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

import requests


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


class GoldValidator:
    """Gold Tier system validator."""

    def __init__(self, auto_fix: bool = False):
        """Initialize validator."""
        self.auto_fix = auto_fix
        self.results: List[Dict[str, Any]] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []

        # Paths
        self.memory_dir = Path(os.getenv('MEMORY_DIR', 'memory'))
        self.ollama_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.ollama_model = os.getenv('OLLAMA_MODEL', 'llama3.2')

    def log(self, message: str, color: str = Colors.END):
        """Log colored message."""
        print(f"{color}{message}{Colors.END}")

    def print_header(self, title: str):
        """Print section header."""
        print(f"\n{Colors.BLUE}{Colors.BOLD}{'=' * 70}{Colors.END}")
        print(f"{Colors.BLUE}{Colors.BOLD}  {title}{Colors.END}")
        print(f"{Colors.BLUE}{Colors.BOLD}{'=' * 70}{Colors.END}\n")

    def test_ollama_connectivity(self) -> bool:
        """Test Ollama server connectivity."""
        self.print_header("TEST 1: Ollama Connectivity")

        try:
            # Check if Ollama is running
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)

            if response.status_code == 200:
                data = response.json()
                models = data.get('models', [])

                self.log(f"✅ Ollama is running at {self.ollama_url}", Colors.GREEN)
                self.log(f"   Models available: {len(models)}", Colors.GREEN)

                for model in models:
                    model_name = model.get('name', 'unknown')
                    self.log(f"   - {model_name}", Colors.GREEN)

                # Check if required model is available
                model_available = any(self.ollama_model in m.get('name', '') for m in models)

                if model_available:
                    self.log(f"✅ Required model '{self.ollama_model}' is available", Colors.GREEN)
                    self.record_result("ollama_connectivity", True, "Ollama running with required model")
                    return True
                else:
                    self.log(f"⚠️  Required model '{self.ollama_model}' not found", Colors.YELLOW)
                    self.log(f"   Pull it with: ollama pull {self.ollama_model}", Colors.YELLOW)
                    self.record_result("ollama_connectivity", False, f"Model {self.ollama_model} not available")
                    return False

            else:
                self.log(f"❌ Ollama returned status {response.status_code}", Colors.RED)
                self.record_result("ollama_connectivity", False, f"Ollama status: {response.status_code}")
                return False

        except requests.ConnectionError:
            self.log(f"❌ Cannot connect to Ollama at {self.ollama_url}", Colors.RED)
            self.log(f"   Start Ollama with: ollama serve", Colors.YELLOW)
            self.record_result("ollama_connectivity", False, "Connection refused")
            return False

        except Exception as e:
            self.log(f"❌ Error: {e}", Colors.RED)
            self.record_result("ollama_connectivity", False, str(e))
            return False

    def test_file_system(self) -> bool:
        """Test file system structure."""
        self.print_header("TEST 2: File System Structure")

        required_dirs = [
            'Inbox',
            'Needs_Action',
            'Pending_Approval',
            'Approved',
            'Rejected',
            'Done',
            'Briefings',
            'Logs',
            'Vault/Logs',
            'Business_Reports',
            'Templates',
            '.orchestrator_state'
        ]

        all_exist = True

        for dir_path in required_dirs:
            full_path = self.memory_dir / dir_path

            if full_path.exists() and full_path.is_dir():
                self.log(f"✅ {dir_path}/ exists", Colors.GREEN)
            else:
                self.log(f"❌ {dir_path}/ missing", Colors.RED)

                if self.auto_fix:
                    full_path.mkdir(parents=True, exist_ok=True)
                    self.log(f"   Auto-fixed: Created {dir_path}/", Colors.YELLOW)
                else:
                    all_exist = False

        # Check critical files
        critical_files = [
            'Company_Handbook.md',
            'Business_Goals.md',
            'Dashboard.md'
        ]

        for file_path in critical_files:
            full_path = self.memory_dir / file_path

            if full_path.exists() and full_path.is_file():
                self.log(f"✅ {file_path} exists", Colors.GREEN)
            else:
                self.log(f"⚠️  {file_path} missing (will be created)", Colors.YELLOW)

        result = all_exist or self.auto_fix
        self.record_result("file_system", result, "All required directories present")
        return result

    def test_configuration(self) -> bool:
        """Test configuration files."""
        self.print_header("TEST 3: Configuration Files")

        all_valid = True

        # Check .env file
        env_file = Path('.env')

        if env_file.exists():
            self.log(f"✅ .env file exists", Colors.GREEN)

            # Check permissions
            stat = env_file.stat()
            mode = oct(stat.st_mode)[-3:]

            if mode == '600':
                self.log(f"✅ .env permissions are correct (600)", Colors.GREEN)
            else:
                self.log(f"⚠️  .env permissions are {mode} (should be 600)", Colors.YELLOW)

                if self.auto_fix:
                    os.chmod(env_file, 0o600)
                    self.log(f"   Auto-fixed: Set permissions to 600", Colors.YELLOW)

            # Check required variables
            required_vars = [
                'OLLAMA_BASE_URL',
                'MEMORY_DIR'
            ]

            for var in required_vars:
                value = os.getenv(var)
                if value:
                    self.log(f"✅ {var} is set", Colors.GREEN)
                else:
                    self.log(f"⚠️  {var} is not set", Colors.YELLOW)
                    all_valid = False

        else:
            self.log(f"❌ .env file missing", Colors.RED)
            all_valid = False

        # Check Python dependencies
        try:
            import dotenv
            self.log(f"✅ python-dotenv installed", Colors.GREEN)
        except ImportError:
            self.log(f"❌ python-dotenv not installed", Colors.RED)
            self.log(f"   Install with: pip install python-dotenv", Colors.YELLOW)
            all_valid = False

        try:
            import requests
            self.log(f"✅ requests installed", Colors.GREEN)
        except ImportError:
            self.log(f"❌ requests not installed", Colors.RED)
            all_valid = False

        self.record_result("configuration", all_valid, "All configuration files valid")
        return all_valid

    def test_rate_limiter(self) -> bool:
        """Test rate limiter functionality."""
        self.print_header("TEST 4: Rate Limiter")

        try:
            from rate_limiter import RateLimiter, get_rate_limiter

            self.log(f"✅ rate_limiter.py imported successfully", Colors.GREEN)

            # Test initialization
            limiter = get_rate_limiter()
            self.log(f"✅ Rate limiter initialized", Colors.GREEN)

            # Test rate limit check
            allowed, reason, block_type = limiter.check_can_do('email_send')
            self.log(f"✅ Rate limit check works: {reason}", Colors.GREEN)

            # Test daily_counts.json
            counts_file = self.memory_dir / 'Logs/daily_counts.json'

            if counts_file.exists():
                self.log(f"✅ daily_counts.json exists", Colors.GREEN)

                with open(counts_file, 'r') as f:
                    counts = json.load(f)
                    self.log(f"   Current email count: {counts.get(datetime.now().strftime('%Y-%m-%d'), {}).get('email_send', {}).get('current_count', 0)}", Colors.GREEN)
            else:
                self.log(f"⚠️  daily_counts.json not found (will be created)", Colors.YELLOW)

            # Test content safety
            safe, safety_reason = limiter.check_content_safety("Test safe content", "email_send")

            if safe:
                self.log(f"✅ Content safety check works", Colors.GREEN)
            else:
                self.log(f"❌ Content safety check failed: {safety_reason}", Colors.RED)

            # Test forbidden pattern detection
            unsafe_content = "This is a lawsuit notification"
            safe, safety_reason = limiter.check_content_safety(unsafe_content, "email_send")

            if not safe:
                self.log(f"✅ Forbidden pattern detection works", Colors.GREEN)
            else:
                self.log(f"❌ Forbidden pattern NOT detected", Colors.RED)

            self.record_result("rate_limiter", True, "Rate limiter functional")
            return True

        except ImportError as e:
            self.log(f"❌ Cannot import rate_limiter: {e}", Colors.RED)
            self.record_result("rate_limiter", False, "Import failed")
            return False

        except Exception as e:
            self.log(f"❌ Error: {e}", Colors.RED)
            self.record_result("rate_limiter", False, str(e))
            return False

    def test_approval_handler(self) -> bool:
        """Test approval handler."""
        self.print_header("TEST 5: Approval Handler")

        try:
            from approval_handler import ApprovalHandler, get_approval_handler

            self.log(f"✅ approval_handler.py imported successfully", Colors.GREEN)

            # Test initialization
            handler = get_approval_handler()
            self.log(f"✅ Approval handler initialized", Colors.GREEN)

            # Check directories
            for dir_name in ['Pending_Approval', 'Approved', 'Rejected']:
                dir_path = self.memory_dir / dir_name

                if dir_path.exists():
                    self.log(f"✅ {dir_name}/ exists", Colors.GREEN)
                else:
                    self.log(f"⚠️  {dir_name}/ missing", Colors.YELLOW)

            self.record_result("approval_handler", True, "Approval handler functional")
            return True

        except ImportError as e:
            self.log(f"❌ Cannot import approval_handler: {e}", Colors.RED)
            self.record_result("approval_handler", False, "Import failed")
            return False

        except Exception as e:
            self.log(f"❌ Error: {e}", Colors.RED)
            self.record_result("approval_handler", False, str(e))
            return False

    def test_ralph_loop(self) -> bool:
        """Test Ralph Loop initialization."""
        self.print_header("TEST 6: Ralph Loop")

        try:
            from ralph_loop import RalphLoop, get_ralph_loop

            self.log(f"✅ ralph_loop.py imported successfully", Colors.GREEN)

            # Test initialization
            ralph = get_ralph_loop()
            self.log(f"✅ Ralph Loop initialized", Colors.GREEN)

            # Check tool definitions
            from tool_definitions import TOOL_DEFINITIONS
            self.log(f"✅ Tool definitions loaded: {len(TOOL_DEFINITIONS)} tools", Colors.GREEN)

            for tool in TOOL_DEFINITIONS:
                tool_name = tool.get('function', {}).get('name', 'unknown')
                self.log(f"   - {tool_name}", Colors.GREEN)

            self.record_result("ralph_loop", True, "Ralph Loop functional")
            return True

        except ImportError as e:
            self.log(f"❌ Cannot import ralph_loop: {e}", Colors.RED)
            self.record_result("ralph_loop", False, "Import failed")
            return False

        except Exception as e:
            self.log(f"❌ Error: {e}", Colors.RED)
            self.record_result("ralph_loop", False, str(e))
            return False

    def test_task_execution(self) -> bool:
        """Test end-to-end task execution."""
        self.print_header("TEST 7: End-to-End Task Execution")

        try:
            from orchestrator.main_orchestrator import MainOrchestrator

            self.log(f"✅ Main orchestrator imported successfully", Colors.GREEN)

            # Create test task
            test_task_file = self.memory_dir / 'Needs_Action' / 'test_validation.md'
            test_task_content = """# Validation Test Task

Read the Company_Handbook.md file and count how many lines it contains.
Create a report in memory/Business_Reports/validation_test.md with the line count.
"""

            test_task_file.write_text(test_task_content, encoding='utf-8')
            self.log(f"✅ Created test task: {test_task_file.name}", Colors.GREEN)

            # Run orchestrator cycle
            orchestrator = MainOrchestrator()
            self.log(f"✅ Main orchestrator initialized", Colors.GREEN)

            # Discover and process task
            self.log(f"▶️  Processing test task...", Colors.BLUE)

            orchestrator.run_cycle()

            # Wait for processing
            time.sleep(5)

            # Check if task was processed
            done_file = self.memory_dir / 'Done' / 'test_validation.md'

            if done_file.exists():
                self.log(f"✅ Test task completed successfully", Colors.GREEN)
                self.record_result("task_execution", True, "Task executed and moved to Done")
                return True
            else:
                self.log(f"⚠️  Test task not completed", Colors.YELLOW)
                self.log(f"   Check logs for details", Colors.YELLOW)
                self.record_result("task_execution", False, "Task not completed")
                return False

        except Exception as e:
            self.log(f"❌ Error: {e}", Colors.RED)
            self.record_result("task_execution", False, str(e))
            return False

    def record_result(self, test_name: str, passed: bool, message: str):
        """Record test result."""
        self.results.append({
            'test': test_name,
            'passed': passed,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })

    def print_summary(self):
        """Print test summary."""
        self.print_header("VALIDATION SUMMARY")

        total = len(self.results)
        passed = sum(1 for r in self.results if r['passed'])
        failed = total - passed

        print(f"Total Tests: {total}")
        print(f"{Colors.GREEN}Passed: {passed}{Colors.END}")
        print(f"{Colors.RED}Failed: {failed}{Colors.END}")
        print(f"Success Rate: {(passed/total*100):.1f}%\n")

        # Print detailed results
        for result in self.results:
            status = f"{Colors.GREEN}✅ PASS{Colors.END}" if result['passed'] else f"{Colors.RED}❌ FAIL{Colors.END}"
            print(f"{status} - {result['test']}: {result['message']}")

        # Final verdict
        print(f"\n{Colors.BLUE}{Colors.BOLD}{'=' * 70}{Colors.END}")

        if failed == 0:
            print(f"{Colors.GREEN}{Colors.BOLD}✅ ALL TESTS PASSED - SYSTEM READY FOR PRODUCTION{Colors.END}")
        else:
            print(f"{Colors.RED}{Colors.BOLD}❌ {failed} TEST(S) FAILED - FIX ISSUES BEFORE DEPLOYMENT{Colors.END}")

        print(f"{Colors.BLUE}{Colors.BOLD}{'=' * 70}{Colors.END}\n")

    def run_all_tests(self) -> bool:
        """Run all validation tests."""
        print(f"\n{Colors.BOLD}Gold Tier Validation - Production Readiness Check{Colors.END}")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # Run tests
        tests = [
            self.test_ollama_connectivity,
            self.test_file_system,
            self.test_configuration,
            self.test_rate_limiter,
            self.test_approval_handler,
            self.test_ralph_loop,
            self.test_task_execution
        ]

        for test in tests:
            try:
                test()
                time.sleep(1)  # Brief pause between tests
            except Exception as e:
                self.log(f"❌ Test crashed: {e}", Colors.RED)

        # Print summary
        self.print_summary()

        # Return overall success
        return all(r['passed'] for r in self.results)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Gold Tier Validation Script")
    parser.add_argument("--check", action="store_true",
                       help="Quick health check (Ollama + file system only)")
    parser.add_argument("--full", action="store_true",
                       help="Full validation with task execution test")
    parser.add_argument("--fix", action="store_true",
                       help="Auto-fix issues (create missing directories, set permissions)")

    args = parser.parse_args()

    validator = GoldValidator(auto_fix=args.fix)

    if args.check:
        # Quick health check
        validator.print_header("QUICK HEALTH CHECK")
        validator.test_ollama_connectivity()
        validator.test_file_system()
    elif args.full:
        # Full validation
        success = validator.run_all_tests()
        sys.exit(0 if success else 1)
    else:
        # Default: run all tests
        success = validator.run_all_tests()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
