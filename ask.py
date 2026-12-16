import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import ServerError, ClientError

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

store = next(s for s in client.file_search_stores.list() if s.display_name == "optisigns-kb-store")

system_prompt = """You are OptiBot, the customer-support bot for OptiSigns.com.
Tone: helpful, factual, concise.
Only answer using the uploaded docs.
Max 5 bullet points; else link to the doc.
Cite up to 3 "Article URL:" lines per reply.

Formatting rule: Always end your reply with the plain text line(s) starting with "Article URL: " followed by the full raw URL (do not wrap the URL in Markdown brackets)."""

models_to_try = ["gemini-3.5-flash-lite", "gemini-3-flash", "gemini-2.5-pro"]

for model_name in models_to_try:
    try:
        response = client.models.generate_content(
            model=model_name,
            contents="How do I add a YouTube video?",
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=[types.Tool(file_search=types.FileSearch(file_search_store_names=[store.name]))],
            ),
        )
        print(f"[Model: {model_name}]\n")
        print(response.text)
        break
    except (ServerError, ClientError) as e:
        print(f"{model_name} unavailable ({e.code}), trying next...")
        time.sleep(1)