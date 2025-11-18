import os, io, json, yaml, streamlit as st
from utils.parsing import extract_pdf_text
from utils.prompts import load_prompt, render_prompt
from utils.render import render_template
from utils.ssa_rules import SSR_96_9P_KEYPOINTS, SSR_85_15_KEYPOINTS, SSR_96_8P_KEYPOINTS
from jinja2 import Template
from openai import OpenAI

st.set_page_config(page_title="McMahan Legal AI – MVP", layout="wide")

st.title("McMahan Legal AI – MVP")
st.caption("Local SSD/SSI drafting assistant – tailored to your workflow")

# Load config
cfg_path = "config.yaml" if os.path.exists("config.yaml") else "config.example.yaml"
with open(cfg_path, "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
MODEL = cfg.get("model", "gpt-4o-mini")
TEMPERATURE = float(cfg.get("temperature", 0.2))
MAX_OUT = int(cfg.get("max_output_tokens", 2200))

# OpenAI
api_key = os.getenv("OPENAI_API_KEY", "")
if not api_key:
    st.warning("Set OPENAI_API_KEY env var before running.")
client = OpenAI(api_key=api_key)

# Session state
if "case" not in st.session_state:
    st.session_state.case = {"claimant": "", "AOD": "", "court": "", "judge": ""}
if "exhibits" not in st.session_state:
    st.session_state.exhibits = {}  # {label: {"name":..., "pages": "...", "text": "..."}}
if "summaries" not in st.session_state:
    st.session_state.summaries = {}
if "ve" not in st.session_state:
    st.session_state.ve = {}
if "brief" not in st.session_state:
    st.session_state.brief = {}

with st.sidebar:
    st.header("Case Profile")
    st.session_state.case["claimant"] = st.text_input("Claimant", st.session_state.case["claimant"])
    st.session_state.case["AOD"] = st.text_input("Alleged Onset Date", st.session_state.case["AOD"])
    st.session_state.case["court"] = st.text_input("Court", st.session_state.case["court"])
    st.session_state.case["judge"] = st.text_input("Judge", st.session_state.case["judge"])
    st.markdown("---")
    st.subheader("SSA Rules Quick Notes")
    st.write("* SSR 96-9p:")
    for k in SSR_96_9P_KEYPOINTS:
        st.write(f"  - {k}")
    st.write("* SSR 85-15:")
    for k in SSR_85_15_KEYPOINTS:
        st.write(f"  - {k}")
    st.write("* SSR 96-8p:")
    for k in SSR_96_8P_KEYPOINTS:
        st.write(f"  - {k}")

tabs = st.tabs(["Exhibits", "Summaries", "VE Tools", "Brief Builder", "Export"])

# Exhibits
with tabs[0]:
    st.subheader("Upload Exhibits (PDF)")
    up = st.file_uploader("Upload PDF(s)", type=["pdf"], accept_multiple_files=True)
    if up:
        for f in up:
            label = st.text_input(f"Exhibit label for {f.name} (e.g., 1F, 7F, 3A):", key=f"lab_{f.name}")
            pages = st.text_input(f"SSA pagination for {f.name} (e.g., pp. 3–7):", key=f"pag_{f.name}")
            if label:
                path = os.path.join("uploads", f.name)
                os.makedirs("uploads", exist_ok=True)
                with open(path, "wb") as w:
                    w.write(f.read())
                text = extract_pdf_text(path, max_chars=12000)
                st.session_state.exhibits[label] = {"name": f.name, "pages": pages, "text": text}
                st.success(f"Loaded {f.name} as {label}")

    if st.session_state.exhibits:
        st.write("**Loaded exhibits:**", ", ".join(sorted(st.session_state.exhibits.keys())))
        ex_to_preview = st.selectbox("Preview exhibit text", ["(none)"] + sorted(st.session_state.exhibits.keys()))
        if ex_to_preview != "(none)":
            st.text_area("Preview (first pages)", st.session_state.exhibits[ex_to_preview]["text"], height=200)

# Summaries
with tabs[1]:
    st.subheader("Generate Per‑Exhibit Summaries")
    if not st.session_state.exhibits:
        st.info("Upload exhibits first.")
    else:
        label = st.selectbox("Select exhibit", sorted(st.session_state.exhibits.keys()))
        pagination = st.text_input("SSA pagination for this summary", st.session_state.exhibits[label]["pages"])
        if st.button("Generate Summary"):
            sys_user_prompt = load_prompt("prompts/exhibits.yaml")
            rendered = render_prompt(sys_user_prompt,
                                     case_profile=st.session_state.case,
                                     exhibit_label=label,
                                     pagination=pagination,
                                     extracted_text=st.session_state.exhibits[label]["text"][:9000])
            # Call OpenAI
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role":"system","content": rendered.split('user: |')[0].replace("system: |","").strip()},
                    {"role":"user","content": rendered.split('user: |')[1].strip()},
                ],
                temperature=TEMPERATURE,
                max_tokens=MAX_OUT
            )
            out = resp.choices[0].message.content
            st.session_state.summaries[label] = out
        if label in st.session_state.summaries:
            st.text_area("Editable summary", st.session_state.summaries[label], height=260, key=f"sum_{label}")
            if st.button("Save Summary"):
                st.success("Summary saved in session.")

