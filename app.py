from flask import Flask, request, jsonify
from flask_cors import CORS
import pyreadstat
import pandas as pd
import numpy as np
import os
from werkzeug.utils import secure_filename
import json

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'sav'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def convert_numpy_types(obj):
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, pd.Series):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    return obj

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            print(f"Processing file: {filepath}")
            print(f"File size: {os.path.getsize(filepath)} bytes")
            
            # Read SPSS file
            df, meta = pyreadstat.read_sav(filepath)
            print(f"Successfully read SPSS file. Shape: {df.shape}")
            
            # Convert data for JSON serialization
            data = []
            for index, row in df.iterrows():
                row_data = {}
                for col in df.columns:
                    row_data[col] = convert_numpy_types(row[col])
                data.append(row_data)
            print(f"Converted {len(data)} rows of data")
            
            # Extract minimal metadata to avoid JSON corruption
            metadata = {
                'filename': filename,
                'rows': len(df),
                'columns': len(df.columns),
                'column_names': list(df.columns[:10]),  # Only first 10 column names
                'column_labels': {},  # Skip labels initially to reduce size
                'value_labels': {},   # Skip value labels initially
                'variable_types': {}  # Skip variable types initially
            }
            print(f"Extracted minimal metadata for {metadata['columns']} columns")
            
            # Keep file for pagination - don't delete immediately
            print("File processed successfully")
            
            # For large datasets, send minimal initial data to avoid JSON corruption
            # Just send metadata and a few sample values, load actual data on demand
            
            # Create ultra-minimal sample data - empty array to minimize response size
            sample_data = []
            
            metadata['total_rows'] = len(data)
            metadata['displayed_rows'] = 0  # No initial data
            metadata['has_more_rows'] = True
            metadata['displayed_columns'] = 0  # No initial columns
            metadata['has_more_cols'] = True
            metadata['total_columns'] = df.shape[1]  # Store total for reference
            
            limited_data = sample_data
            
            response_data = {
                'success': True,
                'data': limited_data,
                'metadata': metadata
            }
            print(f"Returning response with keys: {list(response_data.keys())}")
            print(f"Response success field: {response_data['success']}")
            print(f"Response data type: {type(response_data['data'])}")
            print(f"Response data length: {len(response_data['data'])}")
            print(f"Response metadata type: {type(response_data['metadata'])}")
            print(f"Total original rows: {len(data)}")
            print(f"Rows being sent: {len(limited_data)}")
            
            # Calculate approximate response size
            import json
            response_json = json.dumps(response_data, default=str)
            print(f"Approximate response size: {len(response_json)} characters")
            
            return jsonify(response_data)
            
        except Exception as e:
            print(f"Error processing file: {str(e)}")
            print(f"Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'error': f'Error processing file: {str(e)}'}), 500
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/fetch_metadata', methods=['POST'])
def fetch_metadata():
    try:
        request_data = request.json
        filename = request_data.get('filename')
        
        # Re-read the file to get full metadata
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File no longer exists'}), 404
            
        df, meta = pyreadstat.read_sav(filepath)
        
        # Return full metadata
        full_metadata = {
            'filename': filename,
            'rows': len(df),
            'columns': len(df.columns),
            'column_names': list(df.columns),
            'column_labels': meta.column_names_to_labels if meta.column_names_to_labels else {},
            'value_labels': {k: v for k, v in meta.value_labels.items()} if meta.value_labels else {},
            'variable_types': {col: str(df[col].dtype) for col in df.columns}
        }
        
        return jsonify({
            'success': True,
            'metadata': full_metadata
        })
        
    except Exception as e:
        print(f"Error fetching metadata: {str(e)}")
        return jsonify({'error': f'Error fetching metadata: {str(e)}'}), 500

@app.route('/fetch_data', methods=['POST'])
def fetch_data():
    try:
        request_data = request.json
        filename = request_data.get('filename')
        offset = request_data.get('offset', 0)
        limit = request_data.get('limit', 100)
        include_all_columns = request_data.get('include_all_columns', False)
        
        # Re-read the file to get more data
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File no longer exists'}), 404
            
        df, meta = pyreadstat.read_sav(filepath)
        
        # Convert data for JSON serialization
        start_idx = offset
        end_idx = min(offset + limit, len(df))
        
        data = []
        for index, row in df.iloc[start_idx:end_idx].iterrows():
            row_data = {}
            # Include all columns if requested, otherwise use existing data structure
            for col in df.columns:
                row_data[col] = convert_numpy_types(row[col])
            data.append(row_data)
        
        # Add column metadata including basic labels
        response_data = {
            'success': True,
            'data': data,
            'offset': offset,
            'limit': limit,
            'total_rows': len(df),
            'has_more': end_idx < len(df),
            'all_columns': df.columns.tolist(),
            'column_names': df.columns.tolist(),
            'basic_labels': {col: col for col in df.columns}  # Use column name as label for now
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Error fetching data: {str(e)}")
        return jsonify({'error': f'Error fetching data: {str(e)}'}), 500

@app.route('/analyze', methods=['POST'])
def analyze_data():
    try:
        data = request.json
        df = pd.DataFrame(data['data'])
        
        analysis = {
            'summary_stats': {},
            'missing_values': {},
            'data_types': {}
        }
        
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                analysis['summary_stats'][col] = {
                    'mean': convert_numpy_types(df[col].mean()),
                    'median': convert_numpy_types(df[col].median()),
                    'std': convert_numpy_types(df[col].std()),
                    'min': convert_numpy_types(df[col].min()),
                    'max': convert_numpy_types(df[col].max()),
                    'count': convert_numpy_types(df[col].count())
                }
            
            analysis['missing_values'][col] = convert_numpy_types(df[col].isnull().sum())
            analysis['data_types'][col] = str(df[col].dtype)
        
        return jsonify(analysis)
        
    except Exception as e:
        return jsonify({'error': f'Error analyzing data: {str(e)}'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(debug=True, port=8080)