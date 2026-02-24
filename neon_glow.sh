#!/bin/bash

if ! command -v neon &> /dev/null; then
    echo "Error: neonctl is not installed. Install it with: npm install -g neonctl"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed."
    exit 1
fi

CREDS_FILE="$HOME/.config/neonctl/credentials.json"

if [ -z "$NEON_API_KEY" ] && [ ! -f "$CREDS_FILE" ]; then
    echo "Not authenticated with Neon. Starting authentication..."
    neon auth
    if [ $? -ne 0 ]; then
        echo "Error: Authentication failed."
        exit 1
    fi
fi

NEON_OUTPUT=$(neon me -o json 2>&1)

if [ $? -ne 0 ]; then
    echo "Error: Failed to retrieve Neon user info."
    exit 1
fi

export NEON_DB_ME=$(echo "$NEON_OUTPUT" | python3 -c "import sys,json; print(json.load(sys.stdin)['login'])")
echo "NEON_DB_ME set to: $NEON_DB_ME"

echo ""
echo "Fetching non-default branches..."

BRANCHES_JSON=$(neon branches list -o json)

# Build parallel arrays of names and ids
BRANCH_NAMES=$(echo "$BRANCHES_JSON" | python3 -c "
import sys, json
branches = json.load(sys.stdin)
non_default = [b['name'] for b in branches if not b.get('default', False)]
print('\n'.join(non_default))
")

BRANCH_IDS=$(echo "$BRANCHES_JSON" | python3 -c "
import sys, json
branches = json.load(sys.stdin)
non_default = [b['id'] for b in branches if not b.get('default', False)]
print('\n'.join(non_default))
")

if [ -z "$BRANCH_NAMES" ]; then
    echo "No non-default branches found."
else
    echo "Available branches:"
    i=1
    while IFS= read -r branch; do
        ID=$(echo "$BRANCH_IDS" | sed -n "${i}p")
        echo "  $i) $branch ($ID)"
        ((i++))
    done <<< "$BRANCH_NAMES"
    echo ""
    read -p "Select a branch number (or press Enter to create a new one): " SELECTION

    if [ -n "$SELECTION" ]; then
        SELECTED_BRANCH=$(echo "$BRANCH_NAMES" | sed -n "${SELECTION}p")
        SELECTED_ID=$(echo "$BRANCH_IDS" | sed -n "${SELECTION}p")
        if [ -n "$SELECTED_BRANCH" ]; then
            export NEON_DB_BRANCH="$SELECTED_BRANCH"
            export NEON_DB_BRANCH_ID="$SELECTED_ID"
            echo "NEON_DB_BRANCH set to: $NEON_DB_BRANCH"
            echo "NEON_DB_BRANCH_ID set to: $NEON_DB_BRANCH_ID"
            exit 0
        else
            echo "Invalid selection."
        fi
    fi
fi

# Create a new branch
read -p "Enter a name for the new branch: " NEW_BRANCH_NAME
if [ -z "$NEW_BRANCH_NAME" ]; then
    echo "Error: Branch name cannot be empty."
    exit 1
fi

echo "Creating branch '$NEW_BRANCH_NAME'..."
CREATE_OUTPUT=$(neon branches create --name "$NEW_BRANCH_NAME" -o json)

if [ $? -ne 0 ]; then
    echo "Error: Failed to create branch."
    exit 1
fi

export NEON_DB_BRANCH="$NEW_BRANCH_NAME"
export NEON_DB_BRANCH_ID=$(echo "$CREATE_OUTPUT" | python3 -c "import sys,json; print(json.load(sys.stdin)['branch']['id'])")
echo "NEON_DB_BRANCH set to: $NEON_DB_BRANCH"
echo "NEON_DB_BRANCH_ID set to: $NEON_DB_BRANCH_ID"
