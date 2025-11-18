# McMahan Legal AI – MVP

A local prototype tailored to **SSD/SSI** workflow. Runs on your machine with your **OpenAI API key**.

## What it does
- Upload **PDFs** (DDS decisions, medical exhibits, ALJ decisions) and tag them by **Exhibit** (1F, 2F, 3A, etc.).
- Generate **medical exhibit summaries** with SSA-style citations (you enter the page spans so citations match SSA pagination).
- Draft **VE hypotheticals**, **opening/closing arguments**, and a **brief outline** using your preferred structure.
- Export clean **.md** text you can paste into Word (or extend to DOCX later).

> Designed around your preferences (SSR 96-9p, 96-8p, 85-15; Sixth Circuit cases; explicit exhibit/page cites).

## Quick start
1. Install Python 3.10+
2. In a terminal:
   ```bash
   pip install -r requirements.txt
   # set your OpenAI key (Windows PowerShell example)
   setx OPENAI_API_KEY "sk-..."
   # or macOS/Linux:
   export OPENAI_API_KEY="sk-..."
   streamlit run streamlit_app.py
   ```

## Basic workflow
1) **Case Profile** → fill claimant, AOD, court, judge.
2) **Exhibits** → upload PDFs, assign labels (e.g., 1F, 2F). You can type page spans to preserve SSA pagination (e.g., 1F/pp.3–7).
3) **Summaries** → select an exhibit → generate/edit a one‑page summary with citations.
4) **VE Tools** → generate DDS baseline hypo, treating‑source hypo (e.g., 20F), mental‑only hypo, combined hypo.
5) **Brief Builder** → assemble Opening, Erosion of Sedentary Base (SSR 96‑9p/85‑15), VE section, Closing.
6) **Export** → download Markdown for Word.

## Customize
- Prompts in `prompts/*.yaml`
- Templates in `templates/*`

## Roadmap
- OneDrive/Google Drive connectors
- Word `.docx` rendering via `python-docx`
- Auto-exhibit pagination detection
