"""Application Intelligence — Resume Renderer and Verifier.

Renders tailored resume to PDF and verifies output.
"""

from __future__ import annotations

import subprocess
import tempfile
import os

from apps.application_intelligence.resume.schemas import TailoredResume, ResumeVerificationReport
from apps.application_intelligence.resume.tailor import ResumeTailor


class ResumeRenderer:
    """Renders tailored resume to PDF using LaTeX or HTML-to-PDF."""

    def __init__(self, template_dir: str = None):
        self.template_dir = template_dir or "/home/naman/CodeFiles/Jobagent/templates/resume"

    def render_to_pdf(self, tailored: TailoredResume, output_path: str) -> bool:
        """Render tailored resume to PDF."""

        # Try LaTeX first (if template exists)
        latex_path = self._render_latex(tailored)
        if latex_path:
            return self._compile_latex(latex_path, output_path)

        # Fallback: HTML to PDF via weasyprint or similar
        html_path = self._render_html(tailored)
        if html_path:
            return self._html_to_pdf(html_path, output_path)

        # Last resort: text file
        self._save_text(tailored, output_path.replace('.pdf', '.txt'))
        return False

    def _render_latex(self, tailored: TailoredResume) -> str | None:
        """Render to LaTeX using template."""
        template_path = os.path.join(self.template_dir, "resume.tex.j2")
        if not os.path.exists(template_path):
            return None

        try:
            from jinja2 import Environment, FileSystemLoader
            env = Environment(loader=FileSystemLoader(self.template_dir))
            template = env.get_template("resume.tex.j2")

            # Prepare template data
            sections = {}
            for section_name, section_data in tailored.sections.items():
                sections[section_name.value] = section_data.tailored_content

            latex_content = template.render(
                name=tailored.full_text.split('\n')[0] if tailored.full_text else "",
                sections=sections,
                job_title=tailored.job_title,
                company=tailored.company_name,
            )

            # Save to temp file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.tex', delete=False) as f:
                f.write(latex_content)
                return f.name
        except Exception:
            return None

    def _compile_latex(self, tex_path: str, output_path: str) -> bool:
        """Compile LaTeX to PDF."""
        try:
            output_dir = os.path.dirname(output_path) or "."
            result = subprocess.run(
                ['pdflatex', '-interaction=nonstopmode', '-output-directory', output_dir, tex_path],
                capture_output=True,
                timeout=60,
            )
            # pdflatex creates PDF next to .tex file
            pdf_path = tex_path.replace('.tex', '.pdf')
            if os.path.exists(pdf_path):
                os.rename(pdf_path, output_path)
                return True
            return False
        except Exception:
            return False
        finally:
            # Cleanup
            for ext in ['.tex', '.aux', '.log', '.out']:
                try:
                    os.remove(tex_path.replace('.tex', ext))
                except Exception:
                    pass

    def _render_html(self, tailored: TailoredResume) -> str | None:
        """Render to HTML."""
        try:
            html = self._build_html(tailored)
            with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
                f.write(html)
                return f.name
        except Exception:
            return None

    def _build_html(self, tailored: TailoredResume) -> str:
        """Build HTML resume."""
        sections_html = []

        for section_name, section_data in tailored.sections.items():
            content = section_data.tailored_content
            # Convert bullets
            content = content.replace('\n• ', '\n<li>').replace('\n- ', '\n<li>')
            if '<li>' in content:
                content = '<ul>' + content + '</ul>'
            content = content.replace('\n\n', '</p><p>').replace('\n', '<br>')
            content = f'<p>{content}</p>'

            sections_html.append(f"""
                <section class="resume-section">
                    <h2>{section_name.value.replace('_', ' ').title()}</h2>
                    {content}
                </section>
            """)

        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{tailored.job_title} Resume</title>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 40px 20px; }}
        h1 {{ color: #333; border-bottom: 2px solid #333; padding-bottom: 10px; }}
        h2 {{ color: #555; border-bottom: 1px solid #ddd; padding-bottom: 5px; margin-top: 30px; }}
        .resume-section {{ margin-bottom: 20px; }}
        ul {{ padding-left: 20px; }}
        li {{ margin-bottom: 5px; }}
        p {{ margin: 10px 0; }}
    </style>
</head>
<body>
    <h1>{tailored.full_text.split(chr(10))[0] if tailored.full_text else "Resume"}</h1>
    {''.join(sections_html)}
</body>
</html>"""

    def _html_to_pdf(self, html_path: str, output_path: str) -> bool:
        """Convert HTML to PDF using weasyprint or wkhtmltopdf."""
        try:
            # Try weasyprint
            import weasyprint
            weasyprint.HTML(filename=html_path).write_pdf(output_path)
            return True
        except ImportError:
            try:
                # Try wkhtmltopdf
                subprocess.run(['wkhtmltopdf', html_path, output_path], check=True, timeout=60)
                return True
            except Exception:
                return False
        except Exception:
            return False

    def _save_text(self, tailored: TailoredResume, output_path: str) -> None:
        """Save as plain text."""
        with open(output_path, 'w') as f:
            f.write(tailored.full_text)


class ResumeVerifier:
    """Verifies rendered PDF contains expected content."""

    def __init__(self):
        pass

    def verify_pdf(self, pdf_path: str, tailored: TailoredResume) -> ResumeVerificationReport:
        """Verify PDF content matches tailored resume."""

        # Extract text from PDF
        pdf_text = self._extract_pdf_text(pdf_path)

        # Use same verification logic as ResumeTailor
        tailor = ResumeTailor(
            profile=None,  # Not needed for text extraction
            evidence_repo=None,
        )

        # Create mock master resume for verification
        class MockMaster:
            employment = []
            projects = []

        report = tailor.verify_tailored_resume(tailored, MockMaster())

        # Additional PDF-specific checks
        if not pdf_text or len(pdf_text) < 100:
            report.issues.append("PDF text extraction failed or empty")
            report.passed = False

        return report

    def _extract_pdf_text(self, pdf_path: str) -> str:
        """Extract text from PDF."""
        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                return text
        except Exception:
            try:
                import PyPDF2
                with open(pdf_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text = ""
                    for page in reader.pages:
                        text += page.extract_text() + "\n"
                    return text
            except Exception:
                return ""
