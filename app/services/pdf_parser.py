"""Robust semester-result PDF parser.

Supports simple consolidated result tables and subject-wise result rows. For
consolidated PDFs it uses the register number as the primary key and, when
possible, the x-position of subject columns so rows can appear in any order.
"""
import re
from dataclasses import dataclass, field
import fitz

REGISTER_NUMBER_PATTERN = re.compile(r"\b(?:\d{10,13}|\d{6,12}[A-Z]{2,4}\d{2,4})\b")
SUBJECT_CODE_PATTERN = re.compile(r"\b[A-Z]{2,4}\d{4}\b")
GRADE_PATTERN = re.compile(r"^(?:O|A\+|A|B\+|B|C|U|RA|SA|W)$", re.I)
SUBJECT_ROW_PATTERN = re.compile(
    r"(?P<code>[A-Z]{2,4}\d{4})\s+"
    r"(?P<name>[A-Za-z0-9&/\-,.()\s]{3,120}?)\s+"
    r"(?P<grade>O|A\+|A|B\+|B|C|U|RA|SA|W)\b"
)

@dataclass
class ParsedSubjectRow:
    register_number: str
    subject_code: str
    subject_name: str
    grade: str

@dataclass
class ParsedResult:
    valid_rows: list = field(default_factory=list)
    unmatched_rows: list = field(default_factory=list)
    parse_errors: list = field(default_factory=list)


def extract_text_from_pdf(file_path):
    try:
        doc = fitz.open(file_path)
    except Exception as exc:
        raise ValueError(f"Could not open PDF file: {exc}")
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def _find_register_number(text_block):
    match = REGISTER_NUMBER_PATTERN.search(text_block)
    return match.group(0) if match else None


def _clean_words(words):
    return [w for w in words if w[4].strip()]


def _group_word_lines(words, tolerance=2.5):
    lines = []
    for word in sorted(words, key=lambda w: (w[1], w[0])):
        y = word[1]
        target = None
        for line in lines:
            if abs(line[0][1] - y) <= tolerance:
                target = line
                break
        if target is None:
            lines.append([word])
        else:
            target.append(word)
    return [sorted(line, key=lambda w: w[0]) for line in lines]


def _parse_consolidated_by_position(doc, result):
    """Parse a normal horizontal table regardless of student row order."""
    parsed_any = False
    for page in doc:
        words = _clean_words(page.get_text("words"))
        lines = _group_word_lines(words)
        header_codes = []
        for line in lines:
            found = []
            for w in line:
                m = SUBJECT_CODE_PATTERN.fullmatch(w[4].upper())
                if m:
                    found.append((m.group(0), (w[0] + w[2]) / 2))
            if len(found) >= 2:
                header_codes = found
                break

        if not header_codes:
            continue

        for line in lines:
            texts = [w[4] for w in line]
            joined = " ".join(texts)
            reg = _find_register_number(joined)
            if not reg:
                continue
            reg_word = next((w for w in line if _find_register_number(w[4])), None)
            if not reg_word:
                continue
            reg_x = reg_word[2]
            # Ignore header-like lines containing subject codes instead of grades.
            grade_words = [(w, w[4].upper()) for w in line if GRADE_PATTERN.fullmatch(w[4].strip())]
            if not grade_words:
                continue
            # A result/status token can be present after the grades. Only map
            # grades that fall under known subject columns.
            assignments = []
            for w, grade in grade_words:
                x = (w[0] + w[2]) / 2
                nearest = min(header_codes, key=lambda c: abs(c[1] - x))
                if abs(nearest[1] - x) <= 70:
                    assignments.append((nearest[0], grade))
            unique = {}
            for code, grade in assignments:
                unique[code] = grade
            if len(unique) < 1:
                continue
            # Require at least two subjects for a consolidated row; one-subject
            # cases are handled by the fallback parser.
            if len(unique) >= min(2, len(header_codes)):
                name_tokens = []
                for w in line:
                    if w is reg_word:
                        continue
                    if GRADE_PATTERN.fullmatch(w[4]) or SUBJECT_CODE_PATTERN.fullmatch(w[4].upper()):
                        continue
                    if w[0] < reg_word[0] - 2:
                        continue
                    name_tokens.append(w[4])
                name = " ".join(name_tokens).strip()
                for code, grade in unique.items():
                    result.valid_rows.append(ParsedSubjectRow(reg, code, name, grade))
                parsed_any = True
    return parsed_any


