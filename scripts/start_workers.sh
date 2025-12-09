#!/bin/bash
# Start the arq workers for background job processing

set -e

# Ensure we're in the project root
cd "$(dirname "$0")/.."

# Run arq worker
arq app.services.queue.WorkerSettings
