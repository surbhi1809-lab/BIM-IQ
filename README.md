# BIM IQ | Phase I starter kit

AI-assisted educational starter, not a completed independent fellowship submission. Review and adapt the code, author or revise the sample clauses yourself, and acknowledge assistance according to fellowship rules. All standards and comments are fictional, not regulatory or actual firm requirements.

## Windows setup
1. Install Python 3.11 or 3.12 from python.org (select Add Python to PATH). Install VS Code if desired.
2. Extract the ZIP. Open the BIM_IQ_Phase_I folder in VS Code and open Terminal > New Terminal.
3. Run these commands one at a time:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe search.py
.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS use `python3 -m venv .venv`, then `.venv/bin/python` instead of `.venv\Scripts\python.exe`. Open the local URL printed in the terminal (normally http://localhost:8501). Stop with Ctrl+C. No API key required.

## Demonstrate
- Select the first example. Check DOC-001, R01, page 3, clause 3.2 against the PDF itself.
- Select the second example. The app should show No usable source and related excerpts, not invent a retained-door rule. Manually inspect all three PDFs before recording a suspected gap.
- Open Source register and Review comments. Download the CSVs if required.
- Capture screenshots of your actual run. Record your Python and package versions (`python -m pip freeze` using the environment interpreter).

## Understand and adapt
`generate_samples.py` creates the synthetic PDFs and CSVs. Running it overwrites them. `search.py` extracts numbered clauses page by page, filters active sources and ranks keyword coverage. `app.py` displays the results. The strict keyword rule can miss paraphrases or accept misleading matches; it does not understand meaning or prove a gap. Multiple full matches require review, not automatic conflict resolution. Only the fixed demonstration scope is supported; no live upload, authentication, semantic retrieval or reviewer database yet.

Try changing one clause and rerunning the search. Add your own questions, including paraphrases and unrelated questions. Record failures. Keep evaluation questions separate from tuning examples. Do not add confidential documents without permission. The sample register records scope and permissions at document level; exact page is captured at extraction.

## Verification status
The two scripted demo checks passed in the preparation environment. Streamlit was not installed there, so the browser UI has not been run-tested. The demo checks are not a held-out evaluation or evidence of 85% accuracy. Complete local testing before submitting.
