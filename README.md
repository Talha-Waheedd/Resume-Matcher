# Resume Keyword Matcher

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![spaCy](https://img.shields.io/badge/spaCy-3.0+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Deployed](https://img.shields.io/badge/Deployed-Streamlit_Cloud-brightgreen.svg)

## 🌐 Live Demo
Try the live app: [Resume Keyword Matcher](https://resume-matcher-m8a7ljoqdcthcxvbw3cy6k.streamlit.app/)

---

## 📸 Preview

![Resume Keyword Matcher Dashboard](assets/screenshots/hero.png)

# Resume Keyword Matcher

A Streamlit web app that compares your resume against a job description, extracts skills and keywords, calculates a match percentage, and highlights missing keywords with actionable suggestions.

## Features

- **PDF resume upload** (PyMuPDF) with text cleaning
- **Skill extraction** via dictionary matching + spaCy noun chunks
- **Match scoring** — keyword overlap, TF-IDF cosine similarity, and combined weighted score (60% skills / 30% experience / 10% education)
- **Missing keyword analysis** ranked by importance
- **Plotly gauge chart** with red / yellow / green zones
- **Side-by-side comparison** with highlighted keywords
- **Suggestions panel** for skills to add or highlight
- **Session history** and JSON/TXT report export

## Tech Stack

- Python, Streamlit, spaCy, PyMuPDF, scikit-learn, Plotly

## Setup

```bash
cd Resume_Keyword_Matcher
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
streamlit run app.py
```

The `requirements.txt` includes the spaCy `en_core_web_sm` model via direct wheel URL for Streamlit Cloud compatibility.

## Usage

1. Upload a text-based PDF resume (max 5 MB) or paste resume text
2. Paste the job description
3. Click **Analyze Match**
4. Review the gauge score, matched/missing skills, comparison view, and suggestions
5. Export the report as JSON or TXT from the sidebar

Use **Load Sample Data** in the sidebar to try the app with bundled examples.

## Project Structure

```
app.py              # Streamlit entry point
src/                # Business logic (no Streamlit in core modules)
data/               # Sample resume/JD and skill dictionaries
tests/              # pytest unit tests
assets/             # Custom CSS
```

## Testing

```bash
pytest
```

## Deployment (Streamlit Cloud)

1. Push to GitHub
2. Connect repo on [share.streamlit.io](https://share.streamlit.io)
3. Main file: `app.py`
4. `requirements.txt` already includes the spaCy model wheel
5. `.streamlit/config.toml` sets `maxUploadSize = 5`

## Sample Data

- `data/sample_resume.txt` — Python developer resume
- `data/sample_job_description.txt` — Senior Python Developer role
- `data/skills/tech_skills.json` — 50+ tech skills with aliases
- `data/skills/general_skills.json` — soft skills and certifications

## Limitations

- Scanned/image PDFs are not supported (no OCR)
- Skill matching is dictionary-based; novel skill names may be missed
- TF-IDF provides semantic-ish overlap but is not a true embedding model

## License

MIT — portfolio project
