#!/usr/bin/env bash
# MarketplaceOS -- quick start script
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colours for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}   MarketplaceOS -- E-commerce Marketplace  ${NC}"
echo -e "${GREEN}============================================${NC}"

# Create virtual environment if it does not exist
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install -q -r requirements.txt

# Create instance directory
mkdir -p instance

# Run the application
echo ""
echo -e "${GREEN}Starting MarketplaceOS on port 8021...${NC}"
echo -e "Open http://localhost:8021 in your browser"
echo ""
export MARKETPLACEOS_PORT=8021
python app.py
