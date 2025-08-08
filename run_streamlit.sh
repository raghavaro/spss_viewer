#!/bin/bash
echo "🚀 Starting SPSS Visualizer..."
echo "📊 Open your browser to: http://localhost:8501"
echo "🔧 Press Ctrl+C to stop the application"
echo ""
poetry run streamlit run streamlit_app.py --server.port 8501