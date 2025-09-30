from flask import Flask, request, jsonify, render_template
import os
import traceback
import time
from pdf_extractor import PDFExtractor
import tempfile

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/extract', methods=['POST'])
def extract_pdf():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.lower().endswith('.pdf'):
        return jsonify({'error': 'File must be a PDF'}), 400
    
    tmp_file_path = None
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file_path = tmp_file.name
            file.save(tmp_file_path)
        
        # Extract data (file is now closed, so libraries can access it)
        extractor = PDFExtractor()
        result = extractor.extract_all_data(tmp_file_path)
        
        return jsonify(result)
        
    except Exception as e:
        # Print full traceback for debugging
        print(f"Error during extraction: {str(e)}")
        print("Full traceback:")
        traceback.print_exc()
        
        return jsonify({
            'error': f'Extraction failed: {str(e)}',
            'success': False,
            'errors': [str(e)]
        }), 500
        
    finally:
        # Clean up temp file with retry logic for Windows
        if tmp_file_path and os.path.exists(tmp_file_path):
            import time
            for attempt in range(3):
                try:
                    os.unlink(tmp_file_path)
                    break
                except PermissionError:
                    if attempt < 2:
                        time.sleep(0.1)  # Wait a bit and retry
                    else:
                        print(f"Warning: Could not delete temporary file {tmp_file_path}")
                except Exception as cleanup_error:
                    print(f"Warning: Error cleaning up temp file: {cleanup_error}")
                    break

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)