import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
RANGE_RE = re.compile(r"\b((19|20)\d{2})\s*[-–—]\s*((19|20)\d{2}|present|current)\b", re.I)

SECTION_HEADERS = {
	"skills": ["skills", "technical skills", "key skills", "technologies"],
	"experience": ["experience", "work experience", "employment", "professional experience"],
	"education": ["education", "academic", "qualifications"],
	"projects": ["projects", "academic projects", "personal projects"],
	"certifications": ["certifications", "certification", "licenses", "courses"],
}

HEADER_RE = re.compile(r"^(?:\s*)([A-Za-z][A-Za-z\s/&+.-]{2,}):?\s*$")


@dataclass
class ParsedSections:
	full_text: str
	skills_block: str
	experience_block: str
	education_block: str
	projects_block: str
	certs_block: str


def split_sections(text: str) -> ParsedSections:
	lines = [l.strip() for l in text.splitlines() if l.strip()]
	blocks: Dict[str, List[str]] = {k: [] for k in SECTION_HEADERS.keys()}
	current_key = None
	for line in lines:
		m = HEADER_RE.match(line.lower())
		if m:
			header = m.group(1).strip().lower()
			matched = None
			for key, variants in SECTION_HEADERS.items():
				if any(header.startswith(v) for v in variants):
					matched = key
					break
			current_key = matched
			continue
		if current_key:
			blocks[current_key].append(line)
	return ParsedSections(
		full_text=text,
		skills_block="\n".join(blocks["skills"]),
		experience_block="\n".join(blocks["experience"]),
		education_block="\n".join(blocks["education"]),
		projects_block="\n".join(blocks["projects"]),
		certs_block="\n".join(blocks["certifications"]),
	)


def estimate_years_of_experience(experience_text: str) -> float:
	"""Estimate total years using ranges and standalone years. Conservative approach."""
	if not experience_text:
		return 0.0
	years = 0.0
	# Sum ranges
	for rng in RANGE_RE.findall(experience_text):
		start = int(rng[0])
		end_str = rng[2].lower()
		if end_str in {"present", "current"}:
			from datetime import datetime
			end = datetime.now().year
		else:
			end = int(end_str)
		if end >= start:
			years += (end - start)
	# Fallback: count distinct years and assume minimal 0.5 year per adjacent pair
	all_years = sorted({int(y) for y in YEAR_RE.findall(experience_text)})
	if len(all_years) >= 2:
		years = max(years, (max(all_years) - min(all_years)) * 0.5)
	return float(round(years, 2))