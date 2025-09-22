import argparse
import os
from typing import Optional

import pandas as pd

from src.orchestrator import process_folder
from src.scoring import ScoreWeights


def read_jd_text(jd_path: str) -> str:
	if os.path.isdir(jd_path):
		# take first .txt file
		for f in os.listdir(jd_path):
			if f.lower().endswith(".txt"):
				with open(os.path.join(jd_path, f), "r", encoding="utf-8", errors="ignore") as fh:
					return fh.read()
		raise FileNotFoundError("No .txt found in jd directory")
	else:
		with open(jd_path, "r", encoding="utf-8", errors="ignore") as fh:
			return fh.read()


def ensure_dirs():
	for d in ["output", "cvs", "jd"]:
		os.makedirs(d, exist_ok=True)


def save_outputs(df: pd.DataFrame):
	os.makedirs("output", exist_ok=True)
	csv_path = os.path.join("output", "shortlist.csv")
	xlsx_path = os.path.join("output", "shortlist.xlsx")
	df.to_csv(csv_path, index=False)
	try:
		# requires openpyxl
		df.to_excel(xlsx_path, index=False)
	except Exception:
		pass
	print(f"Saved: {csv_path}")
	print(f"Saved: {xlsx_path}")


def print_top5(df: pd.DataFrame):
	print("\nTop 5 Matches:")
	for _, row in df.head(5).iterrows():
		why = []
		if row.get("Skill Match %", 0) >= 70:
			why.append("strong skill alignment")
		if row.get("Experience Score", 0) >= 0.5:
			why.append("solid experience")
		if row.get("Education Score", 0) >= 0.7:
			why.append("good education/certifications")
		if row.get("Project Score", 0) >= 0.6:
			why.append("notable projects")
		print(f"- {row['Candidate Name']} | Total {row['Total Score']:.2f} | Reasons: {', '.join(why) if why else 'high overall score'}")


def main():
	parser = argparse.ArgumentParser(description="CV Shortlister")
	parser.add_argument("--cvs", required=True, help="Path to folder containing CVs (PDF/DOCX)")
	parser.add_argument("--jd", required=True, help="Path to JD text file or folder with .txt")
	parser.add_argument("--w_skills", type=float, default=0.60)
	parser.add_argument("--w_exp", type=float, default=0.20)
	parser.add_argument("--w_edu", type=float, default=0.15)
	parser.add_argument("--w_proj", type=float, default=0.05)
	args = parser.parse_args()

	ensure_dirs()
	jd_text = read_jd_text(args.jd)
	weights = ScoreWeights(args.w_skills, args.w_exp, args.w_edu, args.w_proj)
	df = process_folder(args.cvs, jd_text, weights)
	if df.empty:
		print("No valid CVs found or parsing failed.")
		return
	save_outputs(df)
	print_top5(df)


if __name__ == "__main__":
	main()