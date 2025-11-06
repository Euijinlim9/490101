#!/bin/bash
# ===============================
# Frontend Setup & Run Script
# ===============================

cd "$(dirname "$0")/frontend" || exit

# Install dependencies
echo " Installing NPM dependencies..."
npm install

# Ensure drag-and-drop dependency is included
npm install @hello-pangea/dnd
npm install lucide-react
npm install react-calendar

# Start development server
echo " Starting Vite development server..."
npm run dev
