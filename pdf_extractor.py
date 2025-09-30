import PyPDF2
import pdfplumber
import pandas as pd
import tabula
import camelot
import re
import subprocess
import os
import hashlib
from typing import Dict, List, Any

class PDFExtractor:
    def __init__(self):
        self.text_content = ""
        self.tables = []
        self.metadata = {}
    
    def extract_all_data(self, pdf_path: str) -> Dict[str, Any]:
        """Extract all available data from PDF"""
        result = {
            'text': '',
            'tables': [],
            'metadata': {},
            'success': True,
            'errors': []
        }
        
        try:
            # Validate file exists
            if not os.path.exists(pdf_path):
                raise FileNotFoundError(f"PDF file not found: {pdf_path}")
            
            # Extract text using both methods and combine
            try:
                pypdf2_text = self.extract_text_pypdf2(pdf_path)
                pypdf2_text = str(pypdf2_text) if pypdf2_text is not None else ""
            except Exception as e:
                print(f"PyPDF2 text extraction failed: {e}")
                pypdf2_text = ""
            
            try:
                pdfplumber_text = self.extract_text_pdfplumber(pdf_path)
                pdfplumber_text = str(pdfplumber_text) if pdfplumber_text is not None else ""
            except Exception as e:
                print(f"pdfplumber text extraction failed: {e}")
                pdfplumber_text = ""
            
            # Use the longer text result (usually more complete)
            result['text'] = pdfplumber_text if len(pdfplumber_text) > len(pypdf2_text) else pypdf2_text
            
            # Extract metadata
            try:
                result['metadata'] = self.extract_metadata(pdf_path)
            except Exception as e:
                print(f"Metadata extraction failed: {e}")
                result['errors'].append(f"Metadata extraction failed: {e}")
            
            # Extract tables using multiple methods
            try:
                result['tables'] = self.extract_tables_comprehensive(pdf_path)
            except Exception as e:
                print(f"Table extraction failed: {e}")
                result['errors'].append(f"Table extraction failed: {e}")
                result['tables'] = []
            
            # Financial data extraction removed as requested
            
        except Exception as e:
            print(f"Critical error in extract_all_data: {e}")
            result['success'] = False
            result['errors'].append(str(e))
        
        return result
    
    def extract_text_pypdf2(self, pdf_path: str) -> str:
        """Extract text using PyPDF2"""
        text = ""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += str(page_text) + "\n"
        except Exception as e:
            print(f"PyPDF2 extraction error: {e}")
        
        return text if text else ""
    
    def extract_text_pdfplumber(self, pdf_path: str) -> str:
        """Extract text using pdfplumber (better for complex layouts)"""
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += str(page_text) + "\n"
        except Exception as e:
            print(f"pdfplumber extraction error: {e}")
        
        return text if text else ""
    
    def extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata"""
        metadata = {}
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                if pdf_reader.metadata:
                    metadata = {
                        'title': str(pdf_reader.metadata.get('/Title', '')),
                        'author': str(pdf_reader.metadata.get('/Author', '')),
                        'subject': str(pdf_reader.metadata.get('/Subject', '')),
                        'creator': str(pdf_reader.metadata.get('/Creator', '')),
                        'producer': str(pdf_reader.metadata.get('/Producer', '')),
                        'creation_date': str(pdf_reader.metadata.get('/CreationDate', '')),
                        'modification_date': str(pdf_reader.metadata.get('/ModDate', ''))
                    }
                metadata['num_pages'] = len(pdf_reader.pages)
        except Exception as e:
            print(f"Metadata extraction error: {e}")
        
        return metadata
    
    def extract_tables_comprehensive(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract tables using multiple methods and remove duplicates"""
        all_tables = []
        
        # Try camelot first (usually best quality for complex tables)
        camelot_tables = self._extract_camelot_tables(pdf_path)
        all_tables.extend(camelot_tables)
        
        # Try tabula if Java is available (good for simple tables)
        tabula_tables = self._extract_tabula_tables(pdf_path)
        all_tables.extend(tabula_tables)
        
        # Only use pdfplumber if we haven't found enough tables with other methods
        if len(all_tables) < 3:  # Adjust this threshold as needed
            pdfplumber_tables = self._extract_pdfplumber_tables(pdf_path)
            all_tables.extend(pdfplumber_tables)
        
        # Final deduplication across all methods
        unique_tables = self._remove_duplicate_tables(all_tables)
        
        print(f"Total tables before deduplication: {len(all_tables)}")
        print(f"Total unique tables after deduplication: {len(unique_tables)}")
        
        return unique_tables
    
    def _extract_camelot_tables(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract tables using camelot"""
        tables = []
        try:
            camelot_tables = camelot.read_pdf(pdf_path, pages='all')
            for i, table in enumerate(camelot_tables):
                df = table.df
                if not df.empty and df.shape[0] > 1:  # Must have at least 2 rows
                    tables.append({
                        'method': 'camelot',
                        'table_id': f'camelot_{i}',
                        'data': df.to_dict('records'),
                        'columns': df.columns.tolist(),
                        'shape': df.shape,
                        'accuracy': table.accuracy if hasattr(table, 'accuracy') else None
                    })
            print(f"Camelot found {len(tables)} tables")
        except Exception as e:
            print(f"Camelot extraction error: {e}")
        return tables
    
    def _extract_tabula_tables(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract tables using tabula-py"""
        tables = []
        try:
            # Check if Java is available
            subprocess.run(['java', '-version'], capture_output=True, check=True)
            
            tabula_tables = tabula.read_pdf(pdf_path, pages='all', multiple_tables=True)
            for i, table in enumerate(tabula_tables):
                if not table.empty and table.shape[0] > 1:  # Must have at least 2 rows
                    tables.append({
                        'method': 'tabula',
                        'table_id': f'tabula_{i}',
                        'data': table.to_dict('records'),
                        'columns': table.columns.tolist(),
                        'shape': table.shape
                    })
            print(f"Tabula found {len(tables)} tables")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("Tabula extraction skipped: Java not found.")
        except Exception as e:
            print(f"Tabula extraction error: {e}")
        return tables
    
    def _extract_pdfplumber_tables(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract tables using pdfplumber (only as fallback)"""
        tables = []
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_tables = page.extract_tables()
                    for i, table in enumerate(page_tables):
                        if table and len(table) > 2:  # Must have header + at least 2 data rows
                            # Process headers
                            headers = table[0] if table[0] else [f'Column_{j}' for j in range(len(table[1]) if len(table) > 1 else 0)]
                            
                            # Handle duplicate column names and None values
                            seen = {}
                            unique_headers = []
                            for header in headers:
                                header = str(header) if header is not None else "Unknown"
                                if header in seen:
                                    seen[header] += 1
                                    unique_headers.append(f"{header}_{seen[header]}")
                                else:
                                    seen[header] = 0
                                    unique_headers.append(header)
                            
                            df = pd.DataFrame(table[1:], columns=unique_headers)
                            
                            # Only add if it has meaningful content
                            if not df.empty and df.shape[0] > 1:
                                tables.append({
                                    'method': 'pdfplumber',
                                    'table_id': f'pdfplumber_p{page_num}_{i}',
                                    'page': page_num + 1,
                                    'data': df.to_dict('records'),
                                    'columns': df.columns.tolist(),
                                    'shape': df.shape
                                })
            print(f"PDFplumber found {len(tables)} tables")
        except Exception as e:
            print(f"pdfplumber table extraction error: {e}")
        return tables
    
    def _remove_duplicate_tables(self, tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate tables using improved signature matching"""
        unique_tables = []
        seen_signatures = set()
        
        for table in tables:
            # Create DataFrame from table data
            df = pd.DataFrame(table['data'])
            signature = self._create_table_signature(df)
            
            if signature not in seen_signatures:
                seen_signatures.add(signature)
                unique_tables.append(table)
                print(f"Keeping {table['method']} table: {signature[:30]}...")
            else:
                print(f"Removing duplicate {table['method']} table: {signature[:30]}...")
        
        return unique_tables
    
    def _create_table_signature(self, df) -> str:
        """Create a unique signature for a table to detect duplicates"""
        try:
            # Convert to pandas DataFrame if it's not already
            if not isinstance(df, pd.DataFrame):
                df = pd.DataFrame(df)
            
            # Skip empty tables
            if df.empty:
                return "empty_table"
            
            # Normalize the data for better duplicate detection
            # Remove extra whitespace and convert to lowercase for comparison
            normalized_df = df.copy()
            for col in normalized_df.columns:
                if normalized_df[col].dtype == 'object':
                    normalized_df[col] = normalized_df[col].astype(str).str.strip().str.lower()
            
            # Create signature based on shape and content
            shape_sig = f"{normalized_df.shape[0]}x{normalized_df.shape[1]}"
            
            # Use all data for signature, not just first few rows
            # This ensures we catch tables that are identical except for row order
            try:
                # Sort the dataframe to normalize row order
                sorted_df = normalized_df.sort_values(by=list(normalized_df.columns), na_position='first')
                data_content = sorted_df.to_string(index=False, header=True)
                content_hash = hashlib.md5(data_content.encode('utf-8')).hexdigest()[:12]
            except Exception:
                # Fallback if sorting fails
                data_content = normalized_df.to_string(index=False, header=True)
                content_hash = hashlib.md5(data_content.encode('utf-8')).hexdigest()[:12]
            
            return f"{shape_sig}_{content_hash}"
            
        except Exception as e:
            # Fallback signature if anything goes wrong
            print(f"Error creating table signature: {e}")
            return f"fallback_{hash(str(df))}"
    
    def extract_financial_patterns(self, text: str) -> Dict[str, Any]:
        """Extract common financial data patterns"""
        # Ensure text is a string
        if text is None:
            text = ""
        text = str(text)
        
        financial_data = {
            'amounts': [],
            'dates': [],
            'percentages': [],
            'account_numbers': [],
            'financial_terms': []
        }
        
        # Currency amounts (various formats)
        amount_patterns = [
            r'\$[\d,]+\.?\d*',  # $1,234.56
            r'USD\s*[\d,]+\.?\d*',  # USD 1234.56
            r'[\d,]+\.?\d*\s*USD',  # 1234.56 USD
            r'\([\d,]+\.?\d*\)',  # (1234.56) - negative amounts
        ]
        
        for pattern in amount_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            financial_data['amounts'].extend(matches)
        
        # Dates (various formats)
        date_patterns = [
            r'\d{1,2}/\d{1,2}/\d{4}',  # MM/DD/YYYY
            r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'\b\w+\s+\d{1,2},\s+\d{4}',  # Month DD, YYYY
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            financial_data['dates'].extend(matches)
        
        # Percentages
        percentage_pattern = r'\d+\.?\d*%'
        financial_data['percentages'] = re.findall(percentage_pattern, text)
        
        # Account numbers (basic pattern)
        account_pattern = r'\b\d{8,16}\b'
        financial_data['account_numbers'] = re.findall(account_pattern, text)
        
        # Common financial terms
        financial_terms = [
            'revenue', 'profit', 'loss', 'assets', 'liabilities', 'equity',
            'cash flow', 'balance sheet', 'income statement', 'dividend',
            'interest', 'principal', 'investment', 'return', 'yield'
        ]
        
        found_terms = []
        for term in financial_terms:
            if re.search(r'\b' + term + r'\b', text, re.IGNORECASE):
                found_terms.append(term)
        
        financial_data['financial_terms'] = found_terms
        
        return financial_data