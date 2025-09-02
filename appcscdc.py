
# ==== Integrated Gemini API Keys ====
GEMINI_KEYS = [
    "AIzaSyDYFODw_sfvKM0fg9ZrKJ7lcxpiVWSgrLs",
    "AIzaSyB1ozgKFfSp3pdVaQKHD-ibI7Ip3TyPDEU",
    "AIzaSyDAXzhiUXw_szerCAckaSl0MepBO3U6n3o",
    "AIzaSyBr2L2wxUyPlzPaK1aQs5JptuwMcDuQvYI",
    "AIzaSyAd9BuVvJ-ILzZWr_Rlp4Ytu3OpWoG-1pw"
]

current_key_index = 0

def get_gemini_key():
    global current_key_index
    key = GEMINI_KEYS[current_key_index]
    return key

def rotate_gemini_key():
    global current_key_index
    current_key_index = (current_key_index + 1) % len(GEMINI_KEYS)
    return GEMINI_KEYS[current_key_index]
# ==== End Gemini API Keys ====

# ==== Integrated Google API Keys ====
GOOGLE_KEYS = [
    "AIzaSyBTwXTQDotSnDk9Y9PKBvAwB0Wx6sOacV0",
    "AIzaSyBorb-rz-h-xf4dkGzmsZ5JxcVT5z3Vlmk",
    "AIzaSyBHsXSyc37Ja5oRT45ETN-w57N4smPWudM"
]

current_google_index = 0

def get_google_key():
    global current_google_index
    key = GOOGLE_KEYS[current_google_index]
    return key

def rotate_google_key():
    global current_google_index
    current_google_index = (current_google_index + 1) % len(GOOGLE_KEYS)
    return GOOGLE_KEYS[current_google_index]
# ==== End Google API Keys ====

# ==== Integrated Search Engine ID ====
SEARCH_ENGINE_ID = "65f9f83e571714c22"
def get_search_engine_id():
    return SEARCH_ENGINE_ID
# ==== End Search Engine ID ====



import streamlit as st
import requests
from google import genai
import itertools
import json
import os
import pandas as pd
import re

PROMPT_MEMORY_FILE = "prompt_memory.json"

# ===== UI for API Keys =====


DEFAULT_CX = "65f9f83e571714c22"
search_engine_id = get_search_engine_id()  # auto-loaded get_google_key()

# Sidebar: Iteration control



# Gemini response handler with auto-rotation
def get_gemini_response(prompt: str) -> str:
    for attempt in range(len(GEMINI_KEYS)):
        api_key = get_gemini_key()
        st.info(f"🔑 Using Gemini key #{attempt+1}")
        try:
            gemini_client = genai.Client(api_key=api_key)
            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[prompt]
            )
            if not response or not response.text.strip():
                rotate_gemini_key()
                continue
            return response.text.strip()
        except Exception:
            rotate_gemini_key()
    st.error("⚠️ Too many people on sciGAP today. API key limit reached.\\n"
             "👉 Please use your own API keys on this alternate app: "
             "[scigap-riverknowledge.streamlit.app](https://scigap-riverknowledge.streamlit.app/)")
    if st.button("🔄 Retry"):
        st.experimental_rerun()
    return None
# Google search handler with auto-rotation
def google_search(query: str, num: int = 5):
    for attempt in range(len(GOOGLE_KEYS)):
        api_key = get_google_key()
        st.info(f"🔑 Using Google key #{attempt+1}")
        try:
            service = build("customsearch", "v1", developerKey=api_key)
            res = service.cse().list(q=query, cx=get_search_engine_id(), num=num).execute()
            if "items" not in res:
                rotate_google_key()
                continue
            return res["items"]
        except Exception:
            rotate_google_key()
    st.error("⚠️ Too many people on sciGAP today. API key limit reached.\\n"
             "👉 Please use your own API keys on this alternate app: "
             "[scigap-riverknowledge.streamlit.app](https://scigap-riverknowledge.streamlit.app/)")
    if st.button("🔄 Retry"):
        st.experimental_rerun()
    return None
def main():
    st.title("Meta-Analysis Knowledge-Gap Finder 🔍 (Control Mode)")
    # Main page: Iteration control
    max_iterations = st.number_input(
        "🔄 Max Iterations",
        min_value=5,
        max_value=500,
        value=100,
        step=5
    )

    topic = st.text_input("Enter research topic:")
    start_button = st.button("🚀 Begin Search")
    stop_button = st.button("🛑 Stop Analysis")

    if start_button:
        if not topic:
            st.warning("Enter a topic first.")
            return

        base_prompt = (
            "You are a meta-analysis strategist. Based on the summarized findings:\n"
            "{summary}\n\n"
            "1. Identify key knowledge gaps—unresolved questions or contradictions.\n"
            "2. If no gap, propose a refined search query.\n"
            "3. If a gap exists, describe it and suggest a compelling meta-analysis title.\n"
            "Only stop when a gap is clearly identified."
        )

        current_query = topic

        # Ensure CSV exists with correct headers (auto-reset safeguard)
        csv_path = "knowledge_gaps.csv"
        expected_cols = ["Meta_Analysis_Topic", "Gap_Text", "Score", "Other_Output", "Gemini_Blob"]
        if not os.path.exists(csv_path):
            pd.DataFrame(columns=expected_cols).to_csv(csv_path, index=False)
        else:
            try:
                df_check = pd.read_csv(csv_path, nrows=1)
                if list(df_check.columns) != expected_cols:
                    pd.DataFrame(columns=expected_cols).to_csv(csv_path, index=False)
            except Exception:
                pd.DataFrame(columns=expected_cols).to_csv(csv_path, index=False)

        # Initialize live table
        table_placeholder = st.empty()
        df_live = pd.read_csv(csv_path)
        table_placeholder.dataframe(df_live)

        # Progress bar
        progress_bar = st.progress(0)

        for iteration in range(1, max_iterations + 1):
            if stop_button:
                st.warning("⏹️ Analysis stopped manually.")
                break

            st.write(f"### Iteration {iteration}: searching for '{current_query}'")
            snippets = google_search(current_query, num=50)
            if not snippets:
                break

            summary = gpt_summarize(snippets)
            st.write("**Summary of findings:**")
            st.write(summary)

            gap_analysis = gpt_detect_gap(summary, base_prompt)
            st.write("**Gap Analysis & Suggestions:**")
            st.write(gap_analysis)

            save_structured_and_blob(gap_analysis, topic, csv_path, table_placeholder)

            progress_bar.progress(iteration / max_iterations)

            next_query = None
            lower = gap_analysis.lower()
            if "refined query:" in lower:
                next_query = gap_analysis.split("Refined query:")[-1].strip()
            elif "next query:" in lower:
                next_query = gap_analysis.split("Next query:")[-1].strip()

            if not next_query:
                refine_prompt = f"""
The last analysis did not suggest a refined query.

Topic so far: {current_query}
Summary: {summary}

Propose the NEXT refined query to continue searching for potential knowledge gaps in this research area.
Output ONLY the query.
"""
                next_query = get_gemini_response(refine_prompt).strip()
                st.info(f"🔄 Auto-generated next query: {next_query}")

            current_query = next_query

        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            st.subheader("📌 Knowledge Gaps Found (All Runs)")
            table_placeholder.dataframe(df)
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button("📥 Download Knowledge Gaps CSV", csv, "knowledge_gaps.csv", "text/csv")
        else:
            st.info("No strong confirmed knowledge gaps found.")

if __name__ == "__main__":
    main()


