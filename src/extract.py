import io
import os
from typing import Optional

import pdfplumber
from PyPDF2 import PdfReader
from docx import Document


def read_pdf(file_path: str) -> str:
	"""Extract text from a PDF using pdfplumber, falling back to PyPDF2 if needed."""
	text_chunks = []
	try:
		with pdfplumber.open(file_path) as pdf:
			for page in pdf.pages:
				try:
					text = page.extract_text(x_tolerance=1, y_tolerance=1) or ""
					if text:
						text_chunks.append(text)
				except Exception:
					continue
		if text_chunks:
			return "\n".join(text_chunks)
	except Exception:
		pass
	# Fallback to PyPDF2
	try:
		reader = PdfReader(file_path)
		for page in reader.pages:
			text_chunks.append(page.extract_text() or "")
		return "\n".join(text_chunks)
	except Exception:
		return ""


def read_docx(file_path: str) -> str:
	"""Extract text from a DOCX file."""
	try:
		doc = Document(file_path)
		return "\n".join(p.text for p in doc.paragraphs)
	except Exception:
		return ""


def read_any(file_path: str) -> str:
	"""Read text from PDF or DOCX. Returns empty string if unreadable."""
	ext = ""
	extension = os.path.splitext(file_path)[1].lower()
	if extension == ".pdf":
		text = read_pdf(file_path)
	elif extension in {".docx"}:
		text = read_docx(file_path)
	else:
		text = ""
	return text or ""