"""
Resume file parser.

Handles PDF, DOCX, and TXT file formats.
Extracts raw text from every page, paragraph, table, header, and footer.
Removes duplicates and preserves section context.

Libraries:
- PyMuPDF (fitz) for PDF
- python-docx for DOCX
- chardet for TXT encoding detection
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

import chardet
import docx
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class ResumeParser:
    """
    Parses resume files into structured raw text.

    Supports PDF, DOCX, and TXT formats.
    Extracts text from all content areas including tables, headers, footers.
    """

    SUPPORTED_EXTENSIONS = {"pdf", "docx", "txt"}

    def parse(self, file_path: str, file_type: Optional[str] = None) -> dict:
        """
        Parse a resume file and return structured text data.

        Args:
            file_path: Absolute path to the resume file.
            file_type: File extension (pdf, docx, txt). Auto-detected if not provided.

        Returns:
            Dict with keys: raw_text, sections, metadata
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Resume file not found: {file_path}")

        ext = file_type or path.suffix.lower().lstrip(".")
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format: {ext}. "
                f"Supported: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )

        logger.info(f"Parsing resume: {path.name} (type: {ext})")

        try:
            if ext == "pdf":
                result = self._parse_pdf(str(path))
            elif ext == "docx":
                result = self._parse_docx(str(path))
            elif ext == "txt":
                result = self._parse_txt(str(path))
            else:
                raise ValueError(f"Unsupported format: {ext}")

            # Post-process: clean and deduplicate
            result["raw_text"] = self._clean_text(result["raw_text"])
            result["sections"] = self._identify_sections(result["raw_text"])
            result["metadata"]["char_count"] = len(result["raw_text"])
            result["metadata"]["word_count"] = len(result["raw_text"].split())
            result["metadata"]["line_count"] = result["raw_text"].count("\n") + 1

            logger.info(
                f"Resume parsed successfully: {result['metadata']['word_count']} words, "
                f"{result['metadata'].get('page_count', 1)} pages"
            )
            return result

        except Exception as e:
            logger.error(f"Failed to parse resume {path.name}: {e}")
            raise

    def _parse_pdf(self, file_path: str) -> dict:
        """
        Parse PDF using PyMuPDF.

        Reads every page, extracts text blocks, tables, and images metadata.
        """
        doc = fitz.open(file_path)
        all_text_parts = []
        table_data = []
        page_count = len(doc)

        for page_num in range(page_count):
            page = doc[page_num]

            # Extract main text blocks (preserves reading order)
            text = page.get_text("text")
            if text and text.strip():
                all_text_parts.append(text.strip())

            # Extract text from tables
            try:
                tables = page.find_tables()
                if tables and tables.tables:
                    for table in tables.tables:
                        table_text_parts = []
                        for row in table.extract():
                            row_values = [
                                str(cell).strip()
                                for cell in row
                                if cell and str(cell).strip()
                            ]
                            if row_values:
                                table_text_parts.append(" | ".join(row_values))
                        if table_text_parts:
                            table_str = "\n".join(table_text_parts)
                            table_data.append(table_str)
                            all_text_parts.append(table_str)
            except Exception as e:
                logger.debug(f"Table extraction failed on page {page_num + 1}: {e}")

        doc.close()

        # Deduplicate text blocks (tables may duplicate main text)
        raw_text = self._deduplicate_text_blocks(all_text_parts)

        return {
            "raw_text": raw_text,
            "sections": {},
            "tables": table_data,
            "metadata": {
                "file_type": "pdf",
                "page_count": page_count,
            },
        }

    def _parse_docx(self, file_path: str) -> dict:
        """
        Parse DOCX using python-docx.

        Reads paragraphs, tables, headers, and footers.
        """
        doc = docx.Document(file_path)
        all_text_parts = []
        table_data = []

        # Extract headers from all sections
        for section in doc.sections:
            header = section.header
            if header and header.paragraphs:
                header_text = "\n".join(
                    p.text.strip() for p in header.paragraphs if p.text.strip()
                )
                if header_text:
                    all_text_parts.append(header_text)

        # Extract paragraphs (main content)
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                # Preserve heading context
                if paragraph.style and paragraph.style.name.startswith("Heading"):
                    all_text_parts.append(f"\n{text}")
                else:
                    all_text_parts.append(text)

        # Extract tables
        for table in doc.tables:
            table_text_parts = []
            for row in table.rows:
                row_values = [
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                ]
                if row_values:
                    # Deduplicate cells (merged cells repeat text)
                    seen = set()
                    unique_values = []
                    for v in row_values:
                        if v not in seen:
                            seen.add(v)
                            unique_values.append(v)
                    table_text_parts.append(" | ".join(unique_values))
            if table_text_parts:
                table_str = "\n".join(table_text_parts)
                table_data.append(table_str)
                all_text_parts.append(table_str)

        # Extract footers from all sections
        for section in doc.sections:
            footer = section.footer
            if footer and footer.paragraphs:
                footer_text = "\n".join(
                    p.text.strip() for p in footer.paragraphs if p.text.strip()
                )
                if footer_text:
                    all_text_parts.append(footer_text)

        raw_text = self._deduplicate_text_blocks(all_text_parts)

        return {
            "raw_text": raw_text,
            "sections": {},
            "tables": table_data,
            "metadata": {
                "file_type": "docx",
                "page_count": len(doc.sections),
            },
        }

    def _parse_txt(self, file_path: str) -> dict:
        """
        Parse TXT file with automatic encoding detection.
        """
        # Detect encoding
        with open(file_path, "rb") as f:
            raw_bytes = f.read()

        detected = chardet.detect(raw_bytes)
        encoding = detected.get("encoding", "utf-8") or "utf-8"
        confidence = detected.get("confidence", 0)

        logger.debug(f"Detected encoding: {encoding} (confidence: {confidence:.2f})")

        try:
            text = raw_bytes.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            # Fallback to utf-8 with error replacement
            text = raw_bytes.decode("utf-8", errors="replace")

        return {
            "raw_text": text.strip(),
            "sections": {},
            "tables": [],
            "metadata": {
                "file_type": "txt",
                "page_count": 1,
                "encoding": encoding,
                "encoding_confidence": confidence,
            },
        }

    def _deduplicate_text_blocks(self, text_parts: list[str]) -> str:
        """
        Remove duplicate text blocks while preserving order.

        Tables and main text often overlap — this removes exact duplicates
        and near-duplicates (substrings).
        """
        if not text_parts:
            return ""

        unique_parts = []
        seen_normalized = set()

        for part in text_parts:
            # Normalize for comparison (lowercase, collapse whitespace)
            normalized = re.sub(r"\s+", " ", part.lower().strip())

            # Skip empty or very short fragments
            if len(normalized) < 3:
                continue

            # Check if this text is already contained in a previous block
            is_duplicate = False
            if normalized in seen_normalized:
                is_duplicate = True
            else:
                # Check if it's a substring of an existing block
                for existing in seen_normalized:
                    if normalized in existing or existing in normalized:
                        # Keep the longer version
                        if len(normalized) <= len(existing):
                            is_duplicate = True
                            break

            if not is_duplicate:
                unique_parts.append(part)
                seen_normalized.add(normalized)

        return "\n".join(unique_parts)

    def _clean_text(self, text: str) -> str:
        """
        Clean extracted text:
        - Remove excessive whitespace
        - Normalize line breaks
        - Remove zero-width characters
        - Fix common OCR artifacts
        """
        # Remove zero-width characters
        text = re.sub(r"[\u200b\u200c\u200d\ufeff\u00ad]", "", text)

        # Replace tabs with spaces
        text = text.replace("\t", "  ")

        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Remove excessive blank lines (more than 2)
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove trailing whitespace on each line
        lines = [line.rstrip() for line in text.split("\n")]
        text = "\n".join(lines)

        # Fix common OCR/PDF artifacts
        text = re.sub(r"●|•|◦|▪|▸|►|▶", "- ", text)  # Normalize bullets
        text = re.sub(r"\uf0b7|\uf0a7|\uf076", "- ", text)  # Unicode bullets

        return text.strip()

    def _identify_sections(self, text: str) -> dict[str, str]:
        """
        Identify common resume sections from text.

        Returns a dict mapping section name to its content.
        """
        section_patterns = [
            (r"(?i)(?:^|\n)\s*(summary|profile|about\s*me|objective|professional\s*summary)\s*[:\-]?\s*\n", "summary"),
            (r"(?i)(?:^|\n)\s*(experience|work\s*experience|employment|professional\s*experience|work\s*history)\s*[:\-]?\s*\n", "experience"),
            (r"(?i)(?:^|\n)\s*(education|academic|qualifications|degrees?)\s*[:\-]?\s*\n", "education"),
            (r"(?i)(?:^|\n)\s*(skills?|technical\s*skills?|core\s*competencies|competencies|expertise)\s*[:\-]?\s*\n", "skills"),
            (r"(?i)(?:^|\n)\s*(projects?|personal\s*projects?|key\s*projects?)\s*[:\-]?\s*\n", "projects"),
            (r"(?i)(?:^|\n)\s*(certifications?|licenses?|credentials?)\s*[:\-]?\s*\n", "certifications"),
            (r"(?i)(?:^|\n)\s*(awards?|achievements?|honors?|accomplishments?)\s*[:\-]?\s*\n", "awards"),
            (r"(?i)(?:^|\n)\s*(publications?|papers?|research)\s*[:\-]?\s*\n", "publications"),
            (r"(?i)(?:^|\n)\s*(languages?|language\s*proficiency)\s*[:\-]?\s*\n", "languages"),
            (r"(?i)(?:^|\n)\s*(interests?|hobbies?|activities?)\s*[:\-]?\s*\n", "interests"),
            (r"(?i)(?:^|\n)\s*(references?)\s*[:\-]?\s*\n", "references"),
            (r"(?i)(?:^|\n)\s*(tools?\s*(?:&|and)?\s*technologies?|tech\s*stack|technologies?)\s*[:\-]?\s*\n", "tools"),
        ]

        sections = {}
        # Find all section headers and their positions
        section_positions = []

        for pattern, name in section_patterns:
            for match in re.finditer(pattern, text):
                section_positions.append((match.start(), match.end(), name))

        # Sort by position
        section_positions.sort(key=lambda x: x[0])

        # Extract content between sections
        for i, (start, header_end, name) in enumerate(section_positions):
            # Content goes until the next section or end of text
            if i + 1 < len(section_positions):
                content_end = section_positions[i + 1][0]
            else:
                content_end = len(text)

            content = text[header_end:content_end].strip()
            if content:
                sections[name] = content

        # If no sections detected, put everything under "content"
        if not sections:
            sections["content"] = text

        return sections