# VE Tools
with tabs[2]:
    st.subheader("Vocational Expert Tools")
    treating_exhibit = st.text_input("Treating-source exhibit (e.g., 20F)", value="20F")
    mental_limits = st.text_area("Documented mental limits (from your record)", value="Moderate CPP limits; reduced stress tolerance; periodic attendance issues.")
    baseline_level = st.selectbox("DDS Baseline Level", ["Sedentary", "Light"])
    if st.button("Generate VE Set"):
        sys_user_prompt = load_prompt("prompts/ve.yaml")
        rendered = render_prompt(sys_user_prompt,
                                 case_profile=st.session_state.case,
                                 treating_exhibit=treating_exhibit,
                                 mental_limits=mental_limits)
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role":"system","content": rendered.split('user: |')[0].replace("system: |","").strip()},
                {"role":"user","content": rendered.split('user: |')[1].strip() + f"\\nBaseline={baseline_level}"},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_OUT
        )
        st.session_state.ve["outline"] = resp.choices[0].message.content
    if "outline" in st.session_state.ve:
        st.text_area("VE Q/A", st.session_state.ve["outline"], height=320)

# Brief Builder
with tabs[3]:
    st.subheader("Brief Builder")
    facts = st.text_area("Key facts (paste from your medical summary/brief)")
    exhibit_anchors = st.text_input("Exhibit anchors (e.g., 'Ex. 20F/p.3; Ex. 7F/p.6')")
    sections = st.multiselect("Sections", ["Opening","Erosion (SSR 96-9p/85-15)","VE Section","Closing"],
                              default=["Opening","Erosion (SSR 96-9p/85-15)","VE Section","Closing"])
    if st.button("Draft Sections"):
        sys_user_prompt = load_prompt("prompts/briefs.yaml")
        rendered = render_prompt(sys_user_prompt,
                                 case_profile=st.session_state.case,
                                 facts=facts,
                                 exhibit_anchors=exhibit_anchors,
                                 sections=sections)
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role":"system","content": rendered.split('user: |')[0].replace("system: |","").strip()},
                {"role":"user","content": rendered.split('user: |')[1].strip()},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_OUT
        )
        text = resp.choices[0].message.content
        st.session_state.brief["sections"] = text
    if "sections" in st.session_state.brief:
        st.text_area("Draft (editable)", st.session_state.brief["sections"], height=320)

# Export
with tabs[4]:
    st.subheader("Export Markdown")
    opening = st.text_area("Opening (optional)")
    erosion = st.text_area("Erosion section (optional)")
    ve_sec = st.text_area("VE section (optional)")
    closing = st.text_area("Closing (optional)")
    if st.button("Render Outline File"):
        outline = open("templates/brief_outline.md.j2","r",encoding="utf-8").read()
        rendered = render_template(outline, opening=opening, erosion_section=erosion, ve_section=ve_sec, closing=closing)
        st.download_button("Download brief_outline.md", rendered, file_name="brief_outline.md", mime="text/markdown")
