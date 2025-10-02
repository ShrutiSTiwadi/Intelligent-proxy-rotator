#!/usr/bin/env python3
"""
Comprehensive test runner for the Intelligent Proxy Rotator system.
"""

import os
import sys
import subprocess
import argparse
import time
from pathlib import Path


def run_command(cmd, cwd=None, capture_output=True):
    """Run a command and return the result."""
    print(f"Running: {' '.join(cmd)}")
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=capture_output,
            text=True,
            check=False
        )
        return result
    except Exception as e:
        print(f"Error running command: {e}")
        return None


def setup_backend_environment():
    """Set up the backend testing environment."""
    backend_dir = Path(__file__).parent.parent / "backend"
    
    print("Setting up backend environment...")
    
    # Check if virtual environment exists
    venv_dir = backend_dir / "venv"
    if not venv_dir.exists():
        print("Creating virtual environment...")
        result = run_command([sys.executable, "-m", "venv", "venv"], cwd=backend_dir)
        if result and result.returncode != 0:
            print("Failed to create virtual environment")
            return False
    
    # Determine pip path
    if sys.platform == "win32":
        pip_path = venv_dir / "Scripts" / "pip"
        python_path = venv_dir / "Scripts" / "python"
    else:
        pip_path = venv_dir / "bin" / "pip"
        python_path = venv_dir / "bin" / "python"
    
    # Install requirements
    print("Installing backend dependencies...")
    result = run_command([str(pip_path), "install", "-r", "requirements.txt"], cwd=backend_dir)
    if result and result.returncode != 0:
        print("Failed to install backend dependencies")
        return False
    
    # Install test dependencies
    test_deps = ["pytest", "pytest-asyncio", "pytest-cov", "httpx"]
    result = run_command([str(pip_path), "install"] + test_deps, cwd=backend_dir)
    if result and result.returncode != 0:
        print("Failed to install test dependencies")
        return False
    
    return str(python_path)


def setup_frontend_environment():
    """Set up the frontend testing environment."""
    frontend_dir = Path(__file__).parent.parent / "frontend"
    
    print("Setting up frontend environment...")
    
    # Check if node_modules exists
    if not (frontend_dir / "node_modules").exists():
        print("Installing frontend dependencies...")
        result = run_command(["npm", "install"], cwd=frontend_dir)
        if result and result.returncode != 0:
            print("Failed to install frontend dependencies")
            return False
    
    return True


def run_backend_tests(python_path, test_type="all", verbose=False):
    """Run backend tests."""
    backend_dir = Path(__file__).parent.parent / "backend"
    
    print(f"\n{'='*50}")
    print("RUNNING BACKEND TESTS")
    print(f"{'='*50}")
    
    # Base pytest command
    cmd = [python_path, "-m", "pytest"]
    
    if verbose:
        cmd.append("-v")
    
    # Add coverage reporting
    cmd.extend(["--cov=app", "--cov-report=term-missing", "--cov-report=html"])
    
    # Select test type
    if test_type == "unit":
        cmd.extend(["tests/test_proxy_models.py", "tests/test_response_parser.py", "tests/test_health_checker.py"])
    elif test_type == "integration":
        cmd.extend(["tests/test_integration.py"])
    elif test_type == "api":
        cmd.extend(["tests/test_api_endpoints.py"])
    else:  # all
        cmd.append("tests/")
    
    # Add async support
    cmd.extend(["-p", "no:warnings", "--asyncio-mode=auto"])
    
    result = run_command(cmd, cwd=backend_dir, capture_output=False)
    
    if result:
        print(f"\nBackend tests completed with exit code: {result.returncode}")
        if result.returncode == 0:
            print("✅ All backend tests passed!")
        else:
            print("❌ Some backend tests failed!")
        return result.returncode == 0
    else:
        print("❌ Failed to run backend tests!")
        return False


def run_frontend_tests(test_type="all", verbose=False):
    """Run frontend tests."""
    frontend_dir = Path(__file__).parent.parent / "frontend"
    
    print(f"\n{'='*50}")
    print("RUNNING FRONTEND TESTS")
    print(f"{'='*50}")
    
    # Base test command
    cmd = ["npm", "test"]
    
    if test_type == "unit":
        cmd.extend(["--", "--testPathPattern=components"])
    elif test_type == "integration":
        cmd.extend(["--", "--testPathPattern=integration"])
    
    # Add CI flag to avoid interactive mode
    env = os.environ.copy()
    env["CI"] = "true"
    
    result = run_command(cmd, cwd=frontend_dir, capture_output=False)
    
    if result:
        print(f"\nFrontend tests completed with exit code: {result.returncode}")
        if result.returncode == 0:
            print("✅ All frontend tests passed!")
        else:
            print("❌ Some frontend tests failed!")
        return result.returncode == 0
    else:
        print("❌ Failed to run frontend tests!")
        return False


