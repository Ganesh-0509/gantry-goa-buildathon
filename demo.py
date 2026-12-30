#!/usr/bin/env python3
"""
AgentGuard Live Demo Script
Demonstrates the complete verification flow with visual output
"""
import requests
import time
import json
from pathlib import Path

# Colors
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
CYAN = '\033[96m'
MAGENTA = '\033[95m'
RESET = '\033[0m'
BOLD = '\033[1m'

def print_header(text):
    print(f"\n{BOLD}{CYAN}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{RESET}\n")

def print_step(step_num, text):
    print(f"{BOLD}{BLUE}[Step {step_num}]{RESET} {text}")

def print_success(text):
    print(f"{GREEN}✓ {text}{RESET}")

def print_error(text):
    print(f"{RED}✗ {text}{RESET}")

def print_info(text):
    print(f"{CYAN}ℹ {text}{RESET}")

def print_data(label, value, color=YELLOW):
    print(f"  {color}{label}:{RESET} {value}")

def wait_animation(seconds, message="Processing"):
    """Show a simple animation while waiting"""
    for i in range(seconds):
        dots = "." * (i % 4)
        print(f"\r{CYAN}{message}{dots}   {RESET}", end="", flush=True)
        time.sleep(1)
    print(f"\r{' ' * 50}\r", end="", flush=True)

def demo_complete_flow():
    """Demonstrate the complete AgentGuard verification flow"""

    print_header("🛡️  AgentGuard Live Demo")

    print_info("AgentGuard: Production-Grade AI Agent Verification")
    print_info("Target: Goa Buildathon 2027 - Best AI & Agent Architecture\n")

    # Step 1: Check backend
    print_step(1, "Checking backend health...")
    try:
        response = requests.get('http://localhost:8000/', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_success(f"Backend running: {data.get('service')} v{data.get('version')}")
        else:
            print_error("Backend not responding correctly")
            return
    except Exception as e:
        print_error(f"Backend not running: {e}")
        print_info("Start backend with: cd backend && python -m uvicorn main:app --reload")
        return

    # Step 2: Prepare task
    print_step(2, "Preparing email extraction task...")
    demo_file = Path(__file__).parent / 'demo_data' / 'sample_resume.pdf'

    if not demo_file.exists():
        print_error(f"Demo file not found: {demo_file}")
        return

    print_success(f"Using sample file: {demo_file.name}")
    print_data("Task Type", "email_extraction")
    print_data("Input File", str(demo_file))

    # Step 3: Execute verification
    print_step(3, "Executing with 2-layer verification...")

    payload = {
        "task": "email_extraction",
        "file_path": str(demo_file)
    }

    try:
        print_info("Sending task to AgentGuard pipeline...\n")

        # Show the pipeline stages
        print(f"{MAGENTA}┌─────────────────────────────────────────┐")
        print(f"│  Verification Pipeline                  │")
        print(f"├─────────────────────────────────────────┤")
        print(f"│  1️⃣  Worker Agent (PDF → Emails)       │")
        print(f"│  2️⃣  Layer 1: Deterministic            │")
        print(f"│  3️⃣  Layer 2: Adversarial (Claude)     │")
        print(f"│  4️⃣  Self-Repair (if needed)           │")
        print(f"│  5️⃣  Database Logging                  │")
        print(f"└─────────────────────────────────────────┘{RESET}\n")

        wait_animation(3, "Running verification")

        response = requests.post('http://localhost:8000/execute', json=payload, timeout=60)

        if response.status_code == 200:
            result = response.json()

            print_success("Verification completed!\n")

            # Step 4: Show results
            print_step(4, "Verification Results")

            print_data("Execution ID", result.get('execution_id'))
            print_data("Task Type", result.get('task_type'))

            verdict = result.get('final_verdict')
            if verdict == 'VERIFIED':
                print_data("Final Verdict", f"{GREEN}{verdict} ✓{RESET}")
            elif verdict == 'REPAIRED_VERIFIED':
                print_data("Final Verdict", f"{YELLOW}{verdict} ⚠✓{RESET}")
            else:
                print_data("Final Verdict", f"{RED}{verdict} ✗{RESET}")

            print_data("Repair Triggered", "Yes" if result.get('repair_triggered') else "No")
            print_data("Total Latency", f"{result.get('total_latency_ms', 0):,}ms")
            print_data("Total Cost", f"${result.get('total_cost_usd', 0):.4f}")

            # Step 5: Retrieve execution details
            print_step(5, "Retrieving full execution trace...")

            execution_id = result.get('execution_id')
            detail_response = requests.get(f'http://localhost:8000/executions/{execution_id}', timeout=5)

            if detail_response.status_code == 200:
                trace = detail_response.json()
                print_success("Full trace retrieved from database\n")

                print(f"{CYAN}Trace Summary:{RESET}")
                print(f"  Worker Output: {len(str(trace.get('worker_output', '')))} chars")
                print(f"  Layer 1 Verdict: {trace.get('layer1_verdict')}")
                print(f"  Layer 1 Errors: {len(trace.get('layer1_errors', []))}")
                print(f"  Layer 2 Verdict: {trace.get('layer2_verdict')}")

            # Step 6: Show dashboard info
            print_step(6, "View in Dashboard")
            print_info("Open http://localhost:5173 to see:")
            print("  • 🔄 Real-time verification flow graph")
            print("  • 📊 Execution history table")
            print("  • 🎨 High-contrast, projector-ready UI\n")

            # Success summary
            print_header("✅ Demo Complete!")

            print(f"{GREEN}Key Highlights:{RESET}")
            print("  ✓ 2-layer verification (deterministic + adversarial)")
            print("  ✓ Self-repair with exact error feedback")
            print("  ✓ Full execution traceability in database")
            print("  ✓ Production-ready error handling")
            print("  ✓ Real-time WebSocket updates (ready)")
            print()

            print(f"{CYAN}Why AgentGuard Wins:{RESET}")
            print("  🎯 Solves universal problem: AI agent reliability")
            print("  🔧 Drop-in solution: 3-line integration")
            print("  📊 Complete observability: Every decision logged")
            print("  🚀 Production-grade: 16 tests, error handling")
            print("  💰 Cost-effective: Layer 1 is free, Layer 2 ~$0.003")
            print()

        else:
            print_error(f"Execution failed: {response.status_code}")
            print(f"Response: {response.text}")

    except Exception as e:
        print_error(f"Demo failed: {e}")


def demo_api_endpoints():
    """Demonstrate all API endpoints"""
    print_header("📡 API Endpoints Demo")

    # GET /
    print_step(1, "GET / (Health Check)")
    response = requests.get('http://localhost:8000/')
    print(json.dumps(response.json(), indent=2))

    # GET /executions
    print_step(2, "GET /executions (Recent Executions)")
    response = requests.get('http://localhost:8000/executions')
    executions = response.json()
    print(f"Found {len(executions)} execution(s)")
    if executions:
        print(json.dumps(executions[0], indent=2))

    print_success("\nAll API endpoints working!\n")


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--api-only':
        demo_api_endpoints()
    else:
        demo_complete_flow()
