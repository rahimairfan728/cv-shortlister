# CV Shortlister

A Python tool to parse multiple CVs (PDF/DOCX), match them against a Job Description (JD), and rank candidates fairly with skills-first scoring. Optional Streamlit UI is included.

## Features
- Parse PDFs and DOCX with `pdfplumber`, `PyPDF2` (fallback), and `python-docx`.
- Extract key sections: Skills, Experience, Education, Projects, Certifications.
- Handle missing timelines: prioritize Skills/Projects/Certifications; if dates exist, estimate years of experience.
- Skill normalization and synonym mapping (e.g., JS → JavaScript) with fuzzy matching via RapidFuzz.
- Adjustable scoring weights: Skills (default 60%), Experience (20%), Education/Certifications (15%), Projects (5%).
- Bias reduction: ignore name/gender/photo in scoring; candidate name defaults to filename.
- Output ranked shortlist to CSV/Excel; print top 5 with reasons.
- Optional Streamlit UI.

## Project Structure
```
/cvs        # put candidate CV files here (PDF/DOCX)
/jd         # put a JD text file here (e.g., jd.txt)
/src        # core modules
/output     # generated shortlist files (CSV/XLSX)
main.py     # CLI entrypoint
streamlit_app.py # optional UI
```

## Setup
1. Create and activate a virtual environment (recommended).
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. (Optional) Install spaCy English model for better NLP:
```bash
python -m spacy download en_core_web_sm
```
The app works without the model using regex heuristics, but NLP improves accuracy.

## Usage (CLI)
Basic:
```bash
python main.py --cvs ./cvs --jd ./jd/jd.txt
```
Adjust weights (must sum to 1.0):
```bash
python main.py --cvs ./cvs --jd ./jd/jd.txt \
  --w_skills 0.6 --w_exp 0.2 --w_edu 0.15 --w_proj 0.05
```
Output files are saved to `./output/shortlist.csv` and `./output/shortlist.xlsx`.

## Usage (Streamlit UI)
```bash
streamlit run streamlit_app.py
```
Upload CVs and a JD, tweak weights, and view ranked results interactively.

## Notes
- For PDFs with complex layouts, `pdfplumber` generally extracts better than `PyPDF2`. The tool falls back if one fails.
- Experience years are estimated from detected years and ranges in the Experience section; if not present, the scoring de-emphasizes experience.
- Names are taken from filenames to avoid bias during scoring.

## License
MIT