# AI-57: News Headline Categorizer & Daily Brief

A Streamlit mini-project using the Groq API and Pandas. It uploads a CSV, validates required fields, removes duplicate headlines, categorizes headlines into seven categories, flags clickbait-style wording, and generates a neutral brief with headline-ID references.

## Features

- CSV upload and preview
- Required-column and empty-file validation
- Duplicate headline removal with Pandas
- Groq AI categorization: Politics, Business, Tech, Sports, Science, Entertainment, Other
- Clickbait-style headline assessment with explanation
- Pandas category counts and filtered headline table
- Neutral daily brief limited to 200 words
- Each brief sentence includes headline IDs; unknown or missing IDs are rejected
- Download categorized CSV

## Project structure

```text
News_Headline_Categorizer/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── test-log.md
├── data/
│   └── headlines.csv
└── prompts/
    ├── categorize.txt
    ├── daily_brief.txt
    └── clickbait.txt
```

## Requirements

- Python 3.10 or newer (Python 3.12 recommended)
- Internet connection
- Groq account and API key
- VS Code (recommended)

## Run on Windows

Open Command Prompt or the VS Code terminal inside this project folder.

1. Create a virtual environment:

```cmd
py -3.12 -m venv venv
```

2. Activate it:

```cmd
venv\Scripts\activate
```

3. Install dependencies:

```cmd
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

4. Copy `.env.example` to a new file named `.env`.

5. Open `.env` and replace the placeholder with your Groq API key:

```text
GROQ_API_KEY=your_actual_key
GROQ_MODEL=llama-3.3-70b-versatile
```

Keep `.env private. Never upload it to GitHub. If the model is unavailable in your Groq account, replace `GROQ_MODEL` with a currently supported chat model shown in your Groq Console.

6. Start the application:

```cmd
python -m streamlit run app.py
```

The local app normally opens at `http://localhost:8501`.

## Use the app

1. Upload `data/headlines.csv`.
2. Review the preview and duplicate-removal message.
3. Click **Categorize headlines and generate daily brief**.
4. Review category counts, filter headlines, and inspect clickbait explanations.
5. Review the daily brief and its source IDs.
6. Download the categorized CSV if required.

## Streamlit Community Cloud deployment

1. Push this project to a GitHub repository.
2. Open Streamlit Community Cloud and create a new app from the repository.
3. Select `app.py` as the main file.
4. In the app's Secrets settings, add:

```toml
GROQ_API_KEY = "your_actual_key"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

5. Deploy. Do not commit `.env` or secrets to GitHub.

## Dataset

`data/headlines.csv` contains 126 synthetic sample records (18 per category theme). It is intended for project demonstration and testing, not as a real-time news feed.

Columns: `headline_id`, `published_at`, `source`, `headline`, `snippet`.

## AI workflow

- Pandas validates the file, removes duplicates and computes all counts and filters.
- Groq receives only the fields needed for each task, in batches for categorization.
- The categorization prompt requires one allowed category and a clickbait assessment per headline.
- The daily-brief prompt requires neutral sentences and supporting headline IDs.
- The app checks that each brief sentence cites IDs present in the uploaded dataset and removes sentences with invalid references.
- The brief is capped at 200 words.

## Responsible AI and limitations

- AI classifications and clickbait flags can be wrong; review them.
- A valid headline ID proves that a source row exists, but does not prove that the generated sentence is fully supported by that row. Human review is still required.
- The app asks the model to use only supplied text and uses neutral wording, but this cannot guarantee perfect factual grounding or absence of bias.
- Do not upload confidential or personal data.
- API usage may be subject to Groq account limits and model availability.

## Testing

Run the checks in `test-log.md`, record actual PASS/FAIL outcomes, and include screenshots or notes if your instructor requests them. Do not mark a test as passed until you have run it.
