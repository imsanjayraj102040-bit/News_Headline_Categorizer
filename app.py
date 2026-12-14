import os
import json
import re
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
st.set_page_config(page_title="News Headline Categorizer", page_icon="📰", layout="wide")

CATEGORIES = ["Politics", "Business", "Tech", "Sports", "Science", "Entertainment", "Other"]
REQUIRED_COLUMNS = ["headline_id", "published_at", "source", "headline", "snippet"]
PROMPT_DIR = Path(__file__).parent / "prompts"
MODEL_DEFAULT = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

def get_secret(name, default=None):
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default

def get_client():
    api_key = get_secret("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key)

def read_prompt(filename, fallback):
    path = PROMPT_DIR / filename
    if path.exists():
        return path.read_text(encoding="utf-8")
    return fallback

def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise

def call_groq(client, system_prompt, user_payload, model):
    response = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}
        ],
    )
    return response.choices[0].message.content or ""

def categorize_data(data, client, model):
    prompt = read_prompt(
        "categorize.txt",
        "Classify every headline into Politics, Business, Tech, Sports, Science, Entertainment, or Other. "
        "Also assess clickbait. Use only supplied text. Return JSON with an items array."
    )
    results = []
    batch_size = 20
    for start in range(0, len(data), batch_size):
        batch = data.iloc[start:start + batch_size]
        payload = {
            "headlines": batch[["headline_id", "headline", "snippet", "source"]].to_dict(orient="records"),
            "required_categories": CATEGORIES
        }
        raw = call_groq(client, prompt, payload, model)
        parsed = extract_json(raw)
        batch_items = parsed.get("items", [])
        if not isinstance(batch_items, list):
            raise ValueError("AI response did not contain a valid items list.")
        results.extend(batch_items)

    expected_ids = set(data["headline_id"].astype(str))
    cleaned = {}
    for item in results:
        if not isinstance(item, dict):
            continue
        hid = str(item.get("headline_id", "")).strip()
        if hid not in expected_ids:
            continue
        category = str(item.get("category", "Other")).strip().title()
        if category not in CATEGORIES:
            category = "Other"
        cleaned[hid] = {
            "category": category,
            "is_clickbait": bool(item.get("is_clickbait", False)),
            "clickbait_reason": str(item.get("clickbait_reason", "")).strip()
        }

    missing = expected_ids - set(cleaned)
    if missing:
        raise ValueError(f"AI did not return valid results for {len(missing)} headline(s). Please retry.")
    return data.assign(
        category=data["headline_id"].astype(str).map(lambda x: cleaned[x]["category"]),
        is_clickbait=data["headline_id"].astype(str).map(lambda x: cleaned[x]["is_clickbait"]),
        clickbait_reason=data["headline_id"].astype(str).map(lambda x: cleaned[x]["clickbait_reason"])
    )

def create_brief(data, client, model):
    prompt = read_prompt(
        "daily_brief.txt",
        "Write a neutral brief of at most 200 words using only the supplied headlines and snippets. "
        "Return JSON with sentences: [{text, headline_ids:[...]}]. Every sentence must cite one or more supplied IDs."
    )
    records = data[["headline_id", "headline", "snippet"]].to_dict(orient="records")
    raw = call_groq(client, prompt, {"headlines": records, "max_words": 200}, model)
    parsed = extract_json(raw)
    sentences = parsed.get("sentences", [])
    valid_ids = set(data["headline_id"].astype(str))
    verified = []
    rejected = []
    for sentence in sentences:
        if not isinstance(sentence, dict):
            continue
        text = str(sentence.get("text", "")).strip()
        ids = sentence.get("headline_ids", [])
        if not isinstance(ids, list):
            rejected.append(text)
            continue
        ids = [str(x).strip() for x in ids]
        if not text or not ids or not set(ids).issubset(valid_ids):
            rejected.append(text)
            continue
        verified.append({"text": text, "headline_ids": ids})
    word_count = sum(len(item["text"].split()) for item in verified)
    while verified and word_count > 200:
        verified.pop()
        word_count = sum(len(item["text"].split()) for item in verified)
    return verified, rejected, word_count

st.title("📰 News Headline Categorizer & Daily Brief")
st.caption("Upload a CSV of news headlines, categorize them with Groq AI, identify clickbait-style wording, and generate a traceable neutral brief.")

with st.sidebar:
    st.header("Settings")
    model = st.text_input("Groq model", value=MODEL_DEFAULT, help="Use a model currently available in your Groq account.")
    st.info("Your API key is read from the environment (.env) or Streamlit secrets. Never paste it into this app or commit it to GitHub.")

uploaded = st.file_uploader("Upload headlines CSV", type=["csv"])
if uploaded is None:
    st.info("Upload data/headlines.csv to begin. A sample dataset with 126 synthetic headlines is included in the project.")
    st.stop()

try:
    raw_df = pd.read_csv(uploaded)
except Exception as exc:
    st.error(f"Could not read the CSV file: {exc}")
    st.stop()