def _parse_consolidated_vertical(lines, result):
    """Fallback for PyMuPDF's vertically extracted table text."""
    # Locate a header that contains Student Name and at least two subject codes.
    header_idx = None
    for i, line in enumerate(lines):
        if line.lower() == "student name":
            header_idx = i
            break
    if header_idx is None:
        return False

    codes = []
    i = header_idx + 1
    while i < len(lines):
        m = SUBJECT_CODE_PATTERN.fullmatch(lines[i].upper())
        if m:
            codes.append(m.group(0))
            i += 1
            continue
        if lines[i].strip().lower() == "result":
            break
        if codes:
            break
        i += 1
    if not codes or i >= len(lines) or lines[i].strip().lower() != "result":
        return False

    pos = i + 1
    parsed_any = False
    while pos < len(lines):
        reg = _find_register_number(lines[pos])
        if not reg:
            pos += 1
            continue
        needed = 2 + len(codes) + 1
        if pos + needed > len(lines):
            result.unmatched_rows.append(" ".join(lines[pos:]))
            break
        name = lines[pos + 1]
        grades = lines[pos + 2:pos + 2 + len(codes)]
        if not all(GRADE_PATTERN.fullmatch(g.strip()) for g in grades):
            result.unmatched_rows.append(" ".join(lines[pos:pos + needed]))
            pos += 1
            continue
        for code, grade in zip(codes, grades):
            result.valid_rows.append(ParsedSubjectRow(reg, code, name, grade.upper()))
        parsed_any = True
        pos += needed
    return parsed_any


def parse_result_pdf(file_path):
    result = ParsedResult()
    try:
        text = extract_text_from_pdf(file_path)
    except ValueError as exc:
        result.parse_errors.append(str(exc))
        return result
    if not text.strip():
        result.parse_errors.append("The PDF appears to have no extractable text (it may be a scanned image).")
        return result

    try:
        doc = fitz.open(file_path)
        try:
            if _parse_consolidated_by_position(doc, result):
                return result
        finally:
            doc.close()
    except Exception as exc:
        result.parse_errors.append(f"Could not analyse table layout: {exc}")

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if _parse_consolidated_vertical(lines, result):
        return result

    # Traditional subject-row format. Register number can appear on a line
    # before the subject rows, and subject rows can be in any order.
    current_register_number = None
    for line in lines:
        reg_candidate = _find_register_number(line)
        if reg_candidate and ("REG" in line.upper() or len(line) < 40):
            current_register_number = reg_candidate
            # Continue parsing the same line if it also contains a subject.
        subject_match = SUBJECT_ROW_PATTERN.search(line)
        if subject_match:
            reg_no = current_register_number or _find_register_number(line)
            if not reg_no:
                result.unmatched_rows.append(line)
                continue
            result.valid_rows.append(ParsedSubjectRow(
                register_number=reg_no,
                subject_code=subject_match.group("code").strip().upper(),
                subject_name=subject_match.group("name").strip(),
                grade=subject_match.group("grade").strip().upper(),
            ))
        elif SUBJECT_CODE_PATTERN.search(line) and _find_register_number(line) is None:
            # Only flag likely data rows, not ordinary header text.
            if len(line) > 20:
                result.unmatched_rows.append(line)

    if not result.valid_rows and not result.unmatched_rows:
        result.parse_errors.append("No result rows could be found in this PDF. The format may not be supported yet.")
    return result
