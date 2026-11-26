"""Audit a Chinese travel/retreat HTML report, optionally render PDF, and export visual QA contact sheets.

Enforces:
  1. Zero middle-dot/bullet connectors (·, •, ・, ●) in visible text.
  2. Zero internal process/audit/AI/JSON leakage tokens.
  3. Delegates typography & anti-wall-of-text verification to data-analysis-html-report's audit_html_report.py.
  4. Exports per-page PNGs + stitched contact sheets via PyMuPDF (fitz) for visual overflow inspection.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_FORBIDDEN = [
    "thread_id", "交叉审计", ".json", "替换原", "已替换",
]

HTML_AUDIT_SCRIPT = Path.home() / ".gemini/config/skills/data-analysis-html-report/scripts/audit_html_report.py"


def check_gates(html_path: Path, extra_banned: list[str]) -> list[str]:
    html = html_path.read_text(encoding="utf-8")
    visible = re.sub(r'data:image/[^"]+', "", html)
    visible_no_style = re.sub(r"<style[^>]*>.*?</style>", "", visible, flags=re.S | re.I)
    errors: list[str] = []

    dots = re.findall(r"[·•・●]", visible_no_style)
    if dots:
        errors.append(f"Found {len(dots)} forbidden middle-dot/bullet char(s): {dots[:10]}")

    for tok in DEFAULT_FORBIDDEN + extra_banned:
        if tok and tok in visible_no_style:
            errors.append(f"Found forbidden internal/leaked token: {tok!r}")

    if HTML_AUDIT_SCRIPT.exists():
        proc = subprocess.run(
            [sys.executable, str(HTML_AUDIT_SCRIPT), str(html_path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        print(proc.stdout.strip())
        if proc.returncode != 0:
            errors.append(f"audit_html_report.py failed (exit {proc.returncode}): {proc.stderr.strip()}")
    return errors


def rasterize_pdf(pdf_path: Path, qa_dir: Path, dpi: int = 130) -> int:
    import fitz
    from PIL import Image, ImageDraw

    qa_dir.mkdir(parents=True, exist_ok=True)
    for old in qa_dir.glob("*.png"):
        old.unlink()

    doc = fitz.open(pdf_path)
    pages: list[Path] = []
    for idx, pg in enumerate(doc, 1):
        out = qa_dir / f"page_{idx:02d}.png"
        pg.get_pixmap(dpi=dpi).save(out)
        pages.append(out)

    # Stitch into readable 4-column contact sheets (8 pages per sheet)
    tw, th = 420, 594
    for batch_idx in range(0, len(pages), 8):
        subset = pages[batch_idx : batch_idx + 8]
        cols = min(4, len(subset))
        rows = (len(subset) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * (tw + 14) + 14, rows * (th + 28) + 14), "#E2E8F0")
        draw = ImageDraw.Draw(canvas)
        for i, p in enumerate(subset):
            im = Image.open(p).resize((tw, th), Image.Resampling.LANCZOS)
            r, c = divmod(i, cols)
            x, y = 14 + c * (tw + 14), 14 + r * (th + 28)
            canvas.paste(im, (x, y))
            draw.rectangle([x, y, x + tw, y + th], outline="#64748B", width=1)
            draw.text((x + 6, y + th + 5), p.name, fill="#0F172A")
        sheet = qa_dir / f"sheet_{batch_idx+1:02d}_{batch_idx+len(subset):02d}.png"
        canvas.save(sheet)
        print(f"Saved visual QA sheet: {sheet}")
    return len(doc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit HTML report gates and rasterize PDF pages for visual QA")
    parser.add_argument("--html", required=True, help="Path to HTML report")
    parser.add_argument("--pdf", help="Path to PDF to rasterize for visual QA")
    parser.add_argument("--qa-dir", help="Output directory for per-page PNGs and contact sheets")
    parser.add_argument("--ban", action="append", default=[], help="Additional forbidden tokens")
    args = parser.parse_args()

    errors = check_gates(Path(args.html), args.ban)
    if errors:
        print("GATE FAILURES:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        return 1
    print("All HTML content and typography gates PASSED.")

    if args.pdf and args.qa_dir:
        n = rasterize_pdf(Path(args.pdf), Path(args.qa_dir))
        print(f"PDF page count: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
