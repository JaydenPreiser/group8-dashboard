"""Build the report PDF from Report_draft.md.

Usage: python work/report/build_report.py
Makes Report_draft.html next to this file, then prints it to Group8_Report.pdf with headless Chrome.
Edit the Markdown, not the HTML or PDF.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
SRC = HERE / "Report_draft.md"
HTML = HERE / "Report_draft.html"
PDF = HERE / "Group8_Report.pdf"

CSS = """
@page { size: Letter; margin: 0.7in 0.75in; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1f2a44; }
h1 { font-size: 22pt; margin: 0 0 4pt; color: #1f2a44; }
h2 { font-size: 15pt; color: #0f6b6b; border-bottom: 2px solid #0f6b6b; padding-bottom: 3pt; margin-top: 18pt;
     page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.5pt; }
tr { break-inside: avoid; }
thead { display: table-header-group; }
th, td { border: 1px solid #c9d1db; padding: 4pt 6pt; text-align: left; vertical-align: top; }
th { background: #eef2f6; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #f2f4f7; padding: 0 2pt; border-radius: 2pt; }
img { display: block; max-width: 100%; max-height: 5.6in; width: auto; margin: 6pt auto 0; border: 1px solid #d5dbe2;
      break-inside: avoid; }
p:has(> img) { break-after: avoid; margin-bottom: 2pt; }   /* keep a screenshot with its caption */
blockquote { border-left: 4px solid #c07a12; background: #fbeedd; margin: 8pt 0; padding: 6pt 10pt; }
em { color: #55606e; }
hr { border: none; border-top: 1px solid #d5dbe2; margin: 14pt 0; }
"""


def find_chrome():
    for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(p).exists():
            return p
    return shutil.which("chrome") or shutil.which("google-chrome") or shutil.which("chromium")


def main():
    body = markdown.markdown(SRC.read_text(encoding="utf-8"), extensions=["tables"])
    HTML.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Group 8 Report</title>"
                    f"<style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
    chrome = find_chrome()
    if not chrome:
        sys.exit(f"Wrote {HTML.name}; Chrome not found, so open it in a browser and print to PDF.")
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, capture_output=True)
    print(f"Wrote {HTML.name} and {PDF.name}")


if __name__ == "__main__":
    main()
