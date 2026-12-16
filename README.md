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