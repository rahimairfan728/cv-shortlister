from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

import pandas as pd

from .extract import read_any
from .sections import ParsedSections, estimate_years_of_experience, split_sections
from .skills import build_required_skills, extract_skills_from_text, match_skills, skill_match_percentage
from .scoring import ScoreWeights, compute_component_scores, total_score


NAME_SCRUB_RE = re.compile(r"\b(mr\.|mrs\.|ms\.|dr\.|sir|madam)\b", re.I)


@dataclass
class CandidateResult:
	candidate_name: str
	skill_match_pct: float
	experience_score: float
	education_score: float
	project_score: float
	total_score: float
	matched_skills: List[str]
	missing_skills: List[str]


def infer_candidate_name_from_filename(file_path: str) -> str:
	name = os.path.basename(file_path)
	name = os.path.splitext(name)[0]
	name = NAME_SCRUB_RE.sub("", name)
	name = re.sub(r"[_-]+", " ", name).strip()
	return name or "Candidate"


def parse_boolean_signals(education_block: str, certs_block: str) -> Tuple[bool, int]:
	edu_has_degree = bool(re.search(r"\b(bachelor|master|b\.?tech|m\.?tech|bsc|msc|phd|degree)\b", education_block, re.I))
	cert_count = len(re.findall(r"\b(certified|certificate|certification)\b", certs_block, re.I))
	return edu_has_degree, cert_count


def estimate_project_count(projects_block: str) -> int:
	if not projects_block:
		return 0
	bullets = re.findall(r"^[-*•]", projects_block, re.M)
	if bullets:
		return len(bullets)
	# fallback: count occurrences of 'project'
	return max(0, len(re.findall(r"\bproject\b", projects_block, re.I)))


def process_single_cv(file_path: str, jd_text: str, weights: ScoreWeights) -> CandidateResult | None:
	text = read_any(file_path)
	if not text:
		return None
	sections: ParsedSections = split_sections(text)
	candidate_skills = extract_skills_from_text(sections.skills_block or sections.full_text)
	required_skills = build_required_skills(jd_text)
	match_pct = skill_match_percentage(candidate_skills, required_skills)
	matched, missing = match_skills(candidate_skills, required_skills)
	years = estimate_years_of_experience(sections.experience_block)
	edu_has_degree, cert_count = parse_boolean_signals(sections.education_block, sections.certs_block)
	project_count = estimate_project_count(sections.projects_block)
	components = compute_component_scores(
		candidate_skills_match_pct=match_pct,
		years_experience=years,
		edu_has_degree=edu_has_degree,
		cert_count=cert_count,
		project_count=project_count,
	)
	total = total_score(components, weights)
	return CandidateResult(
		candidate_name=infer_candidate_name_from_filename(file_path),
		skill_match_pct=components["skills"],
		experience_score=components["experience"],
		education_score=components["education"],
		project_score=components["projects"],
		total_score=total,
		matched_skills=sorted(matched),
		missing_skills=sorted(missing),
	)


def process_folder(cvs_dir: str, jd_text: str, weights: ScoreWeights) -> pd.DataFrame:
	rows: List[Dict] = []
	for root, _, files in os.walk(cvs_dir):
		for f in files:
			if os.path.splitext(f)[1].lower() not in {".pdf", ".docx"}:
				continue
			path = os.path.join(root, f)
			result = process_single_cv(path, jd_text, weights)
			if not result:
				continue
			rows.append({
				"Candidate Name": result.candidate_name,
				"Skill Match %": round(result.skill_match_pct * 100, 2),
				"Experience Score": result.experience_score,
				"Education Score": result.education_score,
				"Project Score": result.project_score,
				"Total Score": result.total_score,
				"Key Matched Skills": ", ".join(result.matched_skills),
				"Missing Skills": ", ".join(result.missing_skills),
			})
	if not rows:
		return pd.DataFrame(columns=[
			"Candidate Name", "Skill Match %", "Experience Score", "Education Score", "Project Score", "Total Score", "Key Matched Skills", "Missing Skills"
		])
	df = pd.DataFrame(rows)
	df = df.sort_values(by=["Total Score", "Skill Match %"], ascending=[False, False], ignore_index=True)
	return df