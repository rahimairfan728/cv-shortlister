from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Set


@dataclass
class ScoreWeights:
	w_skills: float = 0.60
	w_experience: float = 0.20
	w_education: float = 0.15
	w_projects: float = 0.05

	def normalized(self) -> "ScoreWeights":
		total = self.w_skills + self.w_experience + self.w_education + self.w_projects
		if total <= 0:
			return ScoreWeights(1.0, 0.0, 0.0, 0.0)
		return ScoreWeights(
			self.w_skills / total,
			self.w_experience / total,
			self.w_education / total,
			self.w_projects / total,
		)


def compute_component_scores(
	*,
	candidate_skills_match_pct: float,
	years_experience: float,
	edu_has_degree: bool,
	cert_count: int,
	project_count: int,
) -> Dict[str, float]:
	# Skills: already a percentage 0..1
	skills_score = max(0.0, min(1.0, candidate_skills_match_pct))
	# Experience: logistic-ish scaling; cap at 12 years for full score
	exp_score = max(0.0, min(1.0, years_experience / 12.0))
	# Education/Certifications: degree yields base 0.6; each cert adds up to 0.4 capped
	edu_score = 0.6 if edu_has_degree else 0.3
	edu_score += min(0.4, cert_count * 0.1)
	edu_score = max(0.0, min(1.0, edu_score))
	# Projects: diminishing returns
	proj_score = max(0.0, min(1.0, 0.5 + min(0.5, project_count * 0.15))) if project_count else 0.3
	return {
		"skills": round(skills_score, 4),
		"experience": round(exp_score, 4),
		"education": round(edu_score, 4),
		"projects": round(proj_score, 4),
	}


def total_score(components: Dict[str, float], weights: ScoreWeights) -> float:
	w = weights.normalized()
	# If no experience years, reduce experience influence and renormalize to preserve fairness
	if components.get("experience", 0.0) == 0.0:
		w = ScoreWeights(w.w_skills + w.w_experience * 0.7, 0.0, w.w_education + w.w_experience * 0.2, w.w_projects + w.w_experience * 0.1).normalized()
	return round(
		components["skills"] * w.w_skills
		+ components["experience"] * w.w_experience
		+ components["education"] * w.w_education
		+ components["projects"] * w.w_projects,
		4,
	)