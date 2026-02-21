"""
End-to-end integration test demonstrating the complete SyllabusGuard workflow.
This test verifies the entire pipeline from PDF upload to question answering.
"""

import pytest
from fastapi.testclient import TestClient
from main import app
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

client = TestClient(app)

def create_demo_pdf():
    """Create a simple demo PDF for testing."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # Add content
    c.setFont("Helvetica", 12)
    y = 750
    
    content = [
        "Computer Science 101 - Introduction to Programming",
        "Spring 2026",
        "",
        "Instructor: Dr. Jane Smith",
        "Email: jane.smith@university.edu",
        "",
        "Grading Criteria:",
        "- Assignments: 40%",
        "- Midterm Exam: 25%",
        "- Final Exam: 30%",
        "- Class Participation: 5%",
        "",
        "Required Materials:",
        "- Textbook: Python Programming by John Doe",
        "- Laptop with Python 3.10+",
        "",
        "Assignment Policy:",
        "All assignments must be submitted by 11:59 PM on the due date.",
        "Late submissions receive a 10% penalty per day, up to 3 days.",
    ]
    
    for line in content:
        c.drawString(50, y, line)
        y -= 20
    
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

@pytest.mark.integration
def test_complete_workflow():
    """
    Test the complete workflow:
    1. Upload PDF
    2. Ask questions
    3. Verify analytics
    """
    
    # Step 1: Upload PDF
    pdf_content = create_demo_pdf()
    files = {'file': ('demo_syllabus.pdf', pdf_content, 'application/pdf')}
    data = {
        'subject_name': 'Computer Science',
        'course_id': 'CS101_DEMO',
        'institution_id': 'TEST_UNIVERSITY'
    }
    
    upload_response = client.post(
        "/api/v1/upload/",
        files=files,
        data=data,
        headers={"X-API-Key": "default_dev_key"}
    )
    
    assert upload_response.status_code == 200
    upload_data = upload_response.json()
    assert upload_data["success"] is True
    assert upload_data["chunk_count"] > 0
    print(f"✓ PDF uploaded successfully: {upload_data['chunk_count']} chunks created")
    
    # Step 2: Ask questions
    questions = [
        "What is the grading criteria?",
        "Who is the instructor?",
        "What is the late submission policy?",
    ]
    
    for question in questions:
        query_payload = {
            "question": question,
            "course_id": "CS101_DEMO",
            "mode": "full"
        }
        
        query_response = client.post(
            "/api/v1/query/ask",
            json=query_payload,
            headers={"X-API-Key": "default_dev_key"}
        )
        
        assert query_response.status_code == 200
        query_data = query_response.json()
        assert query_data["refused"] is False
        assert len(query_data["answer"]) > 0
        print(f"✓ Question answered: '{question[:50]}...'")
        print(f"  Confidence: {query_data['confidence']['level']}")
    
    # Step 3: Verify analytics
    analytics_response = client.get(
        "/api/v1/analytics/CS101_DEMO",
        headers={"X-API-Key": "default_dev_key"}
    )
    
    assert analytics_response.status_code == 200
    analytics_data = analytics_response.json()
    assert analytics_data["total_questions"] >= len(questions)
    assert analytics_data["course_id"] == "CS101_DEMO"
    print(f"✓ Analytics verified: {analytics_data['total_questions']} questions logged")
    print(f"  Average confidence: {analytics_data['average_confidence']:.2f}")
    
    print("\n✅ Complete workflow test passed!")

if __name__ == "__main__":
    # Run the test
    test_complete_workflow()
