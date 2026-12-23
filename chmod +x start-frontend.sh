
#!/bin/bash

PROJECT_DIR="$HOME/Downloads/Deepfake_AI_Detection"
FRONTEND_DIR="$PROJECT_DIR/frontend"

if [ ! -f "$FRONTEND_DIR/package.json" ]; then
    echo "ERROR: frontend/package.json not found!"
    exit 1
fi

cd "$FRONTEND_DIR" || exit 1

if [ ! -d "node_modules" ]; then
    npm install
fi

npm run dev
