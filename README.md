# RAG QA App (Streamlit + SQLite)

A simple local RAG (Retrieval-Augmented QA) system:

- **Login** — username/password, stored in SQLite (`app_data.db`), salted hashes.
- **Upload** — JSON, Markdown, or PDF files.
  - PDF has two modes:
    - **Parsed**: extracts text page-by-page, cleans whitespace, tags page numbers.
    - **Raw / direct chunk**: extracts text as-is, no cleanup — chunked directly.
- **Chunk viewer** — browse every chunk stored for each uploaded document.
- **Ask Question** — retrieves the most relevant chunks (TF-IDF + cosine similarity)
  and shows them, then sends them as context to Claude to generate an answer.

## 1. Install dependencies

```bash
cd rag_app
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Set your Anthropic API key

The QA step calls the Anthropic API. Get a key from https://console.anthropic.com/
and set it as an environment variable:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."      # macOS/Linux
setx ANTHROPIC_API_KEY "sk-ant-..."        # Windows (new terminal needed after)
```

Alternatively, you can paste the key directly into the "Ask Question" page's
API key field at runtime (it is not stored anywhere).

## 3. Run the app

```bash
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501).

## 4. Usage flow

1. **Register** a new account (or log in if you already have one).
2. Go to **Upload** → pick file type (JSON / Markdown / PDF) → for PDF, choose
   Parsed or Raw mode → set chunk size/overlap → upload a file → "Process & Store".
3. Go to **Chunks** → pick a document → expand each chunk to inspect it.
4. Go to **Ask Question** → type a question → click "Search & Answer".
   - You'll see the **retrieved chunks** with similarity scores first.
   - Then the **generated answer** from Claude, grounded in those chunks.

## Project structure

```
multidoc_chatbot/
├── app.py                # Streamlit UI + page routing + login gate
├── auth.py               # Register/login logic (SQLite, salted hash)
├── db.py                  # SQLite schema + CRUD helpers
├── ingest_utils.py        # JSON/Markdown/PDF -> text, plus chunking
├── retrieval_utils.py     # TF-IDF based chunk retrieval
├── qa_utils.py             # Calls Anthropic API with retrieved context
├── requirements.txt
└── app_data.db             # created automatically on first run
```

## Notes / things you can extend later

- **Retrieval**: currently TF-IDF (`scikit-learn`), which needs no external
  model download. If you later have access to embedding models (e.g. via
  `sentence-transformers` or the Anthropic/OpenAI embeddings API), you can
  swap `retrieval_utils.py` for real vector embeddings + a vector DB
  (e.g. FAISS/Chroma) for better semantic matching.
- **Multi-user isolation**: all documents/chunks are scoped by `user_id`, so
  each logged-in user only sees their own uploads.
- **Chunk size/overlap**: adjustable per-upload in the Upload page.
