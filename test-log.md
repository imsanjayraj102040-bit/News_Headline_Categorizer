# Test Log — AI-57 News Headline Categorizer

Record the actual result after running each test. The status is intentionally marked NOT RUN until you execute it.

| No. | Test input / scenario | Expected result | Actual result | Status |
|---:|---|---|---|---|
| 1 | Upload `data/headlines.csv` | CSV loads and preview is shown |  | NOT RUN |
| 2 | Upload an empty CSV with required headers | Clear empty-file message |  | NOT RUN |
| 3 | Upload CSV missing `snippet` | Missing-column error identifies `snippet` |  | NOT RUN |
| 4 | Upload two identical headline texts | Duplicate is removed and count is shown |  | NOT RUN |
| 5 | Upload CSV with a blank headline row | Blank headline row is excluded |  | NOT RUN |
| 6 | Categorize ordinary political headline | One allowed category and ID returned |  | NOT RUN |
| 7 | Categorize a sports headline | Sports category is available |  | NOT RUN |
| 8 | Review a sensational / curiosity-driven headline | Clickbait assessment and reason are displayed |  | NOT RUN |
| 9 | Generate daily brief | Brief is at most 200 words and each sentence has valid source IDs |  | NOT RUN |
| 10 | Run with missing or invalid Groq API key | Clear configuration/API error; app does not crash |  | NOT RUN |

## Required edge-case checks

- Same event described differently in two headlines: check whether the brief avoids treating them as unrelated events or inventing details.
- Satire headline: check whether the classifier avoids presenting satire as verified fact; document any limitation.
- Invalid AI output or unknown headline ID: verify that the app reports the issue or excludes the invalid sentence.

## Prompt improvement experiment

**Original prompt:** See `prompts/daily_brief.txt`.

**One prompt change made:** Record the single change here.

**Re-test result:** Record actual before/after observations. State honestly whether the change helped.

## Responsible AI review

- [ ] Brief contains no claims absent from supplied headlines/snippets.
- [ ] Wording is neutral and avoids political opinion.
- [ ] Every brief sentence has valid supporting headline IDs.
- [ ] Clickbait labels are treated as model assessments, not proof that a story is false.
- [ ] No personal or confidential data was uploaded.
