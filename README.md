# SPSS Visualizer Backend

Python Flask API for processing SPSS (.sav) files and providing statistical analysis.

## Installation

1. Install Poetry (if not already installed):
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. Install dependencies:
   ```bash
   poetry install
   ```

## Usage

1. Start the development server:
   ```bash
   poetry run python app.py
   ```

2. The API will be available at `http://localhost:8080`

## API Endpoints

- `POST /upload` - Upload and process SPSS files
- `POST /analyze` - Generate statistical analysis
- `GET /health` - Health check endpoint

## Development

- Run with Poetry: `poetry run python app.py`
- Install new dependencies: `poetry add <package>`
- Add dev dependencies: `poetry add --group dev <package>`
- Format code: `poetry run black .`
- Type checking: `poetry run mypy .`
- Run tests: `poetry run pytest`

## Requirements

- Python 3.9+
- Poetry for dependency management