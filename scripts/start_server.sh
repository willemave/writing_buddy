#!/bin/bash
# Start the FastAPI development server

set -e

# Ensure we're in the project root
cd "$(dirname "$0")/.."

# Create data directory if needed
mkdir -p data/storage

# Run with uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
