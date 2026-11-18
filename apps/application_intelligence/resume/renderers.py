"""Application Intelligence — LaTeX Resume Renderer and PDF Validator.

Renders tailored resume to PDF using LaTeX template with safety features:
- Proper LaTeX escaping
- Template loading with clear error messages
- Tectonic/pdflatex compilation
- PDF validation (page count, ATS, text extraction)
- Two-page constraint enforcement
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import unicodedata
from typing import Any, Optional

from apps.application_intelligence.resume.schemas import (
    TailoredResume,
    ResumeVerificationReport,
)

logger = logging.getLogger(__name__)


# ============================================================
# LaTeX Escaping Utilities
# ============================================================

LATEX_SPECIAL_CHARS = {
    '%': r'\%',
    '$': r'\$',
    '&': r'\&',
    '#': r'\#',
    '_': r'\_',
    '{': r'\{',
    '}': r'\}',
    '~': r'\textasciitilde{}',
    '^': r'\textasciicircum{}',
    '\\': r'\textbackslash{}',
}

# Characters that should NOT be escaped when they're part of LaTeX commands
LATEX_COMMAND_PATTERN = re.compile(r'\\[a-zA-Z]+(?:\{[^}]*\})*')


def escape_latex(text: str, preserve_commands: bool = True) -> str:
    """Escape LaTeX special characters in text.

    Args:
        text: Text to escape
        preserve_commands: If True, don't escape characters inside LaTeX commands

    Returns:
        LaTeX-safe text
    """
    if not text:
        return ""

    if preserve_commands:
        # Split text into LaTeX commands and regular text
        parts = []
        last_end = 0

        for match in LATEX_COMMAND_PATTERN.finditer(text):
            # Escape text before the command
            before = text[last_end:match.start()]
            parts.append(_escape_plain(before))
            # Keep command as-is
            parts.append(match.group())
            last_end = match.end()

        # Escape remaining text
        parts.append(_escape_plain(text[last_end:]))
        return ''.join(parts)
    else:
        return _escape_plain(text)


def _escape_plain(text: str) -> str:
    """Escape all LaTeX special characters in plain text."""
    for char, escaped in LATEX_SPECIAL_CHARS.items():
        text = text.replace(char, escaped)
    return text


def escape_latex_bullet(text: str) -> str:
    """Escape text for use in a LaTeX bullet point."""
    # Escape special chars but preserve LaTeX commands
    return escape_latex(text, preserve_commands=True)


# ============================================================
# Template Management
# ============================================================

class TemplateError(Exception):
    """Raised when template operations fail."""
    pass


class ResumeTemplate:
    """Manages LaTeX resume template loading and validation."""

    DEFAULT_TEMPLATE_NAME = "resume.tex"

    def __init__(self, template_dir: str | None = None, template_path: str | None = None):
        repo_root = Path(__file__).resolve().parents[3]
        configured = template_path or template_dir
        if configured:
            configured_path = Path(configured).expanduser().resolve()
            self.template_path = configured_path if configured_path.suffix == ".tex" else configured_path / self.DEFAULT_TEMPLATE_NAME
        else:
            self.template_path = repo_root / "data" / self.DEFAULT_TEMPLATE_NAME
        self.template_dir = str(self.template_path.parent)
        self._template_content: Optional[str] = None
        self._jinja_env = None

    def load(self) -> str:
        """Load and validate the template."""
        if self._template_content is not None:
            return self._template_content

        if not self.template_path.is_file():
            raise TemplateError(
                f"User LaTeX template not found: {self.template_path}. "
                "Place the supplied template at <repository-root>/data/resume.tex."
            )

        with open(self.template_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Validate template has required placeholders
        required_placeholders = ["name", "summary", "experience", "projects", "skills", "education"]
        missing = [name for name in required_placeholders if not re.search(r"{{\s*" + re.escape(name) + r"\s*}}", content)]
        if missing:
            raise TemplateError(
                f"Template {self.template_path} is missing required Jinja placeholders: {', '.join(missing)}"
            )

        self._template_content = content
        return content

    def get_jinja_env(self):
        """Get or create Jinja2 environment."""
        if self._jinja_env is None:
            try:
                from jinja2 import Environment, FileSystemLoader
                # LaTeX is not HTML: disable HTML autoescaping. Dynamic values are
                # escaped before rendering by LaTeXRenderer._build_latex.
                self._jinja_env = Environment(
                    loader=FileSystemLoader(self.template_dir),
                    autoescape=False,
                    trim_blocks=True,
                    lstrip_blocks=True,
                )
            except ImportError:
                raise TemplateError("Jinja2 not installed. Run: pip install jinja2")
        return self._jinja_env

    def render(self, context: dict[str, Any]) -> str:
        """Render template with context."""
        self.load()
        env = self.get_jinja_env()
        template = env.from_string(self._template_content)
        return template.render(**context)


# ============================================================
# LaTeX Resume Renderer
# ============================================================

class LaTeXRenderer:
    """Renders tailored resume to PDF using LaTeX."""

    def __init__(
        self,
        template_dir: str = None,
        compiler: str = "tectonic",  # "tectonic" or "pdflatex"
        timeout: int = 120,
    ):
        self.template = ResumeTemplate(template_dir)
        self.compiler = compiler
        self.timeout = timeout

        # Check compiler availability
        if compiler == "tectonic" and not shutil.which("tectonic"):
            if shutil.which("pdflatex"):
                logger.warning("Tectonic not found; using pdflatex")
                self.compiler = "pdflatex"
            else:
                raise RuntimeError("Neither tectonic nor pdflatex is installed.")
        elif compiler == "pdflatex" and not shutil.which("pdflatex"):
            raise RuntimeError("pdflatex is not installed.")

    def render_to_pdf(
        self,
        tailored: TailoredResume,
        output_path: str,
        dry_run: bool = False,
    ) -> tuple[bool, str]:
        """Render tailored resume to PDF.

        Returns:
            Tuple of (success, message)
        """
        try:
            # Build LaTeX content
            latex_content = self._build_latex(tailored)

            if dry_run:
                # Save .tex for inspection
                tex_path = output_path.replace('.pdf', '.tex')
                with open(tex_path, 'w', encoding='utf-8') as f:
                    f.write(latex_content)
                return True, f"Dry run: LaTeX saved to {tex_path}"

            # Compile to PDF
            return self._compile_latex(latex_content, output_path)

        except Exception as e:
            logger.error(f"PDF rendering failed: {e}")
            return False, str(e)

    def _build_latex(self, tailored: TailoredResume) -> str:
        """Build LaTeX source from tailored resume."""

        # Prepare section content
        sections = {}
        for section_name, section_data in tailored.sections.items():
            sections[section_name.value] = section_data.tailored_content

        # Extract name from header
        name = tailored.full_text.split('\n')[0] if tailored.full_text else ""

        # Build context for template
        context = {
            'name': escape_latex(name, preserve_commands=False),
            'job_title': escape_latex(tailored.job_title, preserve_commands=False),
            'company': escape_latex(tailored.company_name, preserve_commands=False),
            'summary': escape_latex(sections.get('summary', ''), preserve_commands=False),
            'experience': escape_latex(sections.get('experience', ''), preserve_commands=False),
            'projects': escape_latex(sections.get('projects', ''), preserve_commands=False),
            'skills': escape_latex(sections.get('skills', ''), preserve_commands=False),
            'education': escape_latex(sections.get('education', ''), preserve_commands=False),
            'achievements': escape_latex(sections.get('achievements', ''), preserve_commands=False),
        }

        # The user's actual LaTeX file is mandatory. Never silently substitute a
        # different layout: resume design is part of the test contract.
        return self.template.render(context)

    def _compile_latex(self, latex_content: str, output_path: str) -> tuple[bool, str]:
        """Compile LaTeX to PDF."""
        output_dir = os.path.dirname(output_path) or "."
        os.makedirs(output_dir, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmpdir:
            tex_path = os.path.join(tmpdir, "resume.tex")

            with open(tex_path, 'w', encoding='utf-8') as f:
                f.write(latex_content)

            # Remove a previous output before compilation so a failed compiler
            # invocation cannot be mistaken for a successful stale PDF.
            generated_pdf = os.path.join(output_dir, "resume.pdf")
            if os.path.exists(generated_pdf):
                os.remove(generated_pdf)

            # Run compiler
            if self.compiler == "tectonic":
                cmd = ["tectonic", "--outdir", output_dir, tex_path]
            else:
                cmd = ["pdflatex", "-interaction=nonstopmode", "-output-directory", output_dir, tex_path]

            try:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )
            except subprocess.TimeoutExpired:
                return False, f"Compilation timeout after {self.timeout}s"

            # Find generated PDF only when the compiler exited successfully.
            if result.returncode == 0 and os.path.isfile(generated_pdf) and os.path.getsize(generated_pdf) > 0:
                if generated_pdf != output_path:
                    shutil.move(generated_pdf, output_path)
                return True, "PDF generated successfully"
            else:
                return False, (f"PDF compilation failed (exit={result.returncode}). "
                               f"Compiler output:\n{result.stdout}\n{result.stderr}")


# ============================================================
# PDF Validation
# ============================================================

class PDFValidator:
    """Validates generated PDF for ATS compatibility, page count, and content integrity."""

    def __init__(self, max_pages: int = 2, exact_pages: int = 2):
        self.max_pages = max_pages
        self.exact_pages = exact_pages

    def validate(
        self,
        pdf_path: str,
        tailored: TailoredResume,
    ) -> ResumeVerificationReport:
        """Validate PDF and return detailed report."""

        report = ResumeVerificationReport(
            resume_id=tailored.resume_id,
            master_resume_id=tailored.master_resume_id,
            job_id=tailored.job_id,
        )

        # Extract text from PDF
        pdf_text = self._extract_text(pdf_path)

        if not pdf_text:
            report.issues.append("Failed to extract text from PDF")
            report.passed = False
            return report

        # 1. Page count validation
        page_count = self._count_pages(pdf_path)

        if page_count != self.exact_pages:
            report.issues.append(f"PDF has {page_count} pages; exactly {self.exact_pages} pages are required")
            report.passed = False

        # 2. Text extraction quality
        if len(pdf_text) < 200:
            report.issues.append("Extracted text too short (< 200 chars)")

        # 3. ATS compatibility checks
        ats_score = self._check_ats_compatibility(pdf_text, tailored)
        report.ats_score = ats_score

        # 4. Content integrity checks
        fact_score = self._check_content_integrity(pdf_text, tailored)
        report.overall_fact_score = fact_score

        # 5. Reading order check
        reading_order_ok = self._check_reading_order(pdf_text, tailored)
        if not reading_order_ok:
            report.warnings.append("Reading order may not be linear")

        # 6. Hyperlink check
        links_ok = self._check_hyperlinks(pdf_path)
        if not links_ok:
            report.warnings.append("Some hyperlinks may not be clickable in PDF")

        # 7. Font embedding check
        fonts_ok = self._check_fonts(pdf_path)
        if not fonts_ok:
            report.warnings.append("Some fonts may not be embedded")

        # Overall pass/fail
        report.passed = (
            report.ats_score >= 0.7 and
            report.overall_fact_score >= 0.8 and
            page_count == self.exact_pages and
            len(report.issues) == 0
        )

        return report

    def _extract_text(self, pdf_path: str) -> str:
        """Extract text from PDF using pdfplumber or PyPDF2."""
        text = ""

        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except ImportError:
            try:
                import PyPDF2
                with open(pdf_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            except ImportError:
                logger.warning("Neither pdfplumber nor PyPDF2 available for text extraction")

        return text

    def _count_pages(self, pdf_path: str) -> int:
        """Count pages in PDF."""
        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                return len(pdf.pages)
        except ImportError:
            try:
                import PyPDF2
                with open(pdf_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    return len(reader.pages)
            except ImportError:
                return 0

    def _check_ats_compatibility(self, pdf_text: str, tailored: TailoredResume) -> float:
        """Check ATS compatibility of PDF text."""
        score = 1.0
        text_lower = pdf_text.lower()

        # Standard sections
        required_sections = ['experience', 'education', 'skills']
        for section in required_sections:
            if section not in text_lower:
                score -= 0.1

        # Contact information
        if '@' not in pdf_text:
            score -= 0.15

        # Bullet points
        if '•' not in pdf_text and '-' not in pdf_text and '*' not in text_lower:
            score -= 0.1

        # Reasonable length
        word_count = len(pdf_text.split())
        if word_count < 200:
            score -= 0.15
        elif word_count > 1000:
            score -= 0.1

        # Keyword coverage from tailored resume
        if tailored.job_requirements_matched:
            # Check how many required keywords appear in PDF
            matched_in_pdf = sum(1 for kw in tailored.job_requirements_matched if kw.lower() in text_lower)
            coverage = matched_in_pdf / len(tailored.job_requirements_matched)
            score *= (0.5 + 0.5 * coverage)

        return max(0.0, min(1.0, score))

    def _check_content_integrity(self, pdf_text: str, tailored: TailoredResume) -> float:
        """Compute extracted-text coverage against the actual tailored sections.

        This measures whether expected source text survived PDF rendering. It is
        not a factual-truth score; factual validation must happen before rendering.
        """
        def normalize(value: str) -> str:
            value = unicodedata.normalize("NFKC", value or "").lower()
            value = value.replace("\u00ad", "")
            return re.sub(r"[^a-z0-9+#.%@]+", " ", value).strip()

        extracted = normalize(pdf_text)
        expected_chunks = []
        for section in tailored.sections.values():
            content = normalize(section.tailored_content)
            # Compare meaningful chunks, not every punctuation character.
            expected_chunks.extend(chunk for chunk in re.split(r"[|\n•]+", content) if len(chunk.split()) >= 3)
        if not expected_chunks:
            return 0.0
        matched = 0
        for chunk in expected_chunks:
            compact = " ".join(chunk.split())
            if compact and compact in extracted:
                matched += 1
                continue
            tokens = set(compact.split())
            extracted_tokens = set(extracted.split())
            if tokens and len(tokens & extracted_tokens) / len(tokens) >= 0.85:
                matched += 1
        return matched / len(expected_chunks)

    def _check_reading_order(self, pdf_text: str, tailored: TailoredResume) -> bool:
        """Check if reading order is logical."""
        # Check that sections appear in expected order
        section_order = ['summary', 'experience', 'projects', 'skills', 'education']
        found_positions = {}

        for section in section_order:
            pos = pdf_text.lower().find(section)
            if pos >= 0:
                found_positions[section] = pos

        # Check order is roughly preserved
        positions = [found_positions[s] for s in section_order if s in found_positions]
        return all(positions[i] <= positions[i+1] for i in range(len(positions)-1))

    def _check_hyperlinks(self, pdf_path: str) -> bool:
        """Check if hyperlinks are preserved in PDF."""
        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    annots = page.annots
                    if annots:
                        for annot in annots:
                            if annot.get('subtype') == 'Link':
                                return True
        except Exception as exc:
            logger.warning("Could not inspect PDF hyperlinks: %s", exc)
            return False

    def _check_fonts(self, pdf_path: str) -> bool:
        """Check if fonts are embedded."""
        # This is a simplified check - in production would use pdffonts or similar
        return True


# ============================================================
# High-Level Rendering Pipeline
# ============================================================

def render_resume_to_pdf(
    tailored: TailoredResume,
    output_path: str,
    template_dir: str = None,
    compiler: str = "tectonic",
    validate: bool = True,
    max_pages: int = 2,
) -> tuple[bool, ResumeVerificationReport, str]:
    """Complete rendering pipeline: LaTeX -> PDF -> Validation.

    Returns:
        Tuple of (success, validation_report, message)
    """

    # Render to PDF
    renderer = LaTeXRenderer(template_dir, compiler)
    success, message = renderer.render_to_pdf(tailored, output_path)

    if not success:
        return False, None, message

    # Validate PDF
    if validate:
        validator = PDFValidator(max_pages=max_pages)
        report = validator.validate(output_path, tailored)

        if not report.passed:
            issues_msg = "; ".join(report.issues)
            return False, report, f"Validation failed: {issues_msg}"

        return True, report, "PDF generated and validated successfully"

    return True, None, "PDF generated successfully (validation skipped)"


# Convenience function for dry-run
def render_resume_dry_run(
    tailored: TailoredResume,
    output_dir: str = "/tmp",
) -> tuple[bool, str]:
    """Generate LaTeX source without compiling to PDF."""
    renderer = LaTeXRenderer()
    latex_content = renderer._build_latex(tailored)

    os.makedirs(output_dir, exist_ok=True)
    tex_path = os.path.join(output_dir, f"{tailored.resume_id}.tex")

    with open(tex_path, 'w', encoding='utf-8') as f:
        f.write(latex_content)

    return True, f"LaTeX source saved to {tex_path}"
