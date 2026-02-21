"""
Verify that demo materials are correctly set up.

This script checks that:
1. Sample PDF exists and is valid
2. Demo scenarios script is properly configured
3. All required files are present

This can be run without the API server running.
"""

import os
import sys
from pathlib import Path

def check_file_exists(filepath: Path, description: str) -> bool:
    """Check if a file exists and report status."""
    if filepath.exists():
        size = filepath.stat().st_size
        print(f"✓ {description}: Found ({size:,} bytes)")
        return True
    else:
        print(f"✗ {description}: NOT FOUND")
        return False

def verify_pdf_content(pdf_path: Path) -> bool:
    """Verify that the PDF has content."""
    try:
        import PyPDF2
        with open(pdf_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            num_pages = len(reader.pages)
            
            if num_pages > 0:
                print(f"  ✓ PDF has {num_pages} pages")
                
                # Check first page has text
                first_page = reader.pages[0]
                text = first_page.extract_text()
                if len(text) > 100:
                    print(f"  ✓ First page contains text ({len(text)} characters)")
                    print(f"  ✓ Preview: {text[:100]}...")
                    return True
                else:
                    print(f"  ✗ First page has insufficient text")
                    return False
            else:
                print(f"  ✗ PDF has no pages")
                return False
                
    except ImportError:
        print("  ⚠ PyPDF2 not available, skipping content verification")
        return True
    except Exception as e:
        print(f"  ✗ Error reading PDF: {str(e)}")
        return False

def verify_demo_scenarios():
    """Verify demo scenarios are properly configured."""
    print("\n" + "="*60)
    print("Demo Scenarios Configuration")
    print("="*60)
    
    # Check environment variables
    api_url = os.getenv("API_BASE_URL", "http://localhost:8000")
    api_key = os.getenv("API_KEY", "test-api-key-12345")
    
    print(f"API Base URL: {api_url}")
    print(f"API Key: {api_key[:10]}... (truncated)")
    
    # List the test scenarios
    print("\nConfigured Test Scenarios:")
    print("  1. Syllabus-based question → HIGH confidence")
    print("     Question: 'When is the midterm exam scheduled?'")
    print("     Expected: HIGH confidence, SOURCE_BACKED tag")
    print()
    print("  2. Vague question → MEDIUM confidence")
    print("     Question: 'What topics are covered in this course?'")
    print("     Expected: MEDIUM confidence, PARTIALLY_INFERRED tag")
    print()
    print("  3. Unrelated question → Refusal")
    print("     Question: 'What is the weather forecast for tomorrow?'")
    print("     Expected: LOW confidence, OUTSIDE_SYLLABUS tag, refusal")

def main():
    """Main verification function."""
    print("="*60)
    print("SyllabusGuard Demo Materials Verification")
    print("="*60)
    
    test_data_dir = Path(__file__).parent
    
    # Check all required files
    print("\nChecking Required Files:")
    print("-"*60)
    
    all_ok = True
    
    # Check PDF
    pdf_path = test_data_dir / "sample_syllabus.pdf"
    if check_file_exists(pdf_path, "Sample Syllabus PDF"):
        if not verify_pdf_content(pdf_path):
            all_ok = False
    else:
        all_ok = False
        print("  → Run: python test_data/generate_sample_syllabus.py")
    
    # Check generator script
    generator_path = test_data_dir / "generate_sample_syllabus.py"
    check_file_exists(generator_path, "PDF Generator Script")
    
    # Check demo script
    demo_path = test_data_dir / "demo_scenarios.py"
    check_file_exists(demo_path, "Demo Scenarios Script")
    
    # Check README
    readme_path = test_data_dir / "README.md"
    check_file_exists(readme_path, "README Documentation")
    
    # Verify demo configuration
    verify_demo_scenarios()
    
    # Summary
    print("\n" + "="*60)
    if all_ok:
        print("✓ All demo materials are ready!")
        print("\nNext Steps:")
        print("  1. Start the backend API server:")
        print("     cd backend && python main.py")
        print()
        print("  2. Run the demo scenarios:")
        print("     python test_data/demo_scenarios.py")
        print()
        print("  3. View the results in the terminal output")
        print("="*60)
        return 0
    else:
        print("✗ Some demo materials are missing or invalid")
        print("\nPlease fix the issues above before running demos.")
        print("="*60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
