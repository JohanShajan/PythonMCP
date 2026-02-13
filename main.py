import sqlite3
import os
import sys
from pathlib import Path
from typing import Final
from fastmcp import FastMCP
from pydantic import BaseModel, Field
import math


# --------------------------------------------------
# Safe Writable Location (FastMCP Compatible)
# --------------------------------------------------

HOME_DIR: Final[Path] = Path.home()
DATA_DIR: Final[Path] = HOME_DIR / ".expense_mcp"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH: Final[Path] = DATA_DIR / "expense.db"

print(f"[DEBUG] Database path: {DB_PATH}", file=sys.stderr)

def get_connection() -> sqlite3.Connection:
    conn: sqlite3.Connection = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

init_db()

# --------------------------------------------------
# Create MCP Server
# --------------------------------------------------
mcp: FastMCP = FastMCP("expense-server")

# --------------------------------------------------
# Tool Schemas
# --------------------------------------------------
class AddExpenseInput(BaseModel):
    amount: float = Field(..., gt=0)
    category: str

class EMIInput(BaseModel):
    principal: float = Field(..., gt=0)
    rate: float = Field(..., gt=0)
    months: int = Field(..., gt=0)

# --------------------------------------------------
# Tools
# --------------------------------------------------

@mcp.tool()
def addExpense(amount: float, category: str) -> str:
    """
    Add an expense with amount and category.
    """
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO expenses (amount, category) VALUES (?, ?)",
            (amount, category),
        )
        conn.commit()

    return "Expense added successfully"


@mcp.tool()
def getTotalExpense() -> str:
    """
    Get total expense recorded.
    """
    with get_connection() as conn:
        row = conn.execute(
            "SELECT SUM(amount) AS total FROM expenses"
        ).fetchone()

    total: float = row["total"] if row["total"] else 0.0
    return f"Total expense: {total}"


@mcp.tool()
def add(a: float, b: float) -> str:
    """
    Add two numbers.
    """
    result: float = a + b
    return f"Result: {result}"


@mcp.tool()
def subtract(a: float, b: float) -> str:
    """
    Subtract two numbers.
    """
    result: float = a - b
    return f"Result: {result}"


@mcp.tool()
def emi(principal: float, rate: float, months: int) -> str:
    """
    Calculate monthly EMI.
    Rate should be annual percentage.
    """
    r: float = rate / 12 / 100

    if r == 0:
        emi_value: float = principal / months
    else:
        emi_value = (
            principal * r * math.pow(1 + r, months)
        ) / (math.pow(1 + r, months) - 1)

    return f"Monthly EMI: {emi_value:.2f}"


# --------------------------------------------------
# Run Server (Claude FastMCP Entry)
# --------------------------------------------------
if __name__ == "__main__":
    mcp.run()
