#!/bin/bash
# Start the React frontend

echo "Starting AgentBuilder Frontend..."
echo "Frontend will be available at http://localhost:3000"
echo "Make sure the backend is running at http://localhost:8000"
echo ""

# Install dependencies if node_modules doesn't exist
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
    echo ""
fi

# Start the development server
npm run dev