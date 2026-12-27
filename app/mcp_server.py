"""MCP server (stdio): the only path from the agent to Postgres.

There is no free-form SQL tool. Each tool runs one fixed, parameterised query, and
the database role can only read, plus add tickets.
"""
import os
import re
from typing import Literal

import psycopg
from mcp.server.fastmcp import FastMCP
from psycopg.rows import dict_row

mcp = FastMCP("hr-it-database", log_level="WARNING")


def run(sql, params):
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=5) as conn:
        return conn.execute(sql, params).fetchall()


def clean_id(employee_id):
    value = employee_id.strip().upper()
    if not re.fullmatch(r"E\d{3}", value):
        raise ValueError("Employee IDs look like E102.")
    if not run("SELECT 1 FROM employees WHERE id = %s", (value,)):
        raise ValueError(f"No employee with ID {value}.")
    return value


@mcp.tool()
def get_leave_balance(employee_id: str) -> list[dict]:
    """Annual and sick leave for one employee: total, used and remaining days."""
    return run(
        """SELECT leave_type, total_days, used_days, total_days - used_days AS remaining_days
           FROM leave_balances WHERE employee_id = %s ORDER BY leave_type""",
        (clean_id(employee_id),),
    )


@mcp.tool()
def get_employee(employee_id: str) -> dict:
    """Name, department, job title, manager, joining date and contact details of one employee."""
    return run(
        """SELECT e.id, e.name, e.department, e.job_title, m.name AS manager,
                  e.joined_on::text AS joined_on, e.email, e.phone
           FROM employees e LEFT JOIN employees m ON m.id = e.manager_id WHERE e.id = %s""",
        (clean_id(employee_id),),
    )[0]


@mcp.tool()
def get_devices(employee_id: str) -> list[dict]:
    """Company devices issued to one employee, with issue date."""
    return run(
        "SELECT asset_tag, model, issued_on::text AS issued_on FROM devices WHERE employee_id = %s",
        (clean_id(employee_id),),
    )


@mcp.tool()
def get_tickets(employee_id: str) -> list[dict]:
    """HR and IT tickets raised by one employee, newest first."""
    return run(
        """SELECT id, category, priority, summary, status, created_at::date::text AS created_on
           FROM tickets WHERE employee_id = %s ORDER BY id DESC LIMIT 10""",
        (clean_id(employee_id),),
    )


@mcp.tool()
def create_ticket(
    employee_id: str,
    category: Literal["HR", "IT"],
    summary: str,
    priority: Literal["normal", "urgent"] = "normal",
) -> dict:
    """Create a helpdesk ticket. Use only when the employee asks for a ticket."""
    return run(
        """INSERT INTO tickets (employee_id, category, priority, summary)
           VALUES (%s, %s, %s, %s) RETURNING id, category, priority, summary, status""",
        (clean_id(employee_id), category, priority, summary.strip()),
    )[0]


if __name__ == "__main__":
    mcp.run()