if raw_df.empty:
    st.error("The uploaded CSV is empty. Please upload a CSV containing news headlines.")
    st.stop()

missing_cols = [col for col in REQUIRED_COLUMNS if col not in raw_df.columns]
if missing_cols:
    st.error("Missing required column(s): " + ", ".join(missing_cols))
    st.caption("Required columns: " + ", ".join(REQUIRED_COLUMNS))
    st.stop()

df = raw_df[REQUIRED_COLUMNS].copy()
for col in REQUIRED_COLUMNS:
    df[col] = df[col].fillna("").astype(str).str.strip()
df = df[df["headline"] != ""]
if df.empty:
    st.error("No usable headline text was found in the uploaded CSV.")
    st.stop()

before = len(df)
df = df.drop_duplicates(subset=["headline"], keep="first").reset_index(drop=True)
removed = before - len(df)
if df["headline_id"].duplicated().any():
    st.error("headline_id values must be unique. Please correct the CSV and upload it again.")
    st.stop()

st.success(f"Loaded {len(df)} unique headlines. Removed {removed} duplicate headline(s).")
with st.expander("Preview uploaded data", expanded=True):
    st.dataframe(df, use_container_width=True, hide_index=True)

client = get_client()
if client is None:
    st.warning("Groq API key not found. Create a .env file from .env.example and add GROQ_API_KEY, then restart Streamlit.")
    st.stop()

if st.button("✨ Categorize headlines and generate daily brief", type="primary", use_container_width=True):
    try:
        with st.spinner("Groq AI is categorizing headlines and checking clickbait..."):
            categorized = categorize_data(df, client, model.strip())
        st.session_state["categorized_data"] = categorized
        st.session_state.pop("daily_brief", None)
        st.success("Headline categorization completed.")
        with st.spinner("Generating a neutral daily brief and checking headline references..."):
            brief, rejected, words = create_brief(categorized, client, model.strip())
        st.session_state["daily_brief"] = brief
        st.session_state["rejected_brief_sentences"] = rejected
        st.session_state["brief_word_count"] = words
    except Exception as exc:
        st.error(f"AI request failed or returned invalid output: {exc}")
        st.info("Check your API key, internet connection, selected model name and Groq account limits, then try again.")

result = st.session_state.get("categorized_data")
if result is not None:
    st.divider()
    st.header("Categorization results")
    counts = result["category"].value_counts().reindex(CATEGORIES, fill_value=0)
    c1, c2, c3 = st.columns(3)
    c1.metric("Unique headlines", len(result))
    c2.metric("Categories", result["category"].nunique())
    c3.metric("Clickbait-style headlines", int(result["is_clickbait"].sum()))
    chart_df = counts.rename_axis("Category").reset_index(name="Headlines")
    st.subheader("Category counts")
    st.bar_chart(chart_df.set_index("Category"))
    chosen = st.selectbox("Filter by category", ["All"] + CATEGORIES)
    view = result if chosen == "All" else result[result["category"] == chosen]
    st.subheader(f"Headlines – {chosen}")
    st.dataframe(view[["headline_id", "published_at", "source", "headline", "category"]], use_container_width=True, hide_index=True)

    st.subheader("Clickbait-style headline review")
    clickbait = result[result["is_clickbait"] == True]
    if clickbait.empty:
        st.write("The AI did not flag any headlines as clickbait-style.")
    else:
        for _, row in clickbait.iterrows():
            with st.expander(f'{row["headline_id"]}: {row["headline"]}'):
                st.write(row["clickbait_reason"] or "The AI flagged this wording as potentially attention-seeking.")
                st.caption("This is an AI assessment, not a factual determination that the story is false.")

    st.divider()
    st.header("Daily brief")
    brief = st.session_state.get("daily_brief")
    if brief is None:
        if st.button("Generate daily brief"):
            try:
                with st.spinner("Generating brief..."):
                    brief, rejected, words = create_brief(result, client, model.strip())
                st.session_state["daily_brief"] = brief
                st.session_state["rejected_brief_sentences"] = rejected
                st.session_state["brief_word_count"] = words
                st.rerun()
            except Exception as exc:
                st.error(f"Could not generate brief: {exc}")
    else:
        for item in brief:
            st.markdown(f'- {item["text"]}  \n  <small>Sources: {", ".join(item["headline_ids"])}</small>', unsafe_allow_html=True)
        st.caption(f'{st.session_state.get("brief_word_count", 0)} words · Maximum 200 words')
        rejected = st.session_state.get("rejected_brief_sentences", [])
        if rejected:
            st.warning(f"{len(rejected)} AI-generated sentence(s) were excluded because their headline IDs were missing or invalid.")
        if not brief:
            st.warning("No verifiable brief sentences were returned. Try generating the brief again.")
    csv_bytes = result.to_csv(index=False).encode("utf-8")
    st.download_button("Download categorized headlines CSV", csv_bytes, "categorized_headlines.csv", "text/csv")
