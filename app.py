import base64
import tempfile
import os
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from fpdf import FPDF
from langchain_openai import ChatOpenAI

from prompt import prompt
from utils.pdf_reader import read_pdf
from utils.docx_reader import read_docx
from utils.url_reader import read_url

load_dotenv()

chat_model = ChatOpenAI(model="gpt-4o-mini", max_tokens=1000)
chain = prompt | chat_model


def summarize(text: str, style: str) -> str:
    response = chain.invoke({"type": style, "text": text})
    return response.content


def reading_time_str(word_count: int) -> str:
    mins = max(1, round(word_count / 200))
    return f"~{mins} min read"


def make_pdf_bytes(text: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, text)
    return bytes(pdf.output())


def add_to_history(title: str, summary: str):
    entry = {
        "title": (title[:57] + "...") if len(title) > 57 else title,
        "summary": summary,
        "ts": datetime.now().strftime("%H:%M:%S"),
    }
    h = st.session_state.setdefault("history", [])
    h.insert(0, entry)
    st.session_state["history"] = h[:5]


def show_result(result: str, key: str):
    """Display summary with word count, copy, download, and summarize-again controls."""
    st.subheader("Summary")
    st.write(result)
    wc = len(result.split())
    st.caption(f"Summary word count: {wc}  ·  {reading_time_str(wc)}")

    c1, c2, c3 = st.columns(3)
    encoded = base64.b64encode(result.encode()).decode()
    with c1:
        components.html(
            f"""
            <button onclick="
                var t=atob('{encoded}');
                navigator.clipboard.writeText(t).then(()=>{{
                    var m=document.getElementById('cp_{key}');
                    m.style.display='inline';
                    setTimeout(()=>m.style.display='none',2000);
                }});
            " style="padding:6px 14px;border-radius:5px;cursor:pointer;border:1px solid #ccc;background:#fff;">
            📋 Copy Summary</button>
            <span id="cp_{key}" style="display:none;color:green;margin-left:8px;font-size:13px;">✓ Copied!</span>
            """,
            height=42,
        )
    with c2:
        st.download_button(
            "⬇️ Download .txt",
            data=result.encode(),
            file_name="summary.txt",
            mime="text/plain",
            key=f"dl_txt_{key}",
        )


# ── UI ────────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="AI Text Summarizer", layout="wide")
st.title("AI Text Summarizer")

STYLES = ["bullet point", "paragraph", "numbered list", "one sentence"]

# ── Sidebar: Summary History ──────────────────────────────────────────────────
with st.sidebar:
    st.header("🕑 Summary History")
    history = st.session_state.get("history", [])
    if not history:
        st.caption("No summaries yet.")
    for i, item in enumerate(history):
        if st.button(f"{item['ts']}  —  {item['title']}", key=f"hist_{i}"):
            st.session_state["restored"] = item["summary"]
    if st.session_state.get("restored"):
        st.divider()
        st.subheader("Restored Summary")
        st.write(st.session_state["restored"])
        if st.button("✕ Clear", key="clear_restored"):
            del st.session_state["restored"]

tab1, tab2, tab3 = st.tabs(["Plain Text", "PDF / Word Doc", "URL"])


# ── Tab 1: Plain Text ─────────────────────────────────────────────────────────
with tab1:
    text_input = st.text_area("Paste your text here", height=300)

    words = text_input.split() if text_input.strip() else []
    total_words = len(words)

    if total_words > 0:
        st.caption(f"Word count: {total_words}  ·  {reading_time_str(total_words)}")
        max_words = st.slider(
            "Truncate input to (words)",
            min_value=min(10, total_words),
            max_value=total_words,
            value=total_words,
            step=10,
            key="slider_text",
        )
        truncated_text = " ".join(words[:max_words])
        if max_words < total_words:
            st.info(f"Sending {max_words} of {total_words} words to the model ({max_words / total_words:.0%} of input).")
        else:
            st.info(f"Sending all {total_words} words to the model.")
    else:
        truncated_text = ""

    style = st.selectbox("Summary style", STYLES, key="style_text")

    btn_col1, btn_col2 = st.columns([1, 1])
    with btn_col1:
        do_summarize = st.button("Summarize", key="btn_text")
    with btn_col2:
        do_again = st.button("🔄 Summarize Again", key="btn_again_text") if "result_text" in st.session_state else False

    if do_summarize or do_again:
        if not text_input.strip():
            st.warning("Please enter some text.")
        else:
            with st.spinner("Summarizing..."):
                st.session_state["result_text"] = summarize(truncated_text, style)
            add_to_history(truncated_text[:60], st.session_state["result_text"])

    if "result_text" in st.session_state:
        show_result(st.session_state["result_text"], "text")


