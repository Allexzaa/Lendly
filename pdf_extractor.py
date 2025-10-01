import PyPDF2
import pdfplumber
import pandas as pd
import tabula
import camelot
import re
import subprocess
import os
import hashlib
import statistics
from typing import Dict, List, Any

# Import Word extractor
try:
    from word_extractor import WordExtractor
    WORD_EXTRACTOR_AVAILABLE = True
except ImportError:
    WORD_EXTRACTOR_AVAILABLE = False
    print("Word extractor not available.")

class PDFExtractor:
    def __init__(self):
        self.text_content = ""
        self.tables = []
        self.metadata = {}
    
    def extract_all_data(self, file_path: str) -> Dict[str, Any]:
        """Extract all available data from PDF or Word document"""
        # Determine file type
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.docx':
            if WORD_EXTRACTOR_AVAILABLE:
                word_extractor = WordExtractor()
                return word_extractor.extract_all_data(file_path)
            else:
                return {
                    'text': '',
                    'clean_text': '',
                    'superscripts': [],
                    'footnotes': [],
                    'tables': [],
                    'metadata': {},
                    'success': False,
                    'errors': ['Word extractor not available. Check word_extractor.py file.']
                }
        elif file_ext == '.pdf':
            return self.extract_pdf_document(file_path)
        else:
            return {
                'text': '',
                'clean_text': '',
                'superscripts': [],
                'footnotes': [],
                'tables': [],
                'metadata': {},
                'success': False,
                'errors': [f'Unsupported file type: {file_ext}. Only .pdf and .docx files are supported.']
            }
    
    def extract_pdf_document(self, pdf_path: str) -> Dict[str, Any]:
        """Extract all available data from PDF"""
        result = {
            'text': '',
            'clean_text': '',
            'raised_text_analysis': {},
            'superscripts': [],
            'footnotes': [],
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
            raw_text = pdfplumber_text if len(pdfplumber_text) > len(pypdf2_text) else pypdf2_text
            result['text'] = raw_text
            
            # Step 1: Detect superscripts using font size analysis
            try:
                print("=== STEP 1: DETECTING SUPERSCRIPTS ===")
                raised_analysis = self.detect_superscripts(pdf_path, debug=True)
                
                # Step 2: Rebuild lines with superscripts and footnotes separated
                print("\n=== STEP 2: REBUILDING LINES WITH SUPERSCRIPTS AND FOOTNOTES ===")
                formatting_results = self.format_lines_with_superscripts_and_footnotes(pdf_path, debug=True)
                
                # 4. Adjust API output to new structure
                result['clean_text'] = '\n'.join(formatting_results['lines'])
                result['superscripts'] = formatting_results['superscripts']
                result['footnotes'] = formatting_results['footnotes']
                result['raised_text_analysis'] = raised_analysis  # Keep for backward compatibility
                
            except Exception as e:
                print(f"Superscript processing failed: {e}")
                result['errors'].append(f"Superscript processing failed: {e}")
                result['clean_text'] = raw_text
                result['superscripts'] = []
                result['footnotes'] = []
                result['raised_text_analysis'] = {'raised_text': [], 'error': str(e)}
            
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
    



    def format_text_with_superscripts(self, text: str, raised_text_list: List[Dict]) -> str:
        """
        Rebuilds text from page.chars with superscripts inserted at exact coordinates.
        This ensures proper positioning like "660" + "6" + "7" → "660⁶⁷"
        """
        if not raised_text_list:
            return text
        
        # We need to rebuild from the original PDF chars, not the extracted text
        # For now, use the PDF path from the last extraction
        return self._rebuild_text_from_chars(raised_text_list)
    
    def _rebuild_text_from_chars(self, raised_text_list: List[Dict]) -> str:
        """
        Rebuild text from page.chars with superscripts inserted at exact positions
        """
        superscript_map = {
            '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
            '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'
        }
        
        # Create a set of superscript positions for quick lookup
        superscript_positions = {}
        for sup in raised_text_list:
            if sup['text'].isdigit():
                key = (sup['page'], round(sup['x'], 1), round(sup['y'], 1))
                superscript_positions[key] = sup
        
        # We need access to the original PDF file to rebuild from chars
        # For now, return a message indicating we need the PDF path
        return "Text rebuilding from chars requires PDF file access - feature in progress"
    
    def rebuild_text_with_superscripts(self, pdf_path: str, raised_text_list: List[Dict]) -> str:
        """
        Rebuild complete text from PDF chars with superscripts at exact coordinates
        """
        if not raised_text_list:
            return self.extract_text_pdfplumber(pdf_path)
        
        superscript_map = {
            '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
            '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'
        }
        
        try:
            import pdfplumber
            
            # Create lookup for superscripts by position
            superscript_lookup = {}
            for sup in raised_text_list:
                if sup['text'].isdigit():
                    # Use page, x, y as key with some tolerance
                    key = (sup['page'], round(sup['x']), round(sup['y']))
                    superscript_lookup[key] = sup
            
            rebuilt_pages = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    chars = page.chars
                    if not chars:
                        rebuilt_pages.append("")
                        continue
                    
                    # Sort characters by position (top-to-bottom, left-to-right)
                    chars.sort(key=lambda c: (round(c['top'], 1), c['x0']))
                    
                    # Group characters into lines
                    lines = []
                    current_line = []
                    current_y = None
                    line_tolerance = 3.0
                    
                    for char in chars:
                        char_y = round(char['top'], 1)
                        
                        if current_y is None or abs(char_y - current_y) <= line_tolerance:
                            current_line.append(char)
                            current_y = char_y
                        else:
                            if current_line:
                                lines.append(current_line)
                            current_line = [char]
                            current_y = char_y
                    
                    # Don't forget the last line
                    if current_line:
                        lines.append(current_line)
                    
                    # Rebuild each line with superscripts
                    page_lines = []
                    for line_chars in lines:
                        line_chars.sort(key=lambda c: c['x0'])  # Sort left-to-right
                        
                        rebuilt_line = ""
                        skip_chars = set()  # Characters to skip (they're superscripts)
                        
                        for i, char in enumerate(line_chars):
                            if i in skip_chars:
                                continue
                            
                            char_text = char['text']
                            char_key = (page_num + 1, round(char['x0']), round(char['y0']))
                            
                            # Check if this character is a detected superscript
                            if char_key in superscript_lookup or self._is_near_superscript(char, superscript_lookup, page_num + 1):
                                # This is a superscript - convert it
                                superscript_text = superscript_map.get(char_text, char_text)
                                
                                # Check if we should attach to previous character or standalone
                                if (rebuilt_line and 
                                    rebuilt_line[-1].isdigit() and 
                                    self._is_close_to_previous(char, line_chars, i)):
                                    # Attach directly to previous number
                                    rebuilt_line += superscript_text
                                else:
                                    # Standalone superscript (footnote marker)
                                    rebuilt_line += superscript_text
                            else:
                                # Regular character
                                rebuilt_line += char_text
                        
                        if rebuilt_line.strip():
                            page_lines.append(rebuilt_line)
                    
                    rebuilt_pages.append('\n'.join(page_lines))
            
            return '\n\n'.join(rebuilt_pages)
        
        except Exception as e:
            print(f"Error rebuilding text from chars: {e}")
            return self.extract_text_pdfplumber(pdf_path)
    
    def _is_near_superscript(self, char, superscript_lookup, page_num):
        """Check if character is near a detected superscript position"""
        char_x = round(char['x0'])
        char_y = round(char['y0'])
        tolerance = 2
        
        for dx in range(-tolerance, tolerance + 1):
            for dy in range(-tolerance, tolerance + 1):
                key = (page_num, char_x + dx, char_y + dy)
                if key in superscript_lookup:
                    return True
        return False
    
    def format_lines_with_superscripts_and_footnotes(self, pdf_path: str, debug: bool = True) -> Dict[str, Any]:
        """
        Rebuild PDF lines with superscripts and footnotes separated.
        Returns structured data with lines, inline superscripts, and footnotes.
        """
        superscript_map = {
            '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
            '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'
        }
        
        results = {
            "lines": [],
            "superscripts": [],
            "footnotes": []
        }
        
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                chars = page.chars
                if not chars:
                    continue
                
                # Sort characters left-to-right
                chars.sort(key=lambda c: (round(c['top'], 1), c['x0']))
                
                # Group into lines by y0 proximity
                lines = {}
                tolerance = 2.0
                for char in chars:
                    y_mid = (char['top'] + char['bottom']) / 2
                    found_line = None
                    for line_y in lines.keys():
                        if abs(y_mid - line_y) <= tolerance:
                            found_line = line_y
                            break
                    if found_line is None:
                        lines[y_mid] = []
                        found_line = y_mid
                    lines[found_line].append(char)
                
                # Process each line
                for line_y, line_chars in sorted(lines.items(), key=lambda x: x[0]):  # top-down
                    line_chars.sort(key=lambda c: c['x0'])
                    
                    line_text = ""
                    prev_x1 = None
                    avg_char_width = (
                        sum(c['x1'] - c['x0'] for c in line_chars) / len(line_chars)
                    )
                    
                    # Calculate line average font size for superscript detection
                    line_avg_size = sum(c['size'] for c in line_chars) / len(line_chars)
                    
                    # 3. Merge multi-digit superscripts by grouping consecutive digits
                    digit_groups = []
                    current_group = []
                    
                    for i, char in enumerate(line_chars):
                        txt = char['text']
                        is_digit = txt.isdigit()
                        is_comma = txt == ","
                        is_small = char['size'] < 0.9 * line_avg_size
                        
                        # Buffer both digits and commas together
                        if (is_digit and is_small) or (is_comma and current_group):
                            # Check if this should be part of current group
                            if current_group:
                                prev_char = current_group[-1]
                                gap = char['x0'] - prev_char['x1']
                                if gap < avg_char_width * 1.2:  # Close enough to merge
                                    current_group.append(char)
                                else:
                                    digit_groups.append(current_group)
                                    current_group = [char] if is_digit else []  # Only start new group with digit
                            else:
                                if is_digit:  # Only start group with digit, not comma
                                    current_group = [char]
                        else:
                            if current_group:
                                digit_groups.append(current_group)
                                current_group = []
                    
                    if current_group:
                        digit_groups.append(current_group)
                    
                    # Build line with merged superscripts
                    processed_chars = set()
                    
                    for char in line_chars:
                        if id(char) in processed_chars:
                            continue
                            
                        # Add spacing if gap is large
                        if prev_x1 is not None:
                            gap = char['x0'] - prev_x1
                            if gap > avg_char_width * 1.5:
                                line_text += " "
                        
                        # Check if this char is part of a superscript group
                        found_group = None
                        for group in digit_groups:
                            if char in group:
                                found_group = group
                                break
                        
                        if found_group:
                            # Process entire group
                            group_text = ''.join([c['text'] for c in found_group])
                            
                            # Normalize: merge comma-separated superscripts (6,7 → 67)
                            normalized_group = group_text.replace(",", "").replace(" ", "")
                            
                            if debug and group_text != normalized_group:
                                print(f"[DEBUG] Normalized superscript: '{group_text}' → '{normalized_group}'")
                            
                            # Check if footnote context
                            first_idx = line_chars.index(found_group[0])
                            prev_char = line_chars[first_idx - 1]['text'] if first_idx > 0 else ""
                            next_idx = first_idx + len(found_group)
                            next_char = line_chars[next_idx]['text'] if next_idx < len(line_chars) else ""
                            
                            is_footnote_context = (
                                prev_char == ")" or next_char == ")" or
                                prev_char in ",;" or next_char in ",;" or
                                first_idx >= len(line_chars) - 3
                            )
                            
                            if is_footnote_context:
                                # Store as footnote, don't inline
                                results["footnotes"].append({
                                    "page": page_num + 1,
                                    "text": normalized_group,
                                    "context": f"{prev_char}|{next_char}",
                                    "x": round(found_group[0]['x0'], 2),
                                    "y": round(found_group[0]['y0'], 2)
                                })
                            else:
                                # Build group text (strip leading/trailing spaces)
                                group_text = ''.join([c['text'] for c in found_group]).strip()
                                
                                # Convert each character in the group
                                sup_text = ''
                                for ch in group_text:
                                    if ch.isdigit():
                                        sup_text += superscript_map.get(ch, ch)
                                    elif ch == ',':
                                        # Replace comma with raised modifier apostrophe
                                        sup_text += '\u02B9'  # Unicode for ʹ
                                    else:
                                        sup_text += ch  # fallback (should rarely occur)
                                
                                # Remove trailing spaces if about to add a superscript
                                line_text = line_text.rstrip()
                                
                                # If previous char is a digit, attach directly (no space)
                                if line_text and line_text[-1].isdigit():
                                    line_text += sup_text
                                else:
                                    line_text += sup_text
                                
                                results["superscripts"].append({
                                    "page": page_num + 1,
                                    "text": group_text,       # original text e.g. "6,7"
                                    "converted": sup_text,    # converted text e.g. superscript version
                                    "x": round(found_group[0]['x0'], 2),
                                    "y": round(found_group[0]['y0'], 2)
                                })
                            
                            # Mark all chars in group as processed
                            for c in found_group:
                                processed_chars.add(id(c))
                            prev_x1 = found_group[-1]['x1']
                        else:
                            # Regular character
                            line_text += char['text']
                            prev_x1 = char['x1']
                    
                    if line_text.strip():  # Only add non-empty lines
                        results["lines"].append(line_text.strip())
                        
                        if debug:
                            print(f"[PAGE {page_num+1}] {line_text}")
        
        return results
    
    def detect_superscripts(self, pdf_path: str, debug: bool = True) -> Dict[str, Any]:
        """Detect superscripts using font size + spacing + context rules."""
        superscripts = []
        
        try:
            import pdfplumber
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    chars = page.chars
                    if not chars:
                        continue
                    
                    if debug:
                        print(f"\n=== PAGE {page_num + 1} ===")
                    
                    # Sort chars by position (left-to-right, top-to-bottom)
                    chars.sort(key=lambda c: (round(c['top'], 1), c['x0']))
                    
                    # Build average character width (for spacing)
                    avg_char_width = statistics.mean([c['x1'] - c['x0'] for c in chars])
                    
                    # Group consecutive digits
                    digit_groups = []
                    current_group = []
                    
                    for i, char in enumerate(chars):
                        text = char['text'].strip()
                        if text.isdigit():
                            current_group.append((i, char))
                        else:
                            if current_group:
                                digit_groups.append(current_group)
                                current_group = []
                    
                    if current_group:
                        digit_groups.append(current_group)
                    
                    # Analyze digit groups
                    for group in digit_groups:
                        if not group:
                            continue
                        
                        group_text = ''.join([char['text'] for _, char in group])
                        first_char = group[0][1]
                        first_idx = group[0][0]
                        
                        # Skip long groups (likely normal numbers)
                        if len(group_text) > 3:
                            continue
                        
                        # Context characters
                        prev_char = chars[first_idx - 1]['text'] if first_idx > 0 else ""
                        next_idx = group[-1][0] + 1
                        next_char = chars[next_idx]['text'] if next_idx < len(chars) else ""
                        
                        # Skip inline IDs (W-2, 1-4, 3/4, etc.)
                        if prev_char.isalpha() or next_char.isalpha():
                            continue
                        if prev_char in "-/." or next_char in "-/.":
                            continue
                        
                        # Compute group avg size
                        group_size = statistics.mean([c['size'] for _, c in group])
                        
                        # Find line neighbors (same y band)
                        line_tolerance = 2.0
                        line_chars = [c for c in chars if abs(c['y0'] - first_char['y0']) <= line_tolerance]
                        if not line_chars:
                            continue
                        
                        line_avg_size = statistics.mean([c['size'] for c in line_chars])
                        size_ratio = group_size / line_avg_size
                        
                        # Detect superscript
                        is_superscript = False
                        is_footnote = False
                        reason = ""
                        
                        # Criterion 1: much smaller font
                        if size_ratio < 0.80:
                            is_superscript = True
                            reason = f"ratio<{size_ratio:.2f}"
                        
                        # Criterion 2: smaller font + short group
                        elif size_ratio < 0.90 and len(group_text) <= 2:
                            is_superscript = True
                            reason = f"short_small (ratio={size_ratio:.2f})"
                        
                        # Criterion 3: spacing → fix "6606" issue
                        if not is_superscript and prev_char.isdigit():
                            prev_obj = chars[first_idx - 1]
                            gap = first_char['x0'] - prev_obj['x1']
                            if size_ratio < 0.95 and gap < avg_char_width * 0.6:
                                is_superscript = True
                                reason = "gap_adjusted"
                        
                        # 1. Separate footnotes from inline superscripts
                        if is_superscript:
                            # Check if this is a footnote context
                            if (prev_char == ")" or 
                                next_char == ")" or
                                prev_char in ",;" or
                                next_char in ",;" or
                                first_idx >= len(chars) - 3):  # near end of line
                                is_footnote = True
                                reason += " (footnote)"
                            else:
                                reason += " (inline)"
                        
                        # Skip if it's a footnote (we'll handle separately)
                        if is_footnote:
                            continue
                        
                        if debug:
                            status = "✓ SUPERSCRIPT" if is_superscript else "✗ normal"
                            print(f"  '{group_text}' size={group_size:.1f}, "
                                  f"line_avg={line_avg_size:.1f}, ratio={size_ratio:.2f}, "
                                  f"ctx='{prev_char}|{next_char}' -> {status} ({reason})")
                        
                        if is_superscript and not is_footnote:
                            superscripts.append({
                                'text': group_text,
                                'page': page_num + 1,
                                'x': round(first_char['x0'], 2),
                                'y': round(first_char['y0'], 2),
                                'font_size': round(group_size, 1),
                                'line_avg_size': round(line_avg_size, 1),
                                'size_ratio': round(size_ratio, 2),
                                'reason': reason,
                                'context': f"{prev_char}|{next_char}",
                                'is_footnote': False
                            })
        
        except Exception as e:
            if debug:
                print(f"Error in superscript detection: {e}")
            return {'raised_text': [], 'error': str(e)}
        
        if debug:
            print(f"\n=== SUMMARY ===")
            print(f"Total superscripts found: {len(superscripts)}")
            for sup in superscripts:
                print(f"  Page {sup['page']}: '{sup['text']}' ({sup['reason']})")
        
        return {
            'raised_text': superscripts,
            'total_found': len(superscripts),
            'error': None
        }

    
