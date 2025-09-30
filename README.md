# PDF Data Extractor

A Flask web application that extracts text, tables, and financial data from PDF documents, specifically designed to handle complex financial documents.

## Features

- **Multi-method text extraction**: Uses PyPDF2 and pdfplumber for comprehensive text extraction
- **Advanced table detection**: Employs tabula-py, camelot, and pdfplumber for robust table extraction
- **Financial data pattern recognition**: Automatically identifies amounts, dates, percentages, and financial terms
- **Web interface**: Clean, responsive UI with drag-and-drop file upload
- **Multiple output formats**: Organized results in tabs (Raw Text, Tables, Financial Data, Metadata)

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Install system dependencies for camelot (if using Windows):
```bash
# For Windows, you may need to install additional dependencies
# Follow camelot installation guide: https://camelot-py.readthedocs.io/en/master/user/install.html
```

## Usage

1. Start the Flask application:
```bash
python app.py
```

2. Open your browser and navigate to `http://localhost:5000`

3. Upload a PDF file using drag-and-drop or the file picker

4. Click "Extract Data" to process the document

5. View results in organized tabs:
   - **Raw Text**: Complete extracted text content
   - **Tables**: Structured data from detected tables
   - **Financial Data**: Extracted amounts, dates, percentages, and terms
   - **Metadata**: Document properties and information

## Supported Financial Document Types

- Financial statements
- Balance sheets
- Income statements
- Bank statements
- Investment reports
- Tax documents
- Insurance documents

## Technical Details

### Text Extraction Methods
- **PyPDF2**: Basic text extraction for standard PDFs
- **pdfplumber**: Advanced extraction for complex layouts and scanned documents

### Table Extraction Methods
- **tabula-py**: Good for simple, well-formatted tables
- **camelot**: Excellent for complex tables with merged cells
- **pdfplumber**: Reliable table structure detection

### Financial Pattern Recognition
- Currency amounts in various formats ($1,234.56, USD 1234, etc.)
- Date formats (MM/DD/YYYY, YYYY-MM-DD, Month DD, YYYY)
- Percentage values
- Account numbers
- Common financial terminology

## API Endpoints

### POST /extract
Upload and extract data from a PDF file.

**Request**: Multipart form data with 'file' field containing PDF
**Response**: JSON object with extracted data

```json
{
  "text": "Extracted text content...",
  "tables": [
    {
      "method": "tabula",
      "table_id": "tabula_0",
      "data": [...],
      "columns": [...],
      "shape": [rows, cols]
    }
  ],
  "financial_data": {
    "amounts": ["$1,234.56", ...],
    "dates": ["12/31/2023", ...],
    "percentages": ["5.2%", ...],
    "account_numbers": [...],
    "financial_terms": [...]
  },
  "metadata": {
    "title": "Document Title",
    "num_pages": 5,
    ...
  },
  "success": true,
  "errors": []
}
```

## Configuration

- Maximum file size: 16MB (configurable in app.py)
- Supported file types: PDF only
- Output format: JSON with structured data

## Error Handling

The application includes comprehensive error handling for:
- Invalid file types
- Corrupted PDFs
- Extraction failures
- Network errors
- File size limits

## Performance Notes

- Processing time varies based on document complexity and size
- Table extraction may take longer for documents with many complex tables
- Memory usage scales with document size and number of tables