# ── Tab 2: PDF / Word Doc ─────────────────────────────────────────────────────
with tab2:
    uploaded_file = st.file_uploader("Upload a PDF or Word document", type=["pdf", "docx"])
    style = st.selectbox("Summary style", STYLES, key="style_file")

    if st.button("Load File", key="btn_load_file"):
        if uploaded_file is None:
            st.warning("Please upload a file.")
        elif uploaded_file.size > 5 * 1024 * 1024:
            st.error(f"File is too large ({uploaded_file.size / (1024 * 1024):.1f} MB). Maximum allowed size is 5 MB.")
        else:
            suffix = ".pdf" if uploaded_file.type == "application/pdf" else ".docx"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name
            try:
                with st.spinner("Reading file..."):
                    extracted = read_pdf(tmp_path) if suffix == ".pdf" else read_docx(tmp_path)
            finally:
                os.remove(tmp_path)
            if not extracted.strip():
                st.error("Could not extract text from the file.")
            else:
                st.session_state["file_text"] = extracted
                st.session_state.pop("result_file", None)

    file_text = st.session_state.get("file_text", "")
    if file_text.strip():
        file_words = file_text.split()
        file_total = len(file_words)
        st.caption(f"Extracted word count: {file_total}  ·  {reading_time_str(file_total)}")

        file_max = st.slider(
            "Truncate input to (words)",
            min_value=min(10, file_total),
            max_value=file_total,
            value=file_total,
            step=10,
            key="slider_file",
        )
        truncated_file = " ".join(file_words[:file_max])
        if file_max < file_total:
            st.info(f"Sending {file_max} of {file_total} words to the model ({file_max / file_total:.0%} of input).")
        else:
            st.info(f"Sending all {file_total} words to the model.")

        btn_col1, btn_col2 = st.columns([1, 1])
        with btn_col1:
            do_sum_file = st.button("Summarize", key="btn_file")
        with btn_col2:
            do_again_file = st.button("🔄 Summarize Again", key="btn_again_file") if "result_file" in st.session_state else False

        if do_sum_file or do_again_file:
            with st.spinner("Summarizing..."):
                st.session_state["result_file"] = summarize(truncated_file, style)
            add_to_history(truncated_file[:60], st.session_state["result_file"])

        if "result_file" in st.session_state:
            show_result(st.session_state["result_file"], "file")


# ── Tab 3: URL ────────────────────────────────────────────────────────────────
with tab3:
    url_input = st.text_input("Paste a URL")
    style = st.selectbox("Summary style", STYLES, key="style_url")

    if st.button("Fetch URL", key="btn_fetch_url"):
        if not url_input.strip():
            st.warning("Please enter a URL.")
        else:
            try:
                with st.spinner("Fetching page..."):
                    fetched = read_url(url_input)
                if not fetched.strip():
                    st.error("Could not extract content from the URL.")
                else:
                    st.session_state["url_text"] = fetched
                    st.session_state.pop("result_url", None)
            except Exception as e:
                st.error(f"Failed to load URL: {e}")

    url_text = st.session_state.get("url_text", "")
    if url_text.strip():
        url_words = url_text.split()
        url_total = len(url_words)
        st.caption(f"Fetched word count: {url_total}  ·  {reading_time_str(url_total)}")

        url_max = st.slider(
            "Truncate input to (words)",
            min_value=min(10, url_total),
            max_value=url_total,
            value=url_total,
            step=10,
            key="slider_url",
        )
        truncated_url = " ".join(url_words[:url_max])
        if url_max < url_total:
            st.info(f"Sending {url_max} of {url_total} words to the model ({url_max / url_total:.0%} of input).")
        else:
            st.info(f"Sending all {url_total} words to the model.")

        btn_col1, btn_col2 = st.columns([1, 1])
        with btn_col1:
            do_sum_url = st.button("Summarize", key="btn_url")
        with btn_col2:
            do_again_url = st.button("🔄 Summarize Again", key="btn_again_url") if "result_url" in st.session_state else False

        if do_sum_url or do_again_url:
            with st.spinner("Summarizing..."):
                st.session_state["result_url"] = summarize(truncated_url, style)
            add_to_history(url_input, st.session_state["result_url"])

        if "result_url" in st.session_state:
            show_result(st.session_state["result_url"], "url")
