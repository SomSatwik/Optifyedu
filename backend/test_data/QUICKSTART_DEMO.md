# Quick Start Guide: SyllabusGuard Demo

This guide will help you quickly run the SyllabusGuard demo scenarios.

## Prerequisites

1. **Backend dependencies installed:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Environment variables configured:**
   - Copy `.env.example` to `.env`
   - Set your `GEMINI_API_KEY`
   - Set `DATABASE_URL` (or use default SQLite)

3. **Database initialized:**
   ```bash
   cd backend/database
   # Run schema.sql if using PostgreSQL
   ```

## Quick Start (3 Steps)

### Step 1: Verify Demo Materials

```bash
cd backend
python test_data/verify_demo_materials.py
```

**Expected output:** ✓ All demo materials are ready!

If the sample PDF is missing, generate it:
```bash
python test_data/generate_sample_syllabus.py
```

### Step 2: Start the API Server

**Option A: Direct Python**
```bash
cd backend
python main.py
```

**Option B: Using Docker**
```bash
docker-compose up backend
```

**Verify server is running:**
```bash
curl http://localhost:8000/health
```

Expected response: `{"status":"healthy",...}`

### Step 3: Run Demo Scenarios

```bash
cd backend
python test_data/demo_scenarios.py
```

## What to Expect

The demo will:

1. **Upload the sample syllabus** (CS 301: Data Structures and Algorithms)
   - Extracts text from 3-page PDF
   - Creates chunks with embeddings
   - Stores in ChromaDB
   - Checks for contradictions

2. **Run Scenario 1: High Confidence Question**
   - Question: "When is the midterm exam scheduled?"
   - Expected: 🟢 HIGH confidence, SOURCE_BACKED tag
   - Answer: "October 15, 2024" (direct from syllabus)

3. **Run Scenario 2: Medium Confidence Question**
   - Question: "What topics are covered in this course?"
   - Expected: 🟡 MEDIUM confidence, PARTIALLY_INFERRED tag
   - Answer: General overview with warnings

4. **Run Scenario 3: Unrelated Question (Refusal)**
   - Question: "What is the weather forecast for tomorrow?"
   - Expected: 🔴 LOW confidence, OUTSIDE_SYLLABUS tag
   - Result: Refusal to answer (safety-first approach)

## Sample Output

```
================================================================================
                        SCENARIO 1: Syllabus-Based Question                    
================================================================================

ℹ Question: When is the midterm exam scheduled?
ℹ Expected: HIGH confidence, SOURCE_BACKED tag, direct answer from syllabus

Asking question...

Confidence: ● HIGH (0.82%)
Risk Tag: SOURCE_BACKED

Answer:
The midterm exam is scheduled for October 15, 2024. It will cover topics 
from weeks 1-7, including arrays, linked lists, stacks, queues, and basic 
sorting algorithms.

Sources (3 chunks):
  1. Page 2 (similarity: 0.85%)
     Week 7-8: Sorting Algorithms Topics: Bubble sort, insertion sort...
  2. Page 1 (similarity: 0.82%)
     Midterm Exam (25%): Scheduled for October 15, 2024...
  3. Page 2 (similarity: 0.78%)
     Assignment 3 Due: Implement and compare sorting algorithms...

Verification:
✓ Scenario 1 PASSED: High confidence answer with SOURCE_BACKED tag
```

## Troubleshooting

### "Could not connect to API server"

**Problem:** Backend server is not running

**Solution:**
```bash
cd backend
python main.py
```

Wait for: `INFO: Uvicorn running on http://0.0.0.0:8000`

### "Upload failed with status 401"

**Problem:** API key mismatch

**Solution:**
```bash
export API_KEY="test-api-key-12345"
python test_data/demo_scenarios.py
```

Or edit the API key in your `.env` file.

### "Upload failed with status 500"

**Problem:** Missing Gemini API key or database connection

**Solution:**
1. Check `.env` file has `GEMINI_API_KEY`
2. Verify database is accessible
3. Check logs: `tail -f backend/logs/app.log`

### "Sample PDF not found"

**Problem:** PDF not generated yet

**Solution:**
```bash
cd backend
python test_data/generate_sample_syllabus.py
```

### "No chunks retrieved"

**Problem:** Syllabus not indexed yet

**Solution:**
1. Wait 5-10 seconds after upload
2. Check ChromaDB directory exists: `ls chroma_data/`
3. Re-run upload if needed

## Advanced Usage

### Custom Questions

Edit `demo_scenarios.py` and add your own questions:

```python
def run_custom_scenario():
    question = "Your custom question here"
    result = ask_question(question)
    display_answer(result, scenario_num=4)

# Add to main():
run_custom_scenario()
```

### Different Modes

Test academic integrity modes:

```python
# Hints mode (provides guidance instead of direct answers)
result = ask_question(question, mode="hints")

# Strict mode (only HIGH confidence answers)
result = ask_question(question, mode="strict")
```

### Multiple Courses

Test multi-tenant isolation:

```python
COURSE_ID = "demo-cs302-spring2024"
INSTITUTION_ID = "another-university"
```

## Next Steps

After running the demo:

1. **Explore the Frontend:**
   ```bash
   cd frontend
   npm run dev
   ```
   Visit: http://localhost:3000

2. **View Analytics:**
   - Navigate to Faculty Dashboard
   - Check question statistics
   - View confidence breakdown
   - Identify learning gaps

3. **Test Additional Features:**
   - Source viewer (explainability)
   - Coverage heatmap
   - Contradiction detection
   - Audit logs

4. **Run Integration Tests:**
   ```bash
   cd backend
   pytest tests/integration/
   ```

## Demo Video Script

If recording a demo video, follow this script:

1. **Introduction (30 seconds)**
   - "SyllabusGuard is a hallucination-resistant academic AI system"
   - "It provides syllabus-grounded answers with confidence scoring"

2. **Upload Syllabus (1 minute)**
   - Show PDF upload interface
   - Highlight indexing progress
   - Show chunk count and contradiction detection

3. **Scenario 1: High Confidence (1 minute)**
   - Ask: "When is the midterm exam?"
   - Show HIGH confidence badge
   - Click "View Sources" to show grounding

4. **Scenario 2: Medium Confidence (1 minute)**
   - Ask: "What topics are covered?"
   - Show MEDIUM confidence with warnings
   - Explain PARTIALLY_INFERRED tag

5. **Scenario 3: Refusal (1 minute)**
   - Ask: "What's the weather tomorrow?"
   - Show refusal message
   - Explain safety-first approach

6. **Analytics Dashboard (1 minute)**
   - Show question statistics
   - Highlight confidence breakdown
   - Point out learning gaps

7. **Conclusion (30 seconds)**
   - Recap key features
   - Emphasize grounding and explainability

## Support

For issues or questions:
- Check the main README.md
- Review docs/SETUP_GUIDE.md
- Check backend/test_data/README.md
- Open an issue on GitHub

## Requirements Validated

This demo validates:
- ✓ Requirement 17.1: Syllabus-based question → HIGH confidence
- ✓ Requirement 17.2: Vague question → MEDIUM confidence
- ✓ Requirement 17.3: Unrelated question → Refusal
- ✓ Requirement 17.4: Visible different behaviors by confidence
- ✓ Requirement 17.5: Example test PDF with diverse content