def run_linting():
    """Run code linting and formatting checks."""
    print(f"\n{'='*50}")
    print("RUNNING CODE QUALITY CHECKS")
    print(f"{'='*50}")
    
    backend_dir = Path(__file__).parent.parent / "backend"
    frontend_dir = Path(__file__).parent.parent / "frontend"
    
    success = True
    
    # Backend linting
    print("\nChecking backend code quality...")
    
    # Check if flake8 is available
    try:
        result = run_command(["flake8", "--version"])
        if result and result.returncode == 0:
            result = run_command(["flake8", "app/", "tests/"], cwd=backend_dir)
            if result and result.returncode != 0:
                print("❌ Backend linting failed!")
                success = False
            else:
                print("✅ Backend linting passed!")
        else:
            print("⚠️ flake8 not available, skipping backend linting")
    except:
        print("⚠️ flake8 not available, skipping backend linting")
    
    # Frontend linting
    print("\nChecking frontend code quality...")
    
    result = run_command(["npm", "run", "lint", "--if-present"], cwd=frontend_dir)
    if result and result.returncode != 0:
        print("❌ Frontend linting failed!")
        success = False
    else:
        print("✅ Frontend linting passed!")
    
    return success


def run_security_checks():
    """Run security vulnerability checks."""
    print(f"\n{'='*50}")
    print("RUNNING SECURITY CHECKS")
    print(f"{'='*50}")
    
    backend_dir = Path(__file__).parent.parent / "backend"
    frontend_dir = Path(__file__).parent.parent / "frontend"
    
    success = True
    
    # Backend security check
    print("\nChecking backend security...")
    try:
        result = run_command(["safety", "--version"])
        if result and result.returncode == 0:
            result = run_command(["safety", "check"], cwd=backend_dir)
            if result and result.returncode != 0:
                print("❌ Backend security check failed!")
                success = False
            else:
                print("✅ Backend security check passed!")
        else:
            print("⚠️ safety not available, skipping backend security check")
    except:
        print("⚠️ safety not available, skipping backend security check")
    
    # Frontend security check
    print("\nChecking frontend security...")
    result = run_command(["npm", "audit", "--audit-level=moderate"], cwd=frontend_dir)
    if result and result.returncode != 0:
        print("❌ Frontend security check found issues!")
        success = False
    else:
        print("✅ Frontend security check passed!")
    
    return success


def run_performance_tests():
    """Run basic performance tests."""
    print(f"\n{'='*50}")
    print("RUNNING PERFORMANCE TESTS")
    print(f"{'='*50}")
    
    # This is a placeholder for performance tests
    # In a real implementation, you would run load tests, benchmark tests, etc.
    
    print("⚠️ Performance tests not implemented yet")
    print("TODO: Implement load testing for proxy routing")
    print("TODO: Implement benchmark tests for proxy selection algorithms")
    print("TODO: Implement memory usage tests")
    
    return True


def generate_test_report(results):
    """Generate a comprehensive test report."""
    print(f"\n{'='*60}")
    print("TEST EXECUTION SUMMARY")
    print(f"{'='*60}")
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:<30} {status}")
    
    print(f"\nOverall: {passed_tests}/{total_tests} test suites passed")
    
    if passed_tests == total_tests:
        print("🎉 All tests passed! System is ready for deployment.")
        return True
    else:
        print("⚠️ Some tests failed. Please review and fix issues before deployment.")
        return False


def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(description="Run tests for the Intelligent Proxy Rotator")
    parser.add_argument("--backend", action="store_true", help="Run only backend tests")
    parser.add_argument("--frontend", action="store_true", help="Run only frontend tests")
    parser.add_argument("--unit", action="store_true", help="Run only unit tests")
    parser.add_argument("--integration", action="store_true", help="Run only integration tests")
    parser.add_argument("--api", action="store_true", help="Run only API tests")
    parser.add_argument("--lint", action="store_true", help="Run only linting checks")
    parser.add_argument("--security", action="store_true", help="Run only security checks")
    parser.add_argument("--performance", action="store_true", help="Run only performance tests")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--skip-setup", action="store_true", help="Skip environment setup")
    
    args = parser.parse_args()
    
    # Determine test type
    if args.unit:
        test_type = "unit"
    elif args.integration:
        test_type = "integration"
    elif args.api:
        test_type = "api"
    else:
        test_type = "all"
    
    print("🚀 Starting Intelligent Proxy Rotator Test Suite")
    print(f"Test type: {test_type}")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    # Setup environments
    python_path = None
    if not args.skip_setup:
        if not args.frontend:
            python_path = setup_backend_environment()
            if not python_path:
                print("❌ Failed to setup backend environment")
                return 1
        
        if not args.backend:
            if not setup_frontend_environment():
                print("❌ Failed to setup frontend environment")
                return 1
    else:
        # Use system Python if skipping setup
        python_path = sys.executable
    
    # Run specific test types
    if args.lint:
        results["Linting"] = run_linting()
    elif args.security:
        results["Security"] = run_security_checks()
    elif args.performance:
        results["Performance"] = run_performance_tests()
    else:
        # Run main test suites
        if not args.frontend and python_path:
            results["Backend Tests"] = run_backend_tests(python_path, test_type, args.verbose)
        
        if not args.backend:
            results["Frontend Tests"] = run_frontend_tests(test_type, args.verbose)
        
        # Run additional checks for full test run
        if not (args.backend or args.frontend or args.unit or args.integration or args.api):
            results["Code Quality"] = run_linting()
            results["Security"] = run_security_checks()
            # results["Performance"] = run_performance_tests()  # Skip for now
    
    # Generate report
    if results:
        success = generate_test_report(results)
        return 0 if success else 1
    else:
        print("❌ No tests were run!")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)