"""
app.py — Main Streamlit entrypoint.

Flow:
1. Login / Register screen (SQLite-backed) gates everything else.
2. Once logged in, sidebar lets you switch between:
   - Upload (JSON / Markdown / PDF -> chunk -> store in SQLite)
   - Chunks (browse stored chunks per document)
   - Ask Question (retrieval + QA)
"""

import streamlit as st

from db import (
    init_db,
    insert_document,
    insert_chunks,
    get_documents,
    get_chunks_for_document,
    get_all_chunks_for_user,
    delete_document,
)
from auth import register_user, verify_user
from ingest_utils import (
    json_to_text,
    markdown_to_text,
    pdf_to_text_parsed,
    pdf_to_text_raw,
    chunk_text,
)
from retrieval_utils import retrieve_top_chunks
from qa_utils import ask_question

st.set_page_config(page_title="RAG QA App", page_icon="📚", layout="wide")
init_db()


# ---------------------------------------------------------------------------
# Auth gate
# ---------------------------------------------------------------------------

def login_screen():
    st.title("📚 RAG QA App — Login")

    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Login")
            if submitted:
                user, msg = verify_user(username, password)
                if user:
                    st.session_state.user_id = user["id"]
                    st.session_state.username = user["username"]
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with tab_register:
        with st.form("register_form"):
            new_username = st.text_input("Choose a username", key="reg_username")
            new_password = st.text_input("Choose a password", type="password", key="reg_password")
            submitted = st.form_submit_button("Register")
            if submitted:
                ok, msg = register_user(new_username, new_password)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)


def logout():
    for key in ["user_id", "username"]:
        st.session_state.pop(key, None)
    st.rerun()


# ---------------------------------------------------------------------------
# Page: Upload
# ---------------------------------------------------------------------------

def page_upload():
    st.header("📤 Upload Data")

    filetype = st.radio("File type", ["JSON", "Markdown", "PDF"], horizontal=True)

    pdf_mode = None
    if filetype == "PDF":
        pdf_mode = st.radio(
            "PDF handling mode",
            ["Parsed (clean, page-aware)", "Raw / direct chunk"],
            horizontal=True,
            help="Parsed mode cleans up whitespace and tags page numbers. "
                 "Raw mode just extracts text as-is and chunks it directly.",
        )

    col1, col2 = st.columns(2)
    with col1:
        chunk_size = st.number_input("Chunk size (characters)", min_value=100, max_value=5000, value=800, step=50)
    with col2:
        overlap = st.number_input("Chunk overlap (characters)", min_value=0, max_value=2000, value=150, step=25)

    ext_map = {"JSON": ["json"], "Markdown": ["md", "markdown"], "PDF": ["pdf"]}
    uploaded_file = st.file_uploader("Choose a file", type=ext_map[filetype])

    if uploaded_file and st.button("Process & Store"):
        file_bytes = uploaded_file.read()

        try:
            if filetype == "JSON":
                text = json_to_text(file_bytes)
                mode = None
            elif filetype == "Markdown":
                text = markdown_to_text(file_bytes)
                mode = None
            else:  # PDF
                if pdf_mode.startswith("Parsed"):
                    text = pdf_to_text_parsed(file_bytes)
                    mode = "parsed"
                else:
                    text = pdf_to_text_raw(file_bytes)
                    mode = "raw"
        except Exception as e:
            st.error(f"File process garda error bhayo: {e}")
            return

        if not text.strip():
            st.warning("File bata kunai text extract bhayena.")
            return

        chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)

        doc_id = insert_document(
            user_id=st.session_state.user_id,
            filename=uploaded_file.name,
            filetype=filetype.lower(),
            mode=mode,
        )
        insert_chunks(doc_id, st.session_state.user_id, chunks)

        st.success(f"✅ '{uploaded_file.name}' processed: {len(chunks)} chunks stored.")
        with st.expander("Preview first 2 chunks"):
            for c in chunks[:2]:
                st.code(c)


# ---------------------------------------------------------------------------
# Page: Chunks browser
# ---------------------------------------------------------------------------

def page_chunks():
    st.header("🔎 Browse Stored Chunks")

    docs = get_documents(st.session_state.user_id)
    if not docs:
        st.info("Halinu bhako document xaina. Pahila 'Upload' page bata kehi upload garnus.")
        return

    doc_labels = {
        f"{d['filename']}  ·  {d['filetype']}{' / ' + d['mode'] if d['mode'] else ''}  ·  id={d['id']}": d
        for d in docs
    }
    choice = st.selectbox("Select a document", list(doc_labels.keys()))
    selected_doc = doc_labels[choice]

    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("🗑️ Delete this document"):
            delete_document(selected_doc["id"], st.session_state.user_id)
            st.success("Document deleted.")
            st.rerun()

    chunks = get_chunks_for_document(selected_doc["id"])
    st.caption(f"{len(chunks)} chunks total")

    for c in chunks:
        with st.expander(f"Chunk #{c['chunk_index']}  ({len(c['content'])} chars)"):
            st.write(c["content"])


# ---------------------------------------------------------------------------
# Page: Ask Question (retrieval + QA)
# ---------------------------------------------------------------------------

def page_ask():
    st.header("💬 Ask a Question")

    all_chunks = get_all_chunks_for_user(st.session_state.user_id)
    if not all_chunks:
        st.info("Halinu bhako document xaina. Pahila 'Upload' page bata kehi upload garnus.")
        return

    top_k = st.slider("How many chunks to retrieve", min_value=1, max_value=10, value=4)

    api_key_override = st.text_input(
        "Anthropic API key (optional — leave blank to use ANTHROPIC_API_KEY env var)",
        type="password",
    )

    question = st.text_input("Your question")

    if st.button("Search & Answer") and question.strip():
        with st.spinner("Retrieving relevant chunks..."):
            retrieved = retrieve_top_chunks(question, all_chunks, top_k=top_k)

        st.subheader("📎 Retrieved Chunks")
        if not retrieved:
            st.warning("Kunai relevant chunk bhetiena.")
        else:
            for item in retrieved:
                row = item["row"]
                with st.expander(
                    f"Score {item['score']:.3f} · {row['filename']} · chunk #{row['chunk_index']}"
                ):
                    st.write(row["content"])

        st.subheader("🧠 Answer")
        with st.spinner("Asking Claude..."):
            answer = ask_question(question, retrieved, api_key=api_key_override or None)
        st.write(answer)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    if "user_id" not in st.session_state:
        login_screen()
        return

    st.sidebar.title(f"👋 Hi, {st.session_state.username}")
    page = st.sidebar.radio("Navigate", ["Upload", "Chunks", "Ask Question"])
    st.sidebar.divider()
    if st.sidebar.button("Logout"):
        logout()

    if page == "Upload":
        page_upload()
    elif page == "Chunks":
        page_chunks()
    elif page == "Ask Question":
        page_ask()


if __name__ == "__main__":
    main()
