import pdfplumber
import docx
import io


def parse_resume(file):
    """
    Parses an uploaded resume file (PDF or DOCX) and returns its text content.
    """
    filename = file.filename
    text = ""

    if filename.endswith('.pdf'):
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                text += page.extract_text()

    elif filename.endswith('.docx'):
        # Read the file into memory
        file_stream = io.BytesIO(file.read())
        doc = docx.Document(file_stream)
        for para in doc.paragraphs:
            text += para.text + "\n"

    else:
        # Handle unsupported file types
        raise ValueError("Unsupported file type. Please upload a PDF or DOCX.")

    return text