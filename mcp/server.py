import sys
import json
from pathlib import Path

# 1. Import the installed 'mcp' SDK BEFORE adding BASE_DIR to sys.path
#    so our local 'mcp/' directory does not shadow the PyPI 'mcp' package.
try:
    # MCP Python SDK v2.x
    from mcp.server.mcpserver import MCPServer
    mcp = MCPServer("Uber-for-Business-Travel-Policy-MCP")
except ModuleNotFoundError:
    # Fallback for MCP Python SDK v1.x
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("Uber-for-Business-Travel-Policy-MCP")

# 2. Now safely add project root so 'src.*' imports resolve cleanly
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from src.tools import (
    lookup_employee_raw,
    validate_trip_raw,
    calculate_reimbursement_raw,
)


@mcp.tool()
def check_employee_eligibility(employee_id: str) -> dict:
    """Check employee travel eligibility status, country, role, and department."""
    return lookup_employee_raw(employee_id)


@mcp.tool()
def validate_trip(
    employee_id: str,
    trip_type: str,
    amount: float,
    time: str = "12:00",
) -> dict:
    """Validate an employee travel request against country policy limits and rules."""
    return validate_trip_raw(employee_id, trip_type, amount, time)


@mcp.tool()
def calculate_reimbursement(
    trip_amount: float,
    policy_limit: float,
    currency: str = "INR",
) -> dict:
    """Calculate reimbursable amount and excess requiring manager review."""
    return calculate_reimbursement_raw(trip_amount, policy_limit, currency)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print("=== MCP Server (SDK v2 Compatible) Tool Discovery & Invocation Check ===")
        print("Server Name:", getattr(mcp, "name", "Uber-for-Business-Travel-Policy-MCP"))
        print("Registered Tools: check_employee_eligibility, validate_trip, calculate_reimbursement")
        print("\n1. check_employee_eligibility('EMP001'):")
        print(json.dumps(check_employee_eligibility("EMP001"), indent=2))
        print("\n2. validate_trip('EMP001', 'Airport', 2500, '22:30'):")
        print(json.dumps(validate_trip("EMP001", "Airport", 2500, "22:30"), indent=2))
        print("\n3. calculate_reimbursement(2500, 2000, 'INR'):")
        print(json.dumps(calculate_reimbursement(2500, 2000, "INR"), indent=2))
    else:
        mcp.run()