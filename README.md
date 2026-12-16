# Knowledge Base Delta Sync & Support Assistant

Automated ingestion pipeline that fetches help center articles via REST API, normalizes HTML into clean Markdown, performs SHA-256 delta detection, and syncs incremental updates into a Gemini File Search Vector Store.

## 1. Setup

1. Clone the repository and activate a Python virtual environment:
   ```bash
   git clone [https://github.com/ngbio/kb-delta-sync.git](https://github.com/ngbio/kb-delta-sync.git)
   cd kb-delta-sync
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```bash
   cp .env.sample .env
   # Edit .env and set GEMINI_API_KEY=your_api_key
   ```

## 2. How to Run

### Local Execution & Unit Tests
```bash
# Run scraper + delta vector-store sync
python main.py

# Test assistant retrieval & citation formatting
python ask.py

# Run unit tests (HTML-to-Markdown cleaning & delta hash detection)
pytest
```

### Docker Execution
The container executes a single sync run and exits with status code `0`:
```bash
docker build -t kb-sync .
docker run --rm -e API_KEY=your_gemini_api_key kb-sync main.py
```

## 3. Chunking & Citation Strategy
- **Whitespace / Paragraph Chunking:** Configured programmatically via Gemini File Search (`max_tokens_per_chunk: 300`, `max_overlap_tokens: 30`) so multi-step instructions remain coherent across chunk boundaries.
- **Metadata Preservation:** Each normalized Markdown file begins with `# <Title>` and `Article URL: <source_url>`, ensuring retrieved chunks always retain their exact reference URL for concise citations.
- **Delta Detection:** Computes a SHA-256 hash of the cleaned Markdown content and compares it against `state.json`, uploading only `added` or `updated` articles while skipping unchanged ones.

## 4. Daily Job Schedule & Logs
- **Schedule:** Automated daily at `02:00 UTC` via GitHub Actions running the Docker container (`.github/workflows/daily_sync.yml`).
- **Latest Run Logs:** [View Daily Sync Execution Logs](https://github.com/ngbio/kb-delta-sync/actions/runs/49834635683)

## 5. Assistant Sanity Check
Sample query: *"How do I add a YouTube video?"*

![Assistant Demo](<img width="969" height="522" alt="Screenshot 2026-12-16 214308" src="https://github.com/user-attachments/assets/81c1cfe2-e8cc-495f-a75b-5c73ca40f11f" />)
