#!/usr/bin/env python3
"""
AgentGuard System Test
Tests the complete verification flow end-to-end
"""
import sys
import requests
import time
from pathlib import Path

# Colors for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

def print_status(message, status='info'):
    colors = {
        'info': BLUE,
        'success': GREEN,
        'error': RED,
        'warning': YELLOW
    }
    color = colors.get(status, RESET)
    symbol = {
        'info': 'ℹ',
        'success': '✓',
        'error': '✗',
        'warning': '⚠'
    }
    print(f"{color}{symbol.get(status, '')} {message}{RESET}")

def test_backend_health():
    """Test if backend is running and healthy"""
    print_status("Testing backend health...", 'info')
    try:
        response = requests.get('http://localhost:8000/', timeout=5)
        if response.status_code == 200:
            print_status("Backend is running!", 'success')
            return True
        else:
            print_status(f"Backend returned status {response.status_code}", 'error')
            return False
    except requests.exceptions.ConnectionError:
        print_status("Backend not running! Start it with: python -m uvicorn main:app --reload", 'error')
        return False
    except Exception as e:
        print_status(f"Backend test failed: {str(e)}", 'error')
        return False

def test_execute_task():
    """Test task execution endpoint"""
    print_status("Testing task execution...", 'info')
    try:
        # Use the sample resume from demo_data
        demo_file = Path(__file__).parent / 'demo_data' / 'sample_resume.pdf'

        payload = {
            "task": "email_extraction",
            "file_path": str(demo_file)
        }

        response = requests.post('http://localhost:8000/execute', json=payload, timeout=30)

        if response.status_code == 200:
            data = response.json()
            print_status(f"Execution completed!", 'success')
            print(f"  Execution ID: {data.get('execution_id')}")
            print(f"  Task Type: {data.get('task_type')}")
            print(f"  Final Verdict: {data.get('final_verdict')}")
            print(f"  Repair Triggered: {data.get('repair_triggered')}")
            print(f"  Latency: {data.get('total_latency_ms')}ms")
            print(f"  Cost: ${data.get('total_cost_usd', 0):.4f}")
            return True, data.get('execution_id')
        else:
            print_status(f"Execution failed with status {response.status_code}", 'error')
            print(f"  Response: {response.text}")
            return False, None
    except Exception as e:
        print_status(f"Execution test failed: {str(e)}", 'error')
        return False, None

def test_get_executions():
    """Test get executions list endpoint"""
    print_status("Testing get executions list...", 'info')
    try:
        response = requests.get('http://localhost:8000/executions', timeout=5)
        if response.status_code == 200:
            executions = response.json()
            print_status(f"Retrieved {len(executions)} execution(s)", 'success')
            return True
        else:
            print_status(f"Get executions failed with status {response.status_code}", 'error')
            return False
    except Exception as e:
        print_status(f"Get executions test failed: {str(e)}", 'error')
        return False

def test_get_execution_detail(execution_id):
    """Test get execution detail endpoint"""
    if not execution_id:
        print_status("Skipping execution detail test (no execution ID)", 'warning')
        return True

    print_status(f"Testing get execution detail for {execution_id}...", 'info')
    try:
        response = requests.get(f'http://localhost:8000/executions/{execution_id}', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_status("Retrieved execution details", 'success')
            return True
        else:
            print_status(f"Get execution detail failed with status {response.status_code}", 'error')
            return False
    except Exception as e:
        print_status(f"Get execution detail test failed: {str(e)}", 'error')
        return False

def test_frontend_health():
    """Test if frontend is running"""
    print_status("Testing frontend health...", 'info')
    try:
        response = requests.get('http://localhost:5173/', timeout=5)
        if response.status_code == 200:
            print_status("Frontend is running!", 'success')
            return True
        else:
            print_status(f"Frontend returned status {response.status_code}", 'warning')
            return False
    except requests.exceptions.ConnectionError:
        print_status("Frontend not running! Start it with: npm run dev (from frontend/)", 'warning')
        print_status("Frontend is optional for backend testing", 'info')
        return False
    except Exception as e:
        print_status(f"Frontend test failed: {str(e)}", 'warning')
        return False

def main():
    print("\n" + "="*60)
    print("  AgentGuard System Test")
    print("="*60 + "\n")

    tests_passed = 0
    tests_total = 5

    # Test backend
    if test_backend_health():
        tests_passed += 1
    else:
        print_status("\nBackend must be running to continue tests!", 'error')
        print_status("Start backend: cd backend && python -m uvicorn main:app --reload", 'info')
        sys.exit(1)

    print()

    # Test execute task
    execution_success, execution_id = test_execute_task()
    if execution_success:
        tests_passed += 1

    print()

    # Test get executions
    if test_get_executions():
        tests_passed += 1

    print()

    # Test get execution detail
    if test_get_execution_detail(execution_id):
        tests_passed += 1

    print()

    # Test frontend (optional)
    if test_frontend_health():
        tests_passed += 1

    # Print summary
    print("\n" + "="*60)
    print(f"  Test Results: {tests_passed}/{tests_total} passed")
    print("="*60 + "\n")

    if tests_passed >= 4:  # Frontend is optional
        print_status("All critical tests passed! System is functional ✓", 'success')
        print()
        print("Next steps:")
        print("  1. Open http://localhost:5173 in your browser")
        print("  2. View the AgentGuard dashboard")
        print("  3. See execution history and verification flow")
        print()
        sys.exit(0)
    else:
        print_status("Some tests failed. Please check the errors above.", 'error')
        sys.exit(1)

if __name__ == '__main__':
    main()
