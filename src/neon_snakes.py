#!/usr/bin/env python3

import json
import os
import subprocess
import sys

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Neon DB setup tool")
console = Console()


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def check_dependencies():
    if run(["which", "neon"]).returncode != 0:
        console.print(
            "[red]Error:[/red] neonctl is not installed. Run: npm install -g neonctl"
        )
        raise typer.Exit(1)


def check_auth():
    creds_file = os.path.expanduser("~/.config/neonctl/credentials.json")
    if not os.environ.get("NEON_API_KEY") and not os.path.exists(creds_file):
        console.print(
            "[yellow]Not authenticated with Neon. Starting authentication...[/yellow]"
        )
        result = subprocess.run(["neon", "auth"])
        if result.returncode != 0:
            console.print("[red]Error:[/red] Authentication failed.")
            raise typer.Exit(1)


def get_me():
    result = run(["neon", "me", "-o", "json"])
    if result.returncode != 0:
        console.print("[red]Error:[/red] Failed to retrieve Neon user info.")
        raise typer.Exit(1)
    return json.loads(result.stdout)["login"]


def get_branches():
    result = run(["neon", "branches", "list", "-o", "json"])
    if result.returncode != 0:
        console.print("[red]Error:[/red] Failed to list branches.")
        raise typer.Exit(1)
    branches = json.loads(result.stdout)
    return [b for b in branches if not b.get("default", False)]


def select_or_create_branch(branches):
    if branches:
        table = Table("No.", "Branch Name", "ID")
        for i, b in enumerate(branches, 1):
            table.add_row(str(i), b["name"], b["id"])
        console.print(table)

        selection = typer.prompt(
            "\nSelect a branch number (or press Enter to create a new one)", default=""
        )

        if selection:
            try:
                idx = int(selection) - 1
                if 0 <= idx < len(branches):
                    return branches[idx]["name"], branches[idx]["id"]
                else:
                    console.print(
                        "[yellow]Invalid selection, please try again.[/yellow]"
                    )
                    return select_or_create_branch(branches)
            except ValueError:
                console.print("[yellow]Invalid selection, please try again.[/yellow]")
                return select_or_create_branch(branches)
    else:
        console.print("[yellow]No non-default branches found.[/yellow]")

    name = typer.prompt("Enter a name for the new branch")
    if not name:
        console.print("[red]Error:[/red] Branch name cannot be empty.")
        raise typer.Exit(1)

    console.print(f"[blue]Creating branch '{name}'...[/blue]")
    result = run(["neon", "branches", "create", "--name", name, "-o", "json"])
    if result.returncode != 0:
        console.print("[red]Error:[/red] Failed to create branch.")
        raise typer.Exit(1)

    data = json.loads(result.stdout)
    return data["branch"]["name"], data["branch"]["id"]


@app.command()
def setup():
    """Set up Neon DB environment variables."""
    check_dependencies()
    check_auth()

    login = get_me()
    console.print(f"[green]✓[/green] Logged in as: [bold]{login}[/bold]")

    branches = get_branches()
    branch_name, branch_id = select_or_create_branch(branches)

    console.print(
        f"\n[green]✓[/green] Branch: [bold]{branch_name}[/bold] ({branch_id})"
    )

    with open(".neon_env", "w") as f:
        f.write(f"export NEON_DB_ME={login}\n")
        f.write(f"export NEON_DB_BRANCH={branch_name}\n")
        f.write(f"export NEON_DB_BRANCH_ID={branch_id}\n")

    console.print("[green]✓[/green] Environment written to .neon_env")


if __name__ == "__main__":
    app()
