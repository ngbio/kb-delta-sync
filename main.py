import os
import re
import json
import hashlib
import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

ZENDESK_API_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json"
ARTICLES_DIR = "articles"
STATE_FILE = "state.json"
STORE_DISPLAY_NAME = "optisigns-kb-store"


def clean_html_to_markdown(html_content: str, title: str, url: str) -> str:
    """Chuyển HTML thành Markdown sạch, giữ headings, code blocks, relative links."""
    soup = BeautifulSoup(html_content or "", "html.parser")
    for tag in soup(["nav", "footer", "script", "style", "aside"]):
        tag.decompose()

    markdown_body = md(
        str(soup),
        heading_style="ATX",
        code_language="",
        strip=["img"]
    )
    # Gộp nhiều dòng trống liên tiếp thành tối đa 2 dòng
    markdown_body = re.sub(r"\n{3,}", "\n\n", markdown_body).strip()

    header = f"# {title}\nArticle URL: {url}\n\n"
    return header + markdown_body


def compute_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(state: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def fetch_articles(limit: int = 40) -> list:
    """Lấy >= 30 bài viết từ Zendesk Help Center API."""
    articles = []
    url = f"{ZENDESK_API_URL}?per_page=50"
    while url and len(articles) < limit:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        for item in data.get("articles", []):
            if not item.get("draft") and item.get("body"):
                articles.append(item)
                if len(articles) >= limit:
                    break
        url = data.get("next_page")
    return articles


def get_or_create_store(client: genai.Client):
    """Tìm hoặc tạo mới Vector Store (File Search Store) trên Gemini."""
    for store in client.file_search_stores.list():
        if store.display_name == STORE_DISPLAY_NAME:
            return store
    return client.file_search_stores.create(
        config={"display_name": STORE_DISPLAY_NAME}
    )


def estimate_chunks(text: str, chunk_size: int = 1000) -> int:
    """Ước tính số chunk dựa trên độ dài ký tự (1000 chars/chunk)."""
    return max(1, (len(text) + chunk_size - 1) // chunk_size)


def main():
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY or API_KEY environment variable.")

    limit = int(os.getenv("ARTICLES_LIMIT", "40"))
    os.makedirs(ARTICLES_DIR, exist_ok=True)

    client = genai.Client(api_key=api_key)
    store = get_or_create_store(client)
    print(f"Using Vector Store: {store.name} ({STORE_DISPLAY_NAME})")

    state = load_state()
    articles = fetch_articles(limit=limit)
    print(f"Fetched {len(articles)} articles from support.optisigns.com")

    added_count = 0
    updated_count = 0
    skipped_count = 0
    total_chunks_embedded = 0

    for art in articles:
        art_id = str(art["id"])
        title = art["title"]
        html_url = art["html_url"]
        slug = re.sub(r"[^a-zA-Z0-9\-]+", "-", title.lower()).strip("-")[:60]
        filename = f"{art_id}-{slug}.md"
        filepath = os.path.join(ARTICLES_DIR, filename)

        md_content = clean_html_to_markdown(art["body"], title, html_url)
        content_hash = compute_hash(md_content)

        # Kiểm tra delta: mới, cập nhật hay không đổi
        prev_record = state.get(art_id)
        if prev_record and prev_record.get("hash") == content_hash:
            skipped_count += 1
            continue

        # Lưu file .md ra đĩa
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(md_content)

        # Upload file lên Gemini File Search Store qua API
        operation = client.file_search_stores.upload_to_file_search_store(
            file=filepath,
            file_search_store_name=store.name,
            config={
                "display_name": filename,
                "mime_type": "text/markdown",
                "chunking_config": {
                    "white_space_config": {
                        "max_tokens_per_chunk": 300,
                        "max_overlap_tokens": 30,
                    }
                },
            },
        )
        # Chờ xử lý embedding hoàn tất
        while not operation.done:
            import time
            time.sleep(1)
            operation = client.operations.get(operation)

        chunks = estimate_chunks(md_content)
        total_chunks_embedded += chunks

        if prev_record is None:
            added_count += 1
        else:
            updated_count += 1

        state[art_id] = {
            "hash": content_hash,
            "filename": filename,
            "url": html_url,
            "chunks": chunks,
        }

    save_state(state)

    print("\n=== SYNC SUMMARY ===")
    print(f"Files added   : {added_count}")
    print(f"Files updated : {updated_count}")
    print(f"Files skipped : {skipped_count}")
    print(f"Total files uploaded this run : {added_count + updated_count}")
    print(f"Total chunks embedded this run: {total_chunks_embedded}")


if __name__ == "__main__":
    main()