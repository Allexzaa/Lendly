#!/usr/bin/env python3
"""
Simple test script for PDF extractor
"""

from pdf_extractor import PDFExtractor
import tempfile
import os

def test_basic_functionality():
    """Test basic extractor functionality without a real PDF"""
    extractor = PDFExtractor()
    
    # Test that methods return proper types
    assert isinstance(extractor.extract_financial_patterns(""), dict)
    print("✓ Financial pattern extraction works")
    
    # Test financial pattern detection
    test_text = "The revenue was $1,234.56 on 12/31/2023 with 5.2% growth"
    financial_data = extractor.extract_financial_patterns(test_text)
    
    assert len(financial_data['amounts']) > 0
    assert len(financial_data['dates']) > 0
    assert len(financial_data['percentages']) > 0
    print("✓ Financial pattern detection works")
    
    print("All basic tests passed!")

if __name__ == "__main__":
    test_basic_functionality()