from __future__ import annotations

import re
from typing import Dict, Iterable, List, Set, Tuple

from rapidfuzz import fuzz, process

# Basic synonyms and normalization map. Extend as needed.
SKILL_SYNONYMS: Dict[str, Set[str]] = {
	"javascript": {"js", "nodejs", "node.js"},
	"python": {"py"},
	"machine learning": {"ml", "machine-learning"},
	"nlp": {"natural language processing"},
	"sql": {"postgres", "mysql", "sqlite", "mssql"},
	"react": {"reactjs", "react.js"},
	"aws": {"amazon web services"},
	"docker": {"containers"},
	"kubernetes": {"k8s"},
	"java": set(),
	"c++": {"cpp"},
	"c#": {"csharp"},
	"git": {"github", "gitlab"},
}

STOPWORDS = {"and", "or", "the", "with", "to", "in", "of", "for"}
TOKEN_SPLIT_RE = re.compile(r"[^a-z0-9#+.]+")


def normalize_token(token: str) -> str:
	t = token.strip().lower()
	t = t.replace("\u2013", "-").replace("\u2014", "-")
	return t


def tokenize(text: str) -> List[str]:
	return [normalize_token(t) for t in TOKEN_SPLIT_RE.split(text.lower()) if t]


def canonicalize(skill: str) -> str:
	s = normalize_token(skill)
	# Direct map
	for base, syns in SKILL_SYNONYMS.items():
		if s == base:
			return base
		if s in syns:
			return base
	return s


def extract_skills_from_text(text: str) -> Set[str]:
	# Simple heuristic: comma/pipe/semicolon lists and tokens; keep meaningful tokens
	tokens = [t for t in tokenize(text) if t and t not in STOPWORDS and len(t) >= 2]
	skills = set()
	for token in tokens:
		canon = canonicalize(token)
		# Keep alnum and common tech punctuation
		if re.search(r"[a-z0-9]", canon):
			skills.add(canon)
	return skills


def build_required_skills(jd_text: str) -> Set[str]:
	return extract_skills_from_text(jd_text)


def match_skills(candidate_skills: Set[str], required_skills: Set[str]) -> Tuple[Set[str], Set[str]]:
	"""Fuzzy match: consider a required skill matched if any candidate skill >= 88 ratio."""
	if not required_skills:
		return set(), set()
	matched: Set[str] = set()
	missing: Set[str] = set()
	cand_list = list(candidate_skills)
	for req in required_skills:
		best = process.extractOne(req, cand_list, scorer=fuzz.token_set_ratio)
		if best and best[1] >= 88:
			matched.add(req)
		else:
			missing.add(req)
	return matched, missing


def skill_match_percentage(candidate_skills: Set[str], required_skills: Set[str]) -> float:
	if not required_skills:
		return 1.0
	matched, _ = match_skills(candidate_skills, required_skills)
	return round(len(matched) / max(1, len(required_skills)), 4)