#!/usr/bin/env python3

import json
import os
import subprocess
import sys


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result


def check_dependencies():
    result = run(["which", "neon"])
    if result.returncode != 0:
        print(
            "Error: neonctl is not installed. Install it with: npm install -g neonctl"
        )
        sys.exit(1)


def check_auth():
    creds_file = os.path.expanduser("~/.config/neonctl/credentials.json")
    if not os.environ.get("NEON_API_KEY") and not os.path.exists(creds_file):
        print("Not authenticated with Neon. Starting authentication...")
        result = subprocess.run(["neon", "auth"])
        if result.returncode != 0:
            print("Error: Authentication failed.")
            sys.exit(1)


def get_me():
    result = run(["neon", "me", "-o", "json"])
    if result.returncode != 0:
        print("Error: Failed to retrieve Neon user info.")
        sys.exit(1)
    data = json.loads(result.stdout)
    return data["login"]


def get_branches():
    result = run(["neon", "branches", "list", "-o", "json"])
    if result.returncode != 0:
        print("Error: Failed to list branches.")
        sys.exit(1)
    branches = json.loads(result.stdout)
    return [b for b in branches if not b.get("default", False)]


def select_or_create_branch(branches):
    if branches:
        print("\nAvailable branches:")
        for i, b in enumerate(branches, 1):
            print(f"  {i}) {b['name']} ({b['id']})")
        print()
        selection = input(
            "Select a branch number (or press Enter to create a new one): "
        ).strip()

        if selection:
            try:
                idx = int(selection) - 1
                if 0 <= idx < len(branches):
                    return branches[idx]["name"], branches[idx]["id"]
                else:
                    print("Invalid selection, please try again.")
                    return select_or_create_branch(branches)
            except ValueError:
                print("Invalid selection, please try again.")
                return select_or_create_branch(branches)
    else:
        print("No non-default branches found.")

    # Create a new branch
    name = input("Enter a name for the new branch: ").strip()
    if not name:
        print("Error: Branch name cannot be empty.")
        sys.exit(1)

    print(f"Creating branch '{name}'...")
    result = run(["neon", "branches", "create", "--name", name, "-o", "json"])
    if result.returncode != 0:
        print("Error: Failed to create branch.")
        sys.exit(1)

    data = json.loads(result.stdout)
    return data["branch"]["name"], data["branch"]["id"]


def main():
    check_dependencies()
    check_auth()

    login = get_me()
    print(f"NEON_DB_ME set to: {login}")

    branches = get_branches()
    branch_name, branch_id = select_or_create_branch(branches)

    print(f"NEON_DB_BRANCH set to: {branch_name}")
    print(f"NEON_DB_BRANCH_ID set to: {branch_id}")

    with open(".neon_env", "w") as f:
        f.write(f"export NEON_DB_ME={login}\n")
        f.write(f"export NEON_DB_BRANCH={branch_name}\n")
        f.write(f"export NEON_DB_BRANCH_ID={branch_id}\n")

    print("\nEnvironment written to .neon_env")


if __name__ == "__main__":
    main()
