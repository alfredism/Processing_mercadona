
from pdf2image import convert_from_path
import pytesseract
from PIL import Image

def extract_text_from_pdf(pdf_path):
    """
    Extracts text from a PDF file using OCR.

    Args:
        pdf_path (str): The path to the PDF file.

    Returns:
        list: A list of strings, where each string is the extracted text from a page.
    """
    try:
        images = convert_from_path(pdf_path)
        extracted_text = []
        for i, image in enumerate(images):
            print(f"Processing page {i+1}...")
            text = pytesseract.image_to_string(image, lang='spa')
            extracted_text.append(text)
        return extracted_text
    except Exception as e:
        print(f"An error occurred: {e}")
        return None

if __name__ == '__main__':
    # IMPORTANT: Replace this with the actual path to one of your PDF invoices.
    # For example: pdf_invoice_path = "/mount/invoices/mercadona/your_invoice.pdf"
    pdf_invoice_path = "/mount/invoices/mercadona/2021-05-25_MERCADONA_1621939374.pdf"
    
    if pdf_invoice_path:
        text_from_pdf = extract_text_from_pdf(pdf_invoice_path)
        if text_from_pdf:
            for page_num, page_text in enumerate(text_from_pdf):
                print(f"--- Page {page_num+1} Text ---")
                print(page_text)
    else:
        print("Please update the 'pdf_invoice_path' variable with the path to your PDF file.")
