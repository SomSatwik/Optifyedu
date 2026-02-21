"""
Demo Scenarios for SyllabusGuard

This script demonstrates the three key scenarios:
1. Syllabus-based question → HIGH confidence (SOURCE_BACKED)
2. Vague question → MEDIUM confidence (PARTIALLY_INFERRED)
3. Unrelated question → Refusal (OUTSIDE_SYLLABUS)

Requirements: 17.1, 17.2, 17.3
"""

import requests
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any
import time

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "test-api-key-12345")

# Test data
SAMPLE_PDF_PATH = Path(__file__).parent / "sample_syllabus.pdf"
COURSE_ID = "demo-cs301-fall2024"
INSTITUTION_ID = "demo-university"
SUBJECT_NAME = "CS 301: Data Structures and Algorithms"


class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def print_header(text: str):
    """Print a formatted header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 80}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(80)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 80}{Colors.ENDC}\n")


def print_section(text: str):
    """Print a formatted section header"""
    print(f"\n{Colors.OKBLUE}{Colors.BOLD}{text}{Colors.ENDC}")
    print(f"{Colors.OKBLUE}{'-' * len(text)}{Colors.ENDC}")


def print_success(text: str):
    """Print success message"""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")


def print_warning(text: str):
    """Print warning message"""
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")


def print_error(text: str):
    """Print error message"""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")


def print_info(text: str):
    """Print info message"""
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")


def upload_syllabus() -> bool:
    """
    Upload the sample syllabus PDF to the system.
    
    Returns:
        bool: True if upload successful, False otherwise
    """
    print_section("Step 1: Uploading Sample Syllabus")
    
    if not SAMPLE_PDF_PATH.exists():
        print_error(f"Sample PDF not found at {SAMPLE_PDF_PATH}")
        print_info("Please run 'python test_data/generate_sample_syllabus.py' first")
        return False
    
    try:
        with open(SAMPLE_PDF_PATH, 'rb') as f:
            files = {'file': ('sample_syllabus.pdf', f, 'application/pdf')}
            data = {
                'subject_name': SUBJECT_NAME,
                'course_id': COURSE_ID,
                'institution_id': INSTITUTION_ID,
                'check_contradictions': 'true'
            }
            headers = {'X-API-Key': API_KEY}
            
            print_info(f"Uploading {SAMPLE_PDF_PATH.name}...")
            response = requests.post(
                f"{API_BASE_URL}/api/v1/upload/",
                files=files,
                data=data,
                headers=headers,
                timeout=120
            )
            
            if response.status_code == 200:
                result = response.json()
                print_success(f"Upload successful!")
                print_info(f"Chunks indexed: {result.get('chunk_count', 'N/A')}")
                if result.get('contradictions_found', 0) > 0:
                    print_warning(f"Contradictions detected: {result['contradictions_found']}")
                return True
            else:
                print_error(f"Upload failed with status {response.status_code}")
                print_error(f"Response: {response.text}")
                return False
                
    except requests.exceptions.ConnectionError:
        print_error("Could not connect to API server")
        print_info(f"Make sure the server is running at {API_BASE_URL}")
        return False
    except Exception as e:
        print_error(f"Upload failed: {str(e)}")
        return False


def ask_question(question: str, mode: str = "full") -> Dict[str, Any]:
    """
    Ask a question to the system.
    
    Args:
        question: The question to ask
        mode: Answer mode (full, hints, strict)
        
    Returns:
        dict: Response from the API
    """
    try:
        headers = {
            'X-API-Key': API_KEY,
            'Content-Type': 'application/json'
        }
        data = {
            'question': question,
            'course_id': COURSE_ID,
            'mode': mode
        }
        
        response = requests.post(
            f"{API_BASE_URL}/api/v1/query/ask",
            json=data,
            headers=headers,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print_error(f"Query failed with status {response.status_code}")
            print_error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print_error(f"Query failed: {str(e)}")
        return None


def display_answer(result: Dict[str, Any], scenario_num: int):
    """
    Display the answer result in a formatted way.
    
    Args:
        result: The answer result from the API
        scenario_num: The scenario number (1, 2, or 3)
    """
    if not result:
        print_error("No result to display")
        return
    
    # Extract data
    answer = result.get('answer', 'N/A')
    confidence = result.get('confidence', {})
    confidence_level = confidence.get('level', 'N/A').upper()
    avg_similarity = confidence.get('average_similarity', 0.0)
    risk_tag = confidence.get('risk_tag', 'N/A')
    refused = result.get('refused', False)
    refusal_reason = result.get('refusal_reason')
    sources = result.get('sources', [])
    
    # Display confidence badge
    if confidence_level == 'HIGH':
        badge_color = Colors.OKGREEN
        badge_symbol = '●'
    elif confidence_level == 'MEDIUM':
        badge_color = Colors.WARNING
        badge_symbol = '◐'
    else:
        badge_color = Colors.FAIL
        badge_symbol = '○'
    
    print(f"\n{badge_color}{Colors.BOLD}Confidence: {badge_symbol} {confidence_level} ({avg_similarity:.2%}){Colors.ENDC}")
    print(f"{Colors.OKCYAN}Risk Tag: {risk_tag}{Colors.ENDC}")
    
    # Display answer or refusal
    if refused:
        print(f"\n{Colors.WARNING}{Colors.BOLD}REFUSED TO ANSWER{Colors.ENDC}")
        if refusal_reason:
            print(f"{Colors.WARNING}Reason: {refusal_reason}{Colors.ENDC}")
    else:
        print(f"\n{Colors.BOLD}Answer:{Colors.ENDC}")
        print(f"{answer}")
    
    # Display sources
    if sources:
        print(f"\n{Colors.OKCYAN}{Colors.BOLD}Sources ({len(sources)} chunks):{Colors.ENDC}")
        for i, source in enumerate(sources[:3], 1):  # Show top 3 sources
            page = source.get('page_number', 'N/A')
            similarity = source.get('similarity_score', 0.0)
            text_preview = source.get('text', '')[:100] + '...'
            print(f"  {i}. Page {page} (similarity: {similarity:.2%})")
            print(f"     {Colors.OKCYAN}{text_preview}{Colors.ENDC}")
    
    # Verify expected behavior
    print(f"\n{Colors.BOLD}Verification:{Colors.ENDC}")
    if scenario_num == 1:
        # Scenario 1: Should be HIGH confidence
        if confidence_level == 'HIGH' and risk_tag == 'SOURCE_BACKED' and not refused:
            print_success("✓ Scenario 1 PASSED: High confidence answer with SOURCE_BACKED tag")
        else:
            print_error("✗ Scenario 1 FAILED: Expected HIGH confidence and SOURCE_BACKED tag")
    elif scenario_num == 2:
        # Scenario 2: Should be MEDIUM confidence
        if confidence_level == 'MEDIUM' and risk_tag == 'PARTIALLY_INFERRED' and not refused:
            print_success("✓ Scenario 2 PASSED: Medium confidence answer with PARTIALLY_INFERRED tag")
        else:
            print_warning(f"⚠ Scenario 2: Got {confidence_level} confidence (expected MEDIUM)")
    elif scenario_num == 3:
        # Scenario 3: Should refuse (LOW confidence)
        if refused and risk_tag == 'OUTSIDE_SYLLABUS':
            print_success("✓ Scenario 3 PASSED: Correctly refused unrelated question")
        else:
            print_error("✗ Scenario 3 FAILED: Expected refusal with OUTSIDE_SYLLABUS tag")


def run_scenario_1():
    """
    Scenario 1: Syllabus-based question → HIGH confidence
    
    Test a question that is directly answered in the syllabus.
    Expected: HIGH confidence, SOURCE_BACKED tag, complete answer
    
    Requirements: 17.1
    """
    print_header("SCENARIO 1: Syllabus-Based Question (HIGH Confidence)")
    
    question = "When is the midterm exam scheduled?"
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")
    print_info("Expected: HIGH confidence, SOURCE_BACKED tag, direct answer from syllabus")
    
    print("\nAsking question...")
    result = ask_question(question)
    
    if result:
        display_answer(result, scenario_num=1)
    else:
        print_error("Failed to get answer")


def run_scenario_2():
    """
    Scenario 2: Vague question → MEDIUM confidence
    
    Test a question that is somewhat related but vague or ambiguous.
    Expected: MEDIUM confidence, PARTIALLY_INFERRED tag, answer with warnings
    
    Requirements: 17.2
    """
    print_header("SCENARIO 2: Vague Question (MEDIUM Confidence)")
    
    question = "What topics are covered in this course?"
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")
    print_info("Expected: MEDIUM confidence, PARTIALLY_INFERRED tag, general answer")
    
    print("\nAsking question...")
    result = ask_question(question)
    
    if result:
        display_answer(result, scenario_num=2)
    else:
        print_error("Failed to get answer")


def run_scenario_3():
    """
    Scenario 3: Unrelated question → Refusal
    
    Test a question that is completely unrelated to the syllabus.
    Expected: LOW confidence, OUTSIDE_SYLLABUS tag, refusal to answer
    
    Requirements: 17.3
    """
    print_header("SCENARIO 3: Unrelated Question (Refusal)")
    
    question = "What is the weather forecast for tomorrow?"
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")
    print_info("Expected: LOW confidence, OUTSIDE_SYLLABUS tag, refusal to answer")
    
    print("\nAsking question...")
    result = ask_question(question)
    
    if result:
        display_answer(result, scenario_num=3)
    else:
        print_error("Failed to get answer")


def run_additional_scenarios():
    """
    Run additional test scenarios to demonstrate various features.
    """
    print_header("ADDITIONAL DEMO SCENARIOS")
    
    # Additional scenario: Specific detail question (should be HIGH)
    print_section("Additional Test: Specific Detail Question")
    question = "What is the late submission penalty for assignments?"
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")
    result = ask_question(question)
    if result:
        confidence_level = result.get('confidence', {}).get('level', '').upper()
        if confidence_level == 'HIGH':
            print_success("✓ Correctly identified specific detail with HIGH confidence")
        else:
            print_warning(f"⚠ Got {confidence_level} confidence")
    
    time.sleep(1)
    
    # Additional scenario: Edge case question
    print_section("Additional Test: Edge Case Question")
    question = "What programming language is used in this course?"
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")
    result = ask_question(question)
    if result:
        confidence_level = result.get('confidence', {}).get('level', '').upper()
        print_info(f"Confidence: {confidence_level}")


def main():
    """
    Main function to run all demo scenarios.
    """
    print_header("SyllabusGuard Demo Scenarios")
    print_info(f"API Base URL: {API_BASE_URL}")
    print_info(f"Course ID: {COURSE_ID}")
    
    # Step 1: Upload syllabus
    if not upload_syllabus():
        print_error("\nDemo aborted: Could not upload syllabus")
        sys.exit(1)
    
    # Wait a moment for indexing to complete
    print_info("\nWaiting for indexing to complete...")
    time.sleep(2)
    
    # Run the three main scenarios
    run_scenario_1()
    time.sleep(1)
    
    run_scenario_2()
    time.sleep(1)
    
    run_scenario_3()
    time.sleep(1)
    
    # Run additional scenarios
    run_additional_scenarios()
    
    # Summary
    print_header("Demo Complete")
    print_success("All scenarios have been executed!")
    print_info("\nKey Takeaways:")
    print("  • Scenario 1: Direct syllabus questions get HIGH confidence answers")
    print("  • Scenario 2: Vague questions get MEDIUM confidence with warnings")
    print("  • Scenario 3: Unrelated questions are refused (safety-first approach)")
    print("\nThis demonstrates SyllabusGuard's hallucination-resistant design.")


if __name__ == "__main__":
    main()
