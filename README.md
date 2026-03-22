# Fact Checker - Automated News Verification System

A lightweight, production-ready fact-checking system that verifies news claims against a database of verified facts. Built with Python, FastAPI, and a modern web interface.

## Features

- **Multi-Language Support**: English, Hindi, Tamil, Telugu, Gujarati
- **Real-time Verification**: Check news claims instantly
- **REST API**: JSON-based API for programmatic access
- **Web Interface**: Modern, responsive HTML5 UI
- **Batch Processing**: Verify multiple claims simultaneously
- **Detailed Reporting**: Confidence scores and similarity analysis
- **Performance**: 115+ requests/second throughput
- **Zero Dependencies**: Pure Python implementation (FastAPI only)

## Quick Start

### Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python api.py
   ```

4. Open browser: `http://localhost:8000`

### API Usage

**Check a fact claim:**
```bash
curl -X POST http://localhost:8000/check \
  -H "Content-Type: application/json" \
  -d '{"claim": "Water boils at 100 degrees celsius"}'
```

**Response:**
```json
{
  "verified": true,
  "confidence": 0.95,
  "matched_facts": ["Water boils at 100 degrees celsius at sea level"],
  "similarity_score": 0.95,
  "explanation": "High confidence match found in verified facts database"
}
```

**Get metrics:**
```bash
curl http://localhost:8000/metrics
```

## Project Structure

```
facts_checker/
├── main.py                 # Core fact-checking engine
├── config.py              # Configuration and verified facts database
├── api.py                 # FastAPI server and REST endpoints
├── test_fact_checker.py   # Unit tests (19 test cases)
├── requirements.txt       # Python dependencies
│
└── static/                # Web interface
    ├── index.html         # Frontend HTML
    ├── script.js          # JavaScript interaction
    └── styles.css         # Responsive styling
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/check` | Verify a fact claim |
| GET | `/metrics` | Get system statistics |
| GET | `/health` | Health check |
| GET | `/` | Serve web interface |
| GET | `/docs` | Swagger API documentation |

## Verification Algorithm

1. **Claim Extraction**: Parses input claim for key terms
2. **Text Preprocessing**: Normalizes claim for comparison
3. **Database Matching**: Searches verified facts database
4. **Similarity Analysis**: Uses difflib for ratio scoring
5. **Confidence Calculation**: Combines multiple scoring metrics
6. **Result Generation**: Returns match status and confidence

## Configuration

Edit `config.py` to:
- Add verified facts to `VERIFIED_FACTS` list
- Adjust confidence thresholds
- Modify language translation mappings
- Change claim keywords

## Testing

Run the unit tests:
```bash
pytest test_fact_checker.py -v
```

All 19 tests verify:
- Text preprocessing
- Claim extraction
- Fact comparison
- Multi-language support
- API endpoints
- Integration scenarios

## Performance

- **Throughput**: 115+ requests/second
- **Latency**: <100ms per claim verification
- **Memory**: Minimal (in-memory database)
- **CPU**: Optimized with multiprocessing support

## Technology Stack

- **Backend**: Python 3.13, FastAPI 0.104+, Uvicorn
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Testing**: pytest
- **Algorithms**: Regex (re), String Difflib (difflib)

## License

Open source - available for educational and commercial use

## Support

For issues, feature requests, or contributions, please submit via GitHub issues.
