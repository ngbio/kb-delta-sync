from main import clean_html_to_markdown, compute_hash

def test_clean_html_removes_nav_and_keeps_heading():
    html = "<nav>Menu</nav><h1>Setup Guide</h1><p>Step 1: <a href='/docs/start'>Start</a></p>"
    md_text = clean_html_to_markdown(html, "Setup Guide", "https://support.optisigns.com/1")
    assert "Menu" not in md_text
    assert "# Setup Guide" in md_text
    assert "[Start](/docs/start)" in md_text
    assert "Article URL: https://support.optisigns.com/1" in md_text

def test_compute_hash_detects_change():
    h1 = compute_hash("Version 1")
    h2 = compute_hash("Version 1")
    h3 = compute_hash("Version 2")
    assert h1 == h2
    assert h1 != h3