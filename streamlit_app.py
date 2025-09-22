import io
import os
import tempfile
from collections import Counter

import pandas as pd
import streamlit as st

from src.orchestrator import process_folder
from src.scoring import ScoreWeights

st.set_page_config(page_title="CV Shortlister", layout="wide")
st.title("CV Shortlister")

st.markdown(
	"Use this tool to upload CVs and a Job Description (JD). We'll extract skills and experience, score candidates, and show a ranked shortlist."
)

with st.expander("How scoring works (click to expand)"):
	st.markdown(
		"""
		- Skills match is the most important by default. We normalize synonyms (e.g., JS → JavaScript) and use fuzzy matching.
		- If dates are present, we estimate years of experience and add weight. If not, we fairly reweight towards skills and education.
		- Education looks for degree keywords; Certifications count adds a small boost; Projects reflect practical work.
		"""
	)

st.sidebar.header("Scoring Mode")
simple_mode = st.sidebar.checkbox("Simple mode (recommended)", value=True, help="Use easy presets instead of manual weight sliders.")

if simple_mode:
	preset = st.sidebar.radio(
		"Preset",
		["Skills-first (default)", "Balanced", "Experience-leaning"],
		index=0,
		help="Choose how much to prioritize skills vs experience.",
	)
	if preset == "Skills-first (default)":
		weights = ScoreWeights(0.70, 0.10, 0.15, 0.05)
	elif preset == "Balanced":
		weights = ScoreWeights(0.55, 0.20, 0.20, 0.05)
	else:
		weights = ScoreWeights(0.45, 0.35, 0.15, 0.05)
else:
	st.sidebar.caption("Advanced: fine-tune weight sliders (must sum ~1; we'll normalize).")
	w_skills = st.sidebar.slider("Skills", 0.0, 1.0, 0.60, 0.05, help="Importance of skill match.")
	w_exp = st.sidebar.slider("Experience", 0.0, 1.0, 0.20, 0.05, help="Importance of relevant experience.")
	w_edu = st.sidebar.slider("Education/Certs", 0.0, 1.0, 0.15, 0.05, help="Importance of degrees/certifications.")
	w_proj = st.sidebar.slider("Projects", 0.0, 1.0, 0.05, 0.05, help="Importance of project work.")
	weights = ScoreWeights(w_skills, w_exp, w_edu, w_proj)

st.markdown("### Step 1: Paste Job Description (JD)")
jd_text = st.text_area("Paste the JD here", height=180, placeholder="Paste or type JD here...", help="We will extract required skills from the JD text.")

st.markdown("### Step 2: Upload CVs (PDF/DOCX)")
uploaded = st.file_uploader("Upload one or more CVs", type=["pdf", "docx"], accept_multiple_files=True, help="We support .pdf and .docx files.")

st.markdown("### Step 3: Process and Review Results")
process_clicked = st.button("Process CVs", type="primary")

if process_clicked:
	if not jd_text.strip():
		st.error("Please provide a JD to continue.")
		st.stop()
	if not uploaded:
		st.error("Please upload at least one CV file to continue.")
		st.stop()

	with st.spinner("Extracting, matching, and scoring candidates..."):
		with tempfile.TemporaryDirectory() as tmpdir:
			cvs_dir = os.path.join(tmpdir, "cvs")
			os.makedirs(cvs_dir, exist_ok=True)
			for up in uploaded:
				path = os.path.join(cvs_dir, up.name)
				with open(path, "wb") as f:
					f.write(up.read())
			df = process_folder(cvs_dir, jd_text, weights)

	if df.empty:
		st.warning("No valid CVs parsed. Please check your files.")
		st.stop()

	st.success("Processing complete. Review the ranked shortlist below.")

	# Summary cards
	col1, col2, col3 = st.columns(3)
	with col1:
		st.metric("Candidates processed", len(df))
	with col2:
		avg_skill = float(df["Skill Match %"].mean()) if "Skill Match %" in df else 0.0
		st.metric("Average skill match %", f"{avg_skill:.1f}%")
	with col3:
		top_missing = []
		if "Missing Skills" in df:
			miss_all = []
			for s in df["Missing Skills"].tolist():
				if isinstance(s, str) and s.strip():
					miss_all.extend([x.strip() for x in s.split(",") if x.strip()])
			if miss_all:
				mc = Counter(miss_all)
				skill, cnt = mc.most_common(1)[0]
				top_missing = [skill, cnt]
		st.metric("Top missing skill", top_missing[0] if top_missing else "—")

	st.subheader("Ranked Shortlist")
	st.caption("Higher total score = better overall fit. Skill Match % is the biggest factor by default.")
	st.dataframe(df, use_container_width=True)

	st.markdown("### Candidate Explanations")
	for _, row in df.iterrows():
		with st.expander(f"{row['Candidate Name']} — Total {row['Total Score']:.2f}"):
			st.write(
				f"Skill Match: {row['Skill Match %']}% | Experience Score: {row['Experience Score']:.2f} | "
				f"Education Score: {row['Education Score']:.2f} | Project Score: {row['Project Score']:.2f}"
			)
			reasons = []
			if row.get("Skill Match %", 0) >= 70:
				reasons.append("Strong skill alignment with JD")
			if row.get("Experience Score", 0) >= 0.5:
				reasons.append("Solid years of experience detected")
			if row.get("Education Score", 0) >= 0.7:
				reasons.append("Good education/certifications")
			if row.get("Project Score", 0) >= 0.6:
				reasons.append("Notable project work")
			if not reasons:
				reasons.append("Overall score from combined factors")
			st.markdown("- " + "\n- ".join(reasons))
			st.markdown("**Matched skills**:")
			st.write(row.get("Key Matched Skills", ""))
			st.markdown("**Missing skills from JD**:")
			st.write(row.get("Missing Skills", ""))