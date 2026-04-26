import sys
import os

def extract_with_pymupdf():
    try:
        import fitz
        for filename in ["PRD 1.pdf", "PRD 2.pdf"]:
            doc = fitz.open(filename)
            text = ""
            for page in doc:
                text += page.get_text()
            outfile = filename.replace(".pdf", "_text.txt")
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Extracted {filename} -> {outfile} ({len(text)} chars)")
        return True
    except Exception as e:
        print(f"PyMuPDF failed: {e}")
        return False

def extract_with_pdfplumber():
    try:
        import pdfplumber
        for filename in ["PRD 1.pdf", "PRD 2.pdf"]:
            with pdfplumber.open(filename) as pdf:
                text = ""
                for page in pdf.pages:
                    t = page.extract_text()
                    if t:
                        text += t + "\n"
            outfile = filename.replace(".pdf", "_text.txt")
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Extracted {filename} -> {outfile} ({len(text)} chars)")
        return True
    except Exception as e:
        print(f"pdfplumber failed: {e}")
        return False

def extract_with_pypdf2():
    try:
        import PyPDF2
        for filename in ["PRD 1.pdf", "PRD 2.pdf"]:
            with open(filename, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() or ""
            outfile = filename.replace(".pdf", "_text.txt")
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Extracted {filename} -> {outfile} ({len(text)} chars)")
        return True
    except Exception as e:
        print(f"PyPDF2 failed: {e}")
        return False

def extract_with_pypdf():
    try:
        import pypdf
        for filename in ["PRD 1.pdf", "PRD 2.pdf"]:
            with open(filename, "rb") as f:
                reader = pypdf.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() or ""
            outfile = filename.replace(".pdf", "_text.txt")
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Extracted {filename} -> {outfile} ({len(text)} chars)")
        return True
    except Exception as e:
        print(f"pypdf failed: {e}")
        return False

print("Trying extraction methods...")
if not extract_with_pymupdf():
    if not extract_with_pdfplumber():
        if not extract_with_pypdf():
            extract_with_pypdf2()

print("Done!")
