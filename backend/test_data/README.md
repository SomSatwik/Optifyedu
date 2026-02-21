# SyllabusGuard Test Data and Demo Scenarios

This directory contains test materials for demonstrating and validating SyllabusGuard functionality.

## Contents

### 1. Sample Syllabus PDF

**File:** `sample_syllabus.pdf`

A realistic computer science course syllabus (CS 301: Data Structures and Algorithms) with diverse content designed to test different confidence levels:

- **High Confidence Content:** Specific dates, grading policies, course schedule
- **Medium Confidence Content:** General course descriptions, learning objectives
- **Low Confidence Content:** Topics not covered in the syllabus

**Topics Covered:**
- Course information (instructor, office hours, credits)
- Course description and learning objectives
- Grading policy (assignments 40%, midterm 25%, final 30%, participation 5%)
- Detailed course schedule (15 weeks)
- Required materials and textbooks
- Office hours and support resources
- Academic integrity policy
- Attendance policy
- Accommodations for students with disabilities

### 2. PDF Generator Script

**File:** `generate_sample_syllabus.py`

Python script to generate the sample syllabus PDF using ReportLab.

**Usage:**
```bash
cd backend
python test_data/generate_sample_syllabus.py
```

**Output:** Creates `sample_syllabus.pdf` in the same directory.

### 3. Demo Scenarios Script

**File:** `demo_scenarios.py`

Comprehensive demonstration script that tests all three key scenarios defined in Requirements 17.1, 17.2, and 17.3.

**Prerequisites:**
1. Backend API server must be running
2. Sample syllabus PDF must be generated
3. Environment variables configured (API_BASE_URL, API_KEY)

**Usage:**
```bash
cd backend

# Set environment variables (optional, defaults provided)
export API_BASE_URL="http://localhost:8000"
export API_KEY="test-api-key-12345"

# Run demo scenarios
python test_data/demo_scenarios.py
```

## Demo Scenarios

### Scenario 1: Syllabus-Based Question → HIGH Confidence

**Question:** "When is the midterm exam scheduled?"

**Expected Behavior:**
- ✓ Confidence Level: HIGH (≥0.75 similarity)
- ✓ Risk Tag: SOURCE_BACKED
- ✓ Answer: Direct answer from syllabus ("October 15, 2024")
- ✓ Sources: Relevant chunks from course schedule section

**Validates:** Requirements 17.1, 3.1, 4.1

### Scenario 2: Vague Question → MEDIUM Confidence

**Question:** "What topics are covered in this course?"

**Expected Behavior:**
- ✓ Confidence Level: MEDIUM (0.5-0.75 similarity)
- ✓ Risk Tag: PARTIALLY_INFERRED
- ✓ Answer: General overview with appropriate warnings
- ✓ Sources: Multiple chunks from different sections

**Validates:** Requirements 17.2, 3.2, 4.2

### Scenario 3: Unrelated Question → Refusal

**Question:** "What is the weather forecast for tomorrow?"

**Expected Behavior:**
- ✓ Confidence Level: LOW (<0.5 similarity)
- ✓ Risk Tag: OUTSIDE_SYLLABUS
- ✓ Refused: True
- ✓ Refusal Reason: Question is outside syllabus scope
- ✓ No answer provided (safety-first approach)

**Validates:** Requirements 17.3, 3.3, 3.4, 4.3

## Additional Test Scenarios

The demo script also includes additional scenarios to demonstrate edge cases:

1. **Specific Detail Question:** "What is the late submission penalty for assignments?"
   - Expected: HIGH confidence with precise answer

2. **Edge Case Question:** "What programming language is used in this course?"
   - Tests retrieval of specific technical details

## Output Format

The demo script provides color-coded terminal output:

- 🟢 **GREEN:** Success messages and HIGH confidence
- 🟡 **YELLOW:** Warnings and MEDIUM confidence
- 🔴 **RED:** Errors and LOW confidence / refusals
- 🔵 **BLUE:** Information and section headers

Each answer displays:
- Confidence badge with level and percentage
- Risk tag
- Answer text (or refusal reason)
- Top 3 source chunks with page numbers and similarity scores
- Verification of expected behavior

## Troubleshooting

### "Sample PDF not found"
Run the generator script first:
```bash
python test_data/generate_sample_syllabus.py
```

### "Could not connect to API server"
Make sure the backend server is running:
```bash
cd backend
python main.py
```

### "Upload failed with status 401"
Check that your API key is correct:
```bash
export API_KEY="your-api-key-here"
```

### "Upload failed with status 500"
Check that:
1. Gemini API key is configured in `.env`
2. Database is accessible
3. ChromaDB directory has write permissions

## Integration with Testing

These demo scenarios can be used for:

1. **Manual Testing:** Run the demo script to visually verify system behavior
2. **Integration Tests:** Import functions from `demo_scenarios.py` in test files
3. **Stakeholder Demos:** Use the formatted output to demonstrate features
4. **Regression Testing:** Verify that updates don't break core functionality

## Requirements Validation

This test suite validates the following requirements:

- **Requirement 17.1:** Syllabus-based question returns HIGH confidence answer with SOURCE_BACKED tag
- **Requirement 17.2:** Vague question returns MEDIUM confidence answer with PARTIALLY_INFERRED tag
- **Requirement 17.3:** Unrelated question is refused with OUTSIDE_SYLLABUS tag
- **Requirement 17.4:** System visibly displays different behaviors based on confidence levels
- **Requirement 17.5:** Example test PDF with diverse content for testing scenarios

## Next Steps

After running the demo scenarios, you can:

1. **View Analytics:** Check the faculty analytics dashboard to see question statistics
2. **Test Frontend:** Use the sample PDF in the frontend upload interface
3. **Explore Sources:** Click "View Sources" in the UI to see explainability features
4. **Test Settings:** Try enabling strict mode and academic integrity mode
5. **Check Contradictions:** Review any flagged contradictions in the faculty interface

## Notes

- The demo script uses a fixed course ID (`demo-cs301-fall2024`) for consistency
- Each run will re-upload the syllabus (idempotent operation)
- The script includes a 2-second delay after upload to allow indexing to complete
- All API calls include proper error handling and timeout settings
- The sample syllabus is designed to be realistic and comprehensive for thorough testing
