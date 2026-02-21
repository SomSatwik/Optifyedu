# SyllabusGuard Frontend Demo

A lightweight HTML/JavaScript interface for the SyllabusGuard API.

## Features

- 📄 **PDF Upload**: Upload and process syllabus PDFs with optional contradiction detection
- ❓ **Question Answering**: Ask questions with confidence scoring and risk tagging
- 📊 **Analytics Dashboard**: View question statistics and learning gaps

## Quick Start

### Prerequisites

- SyllabusGuard backend running (default: `http://localhost:8000`)
- Modern web browser
- API key (default: `default_dev_key`)

### Setup

1. **Start the Backend**:
   ```bash
   cd ../backend
   venv\Scripts\activate  # Windows
   uvicorn main:app --reload
   ```

2. **Open the Frontend**:
   - Simply open `index.html` in your browser
   - Or use a local server:
     ```bash
     # Python 3
     python -m http.server 3000
     
     # Node.js
     npx http-server -p 3000
     ```

3. **Configure Settings**:
   - Set your API key (bottom of page)
   - Set API URL if different from `http://localhost:8000`

## Usage

### Upload a Syllabus

1. Go to the "Upload Syllabus" tab
2. Select a PDF file
3. Enter course details (subject, course ID, institution)
4. Optionally enable contradiction detection
5. Click "Upload & Process"

### Ask Questions

1. Go to the "Ask Questions" tab
2. Enter the course ID
3. Type your question
4. Select answer mode (Full or Strict)
5. Click "Ask Question"

The answer will display with:
- Confidence level badge (HIGH/MEDIUM/LOW)
- Risk tag (SOURCE_BACKED/PARTIALLY_INFERRED/SPECULATIVE)
- Similarity score and processing time

### View Analytics

1. Go to the "Analytics" tab
2. Enter the course ID
3. Click "Load Analytics"

View:
- Total questions asked
- Average confidence score
- Risk distribution
- Learning gaps (low confidence queries)

## UI Components

### Confidence Badges
- 🟢 **HIGH**: Green badge - Highly confident answer
- 🟡 **MEDIUM**: Yellow badge - Moderately confident
- 🔴 **LOW**: Red badge - Low confidence (may be refused)

### Risk Tags
- 🔵 **SOURCE_BACKED**: Direct from syllabus
- 🟡 **PARTIALLY_INFERRED**: Some inference required
- 🔴 **SPECULATIVE**: Significant inference

## Configuration

Edit settings at the bottom of the page:
- **API Key**: Authentication key for the backend
- **API URL**: Backend server URL

## Browser Compatibility

- Chrome/Edge: ✅ Full support
- Firefox: ✅ Full support
- Safari: ✅ Full support

## Development

### File Structure
```
frontend/
├── index.html    # Main HTML structure
├── styles.css    # Modern CSS styling
├── app.js        # API integration logic
└── README.md     # This file
```

### Customization

**Colors**: Edit CSS variables in `styles.css`:
```css
:root {
    --primary: #4f46e5;
    --success: #10b981;
    --warning: #f59e0b;
    --danger: #ef4444;
}
```

**API Endpoints**: Modify in `app.js`:
```javascript
const getApiUrl = () => document.getElementById('api-url').value;
```

## Troubleshooting

**CORS Errors**:
- Ensure backend CORS is configured for your frontend origin
- Check `CORS_ORIGINS` in backend `.env`

**401 Unauthorized**:
- Verify API key matches backend `APP_API_KEY`

**Connection Refused**:
- Ensure backend is running on the configured URL
- Check firewall settings

## Next Steps

This demo provides immediate functionality. For production:

1. **Migrate to React/Next.js** for better state management
2. **Add authentication** for multi-user support
3. **Implement routing** for better navigation
4. **Add real-time updates** with WebSockets
5. **Enhance analytics** with charts and visualizations

## License

MIT License - See LICENSE file for details
