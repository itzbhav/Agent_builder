#!/bin/bash
# Run the AgentBuilder backend server

echo "Starting AgentBuilder Backend API..."
echo "Server will be available at http://localhost:8000"
echo "API docs available at http://localhost:8000/docs"
echo ""

cd "$(dirname "$0")"
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000