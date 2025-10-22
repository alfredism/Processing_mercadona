import logging
import re
import pandas as pd
from PyPDF2 import PdfReader
import unicodedata


logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s][%(levelname)s]: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("process_log.txt"),
        logging.StreamHandler()
    ]
)
def _norma(s: str) -> str:
    """Normalize string: remove accents, convert to ASCII and uppercase."""
    return unicodedata.normalize("NFKD", (s or "")).encode("ascii", "ignore").decode("ascii").upper()


def extract_invoice_data(pdf_path: str): 
    # """ 
    # Extracts invoice data from a PDF file.
    # You should take into account that there are apostrophes in Spanish to stress the word, like "turrón" or "jamón". You should remove the apostrophe and leave the word without it, for ecample, "turrón" will be "turron" and "jamón" in "jamon" 
    # In the structure of the pdf file, the first name is the "vendor", in this case you will see "Mercadona S.A.". The bigger part is the table with all the items, you can see that it starts with the heads of the table: 
    # "Descripción", "P.Unit" and "Importe" and we need to extract the values below that line. 
    # We need to extract the values in this way, the first one is a number and this is the "quantity". 
    # The second one is located in the "Descripción" column and this is the "item". 
    # The next one is the "P.Unit" meaning the "price unit of the item", as you can see not all the items have this "P.unit". 
    # And the last one is the "Importe" that is the price in euros. 
    # We have two exceptions: the first one is when in the pdf line only appears the word "PESCADO", in that case, we should go to the next line a the word that we will see is the "item" field, for example "LUBINA", and then we will go to the next line.
    # In this other line, we will have the first value is the field "quantity" such as "0,790 kg" but we will remove "kg" and the field "quantity" will become "0,790". 
    # The second value in this line is the "P.unit" field but in this case is the unit price en € per kg, so, we will have for example "9,75 €/kg", we will remove "€/kg" and we will save (9,75) in the field "P.unit".
    # The third value in this line is the "importe" unit, such as "7,70".
    # The second exception is when in the pdf line we have the first value "quantity" and the next value "item" but not any other more values in that line. In that situation, we should go to the next line.
    # In this line, we will have 3 values. The first value is the "quantity" such as "1,082 kg", we will remove "kg" so we will save in the qunatity field "1,08".
    # The second value is the "P.unit" field but in this case is the unit price en € per kg, so, we will have for example "2,90 €/kg", we will remove "€/kg" and we will save (2,90) in the field "P.unit".
    # The third value in this line is the "importe" unit, such as "3,14".
    # I am going to need yout help to tackle these two exceptions, I would like you to fix this function if you see any error.
    # Args:
    #     pdf_path (str): The path to the PDF file.

    # Returns:
    #     pd.DataFrame: A DataFrame containing the extracted invoice data.
    # """
    logger.info("Estoy en extract_invoice_data")
    
    try:
        with open(pdf_path, "rb") as f:
            reader = PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
        
        lines_text = text.split('\n')
        vendor = lines_text[0].split(',')[0].strip() if lines_text else "Unknown"

        date_match = re.search(r"(\d{2}/\d{2}/\d{4})", text)
        if not date_match:
            date_match = re.search(r"(\d{2}\.\d{2}\.\d{4})", text)
            if not date_match:
                return pd.DataFrame()
            date = date_match.group(1).replace('.', '/')
        else:
            date = date_match.group(1)

        day, month, year = date.split("/")

        # try:
        #     items_text = text.split("Descripción")[1].split("TOTAL")[0]
        # except IndexError:
        #     try:
        #         items_text = text.split("FACTURA SIMPLIFICADA")[1].split("TOTAL")[0]
        #     except IndexError:
        #         return pd.DataFrame()

        items_text = ""
        if "Descripción" in text:
            items_text = text.split("Descripción")[1].split("TOTAL")[0]
        elif "FACTURA SIMPLIFICADA" in text:
            items_text = text.split("FACTURA SIMPLIFICADA")[1].split("TOTAL")[0]
        else:
            logger.warning(f"Could not find items section in {pdf_path}")
            return pd.DataFrame()

        lines = items_text.strip().split("\n")
        data = []
        pescado_fruta = False

        for line in lines:
            # ...existing code...
            # logger.info("Esta es la linea del pdf %s", line)
            # logger.info("Esta es el booleande pescado_fruta %s", pescado_fruta)
            # ...existing code...
            # normalize line to handle case, accents and minor punctuation differences
            norm_line = _norma(line)
            logger.info("Esta es la linea normalizada %s", norm_line)
            #print(repr(line))

            skip_keywords = ("DESCRIPCION", "P. UNIT", "P UNIT", "PARKING", "IMPORTE", "ENTRADA", "SALIDA")
            if any(k in norm_line for k in skip_keywords):
                logger.info("Skipping marker line: %s", line)
                continue

            if "PESCADO" in line:
                pescado_fruta = True
                logger.info("EStoy en el PESCADO")
                logger.info("Esta es el boolean de pescado_fruta %s", pescado_fruta)
                continue
           
            parts = norm_line.strip().split()

            # In case Pescado, in the line next we have the name of the Pescado and save it in item_pescado_fruta

            if len(parts) < 4 and pescado_fruta is True:
                item_pescado_fruta = " ".join(parts)
                print("Estas son las partes: %s", parts)
                logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta)
                continue

            # Handle FRUTA exception, in this case we have the name of the Fruta alone, but in this format "1KAKI"
            # We separate 1 and KAKI that we save in item_pescado_fruta

            # if len(parts) < 2:
            #     pescado_fruta = True
            #     item_pescado_fruta_bruto = parts[0]
            #     print("Estas son las partes: %s", parts)
            #     logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta_bruto)
            #     match = re.match(r"^(\d+)(.*)", item_pescado_fruta_bruto)
            #     if match:
            #         item_pescado_fruta = match.group(2)
            #     logger.info("EStoy en la fruta")
            #     logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta)
            #     continue

            importe = parts[-1] 
            if not re.match(r"^\d+,\d+$", importe):
                pescado_fruta = True
                item_pescado_fruta_quantity = parts.copy()  # keep a modifiable copy
                print("Estas son las partes: %s", parts)
                logger.info("Esta es el item_pescado_fruta_quantity  %s", item_pescado_fruta_quantity )
                
                # operate on the first token (string), not on the whole list
                first_token = item_pescado_fruta_quantity[0] if item_pescado_fruta_quantity else ""
                
                #match = re.match(r"^(\d+)(.*)", first_token )
                match = re.match(r"^(\d+(?:[.,]\d+)?)(.*)", first_token)

                if match:
                    logger.info("estoy en el if del match")
                    remainder = match.group(2).strip()
                    logger.info("Este es el remainder %s", remainder)
                    if remainder:
                        logger.info("Estoy en el if del remainder %s", remainder)
                        # replace the token with the remainder (part of the item name)
                        item_pescado_fruta_quantity[0] = remainder
                    else:
                        logger.info("Estoy en el else del remainder")
                        # token was only the quantity, remove it
                        item_pescado_fruta_quantity.pop(0)

                # build a reasonable item name from available tokens
                if len(item_pescado_fruta_quantity) >= 2:
                    logger.info("Estoy en el if del len =2")
                    # prefer first two tokens as item name if present
                    item_pescado_fruta = " ".join(item_pescado_fruta_quantity[:2])
                else:
                    logger.info("Estoy en el else del len =2")
                    item_pescado_fruta = " ".join(item_pescado_fruta_quantity)

                # if match:
                #     logger.info("estoy en el if del match")
                #     item_pescado_fruta_quantity = match.group(2)
                #     item_pescado_fruta = item_pescado_fruta_quantity
                # if len(parts) > 1:
                #     logger.info("estoy en el if del len")
                #     item_pescado_fruta_quantity[0] = item_pescado_fruta
                #     item_pescado_fruta_quantity[1] = parts[1]
                #     item_pescado_fruta = " ".join(item_pescado_fruta_quantity)
                logger.info("EStoy en la fruta")
                logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta)
                continue
            
            p_unit = ""
            if len(parts) > 2 and re.match(r"^\d+,\d+$", parts[-2]):
                p_unit = parts[-2]
                item_parts = parts[:-2]
            else:
                item_parts = parts[:-1]

            if not item_parts:
                continue

            quantity_str = item_parts[0]
            # match = re.match(r"^(\d+)(.*)", quantity_str)
            # capture only the first digit in group 1, remainder (including further digits) in group 2
            match = re.match(r"^(\d)(.*)", quantity_str)
            if match:
                quantity_string = match.group(1)
                item_parts[0] = match.group(2)
                if not item_parts[0]:
                    item_parts.pop(0)
            else:
                # No leading quantity found — default to 1
                quantity_string = "1"
                quantity_string = match.group(1)
                item_parts[0] = match.group(2)
                if not item_parts[0]:
                    item_parts.pop(0)
            item = " ".join(item_parts)

            # normalize and convert quantity to float (handle comma decimal)
            try:
                quantity = float(str(quantity_string).replace(',', '.'))
            except (ValueError, TypeError):
                quantity = 1.0

            # if p_unit is empty and quantity is 1, set p_unit to importe

            if p_unit == "" and quantity == 1:
                p_unit = importe
                

            # in case of Pescado and FRUTA, we are going to have the same next line
            # where we get the quantity, p_unit and importe

            if len(parts) == 5 and pescado_fruta is True:
                logger.info("EStoy en la segunda excepcion de pescado y fruta")
                logger.info("Estoy en la linea %s", line)
                item = item_pescado_fruta
                quantity = parts[0]
                p_unit = parts[2]
                importe = parts[-1]
                pescado_fruta = False
                item_pescado_fruta = ""
                logger.info("Estos son los item, quantity, p_unit, import %s %s %s %s", item, quantity, p_unit, importe)
            category = "Unknown"
            data.append([vendor, year, month, day, quantity, item, category, p_unit, importe])

            logger.info("Estos son los item, quantity, p_unit, import %s %s %s %s", item, quantity, p_unit, importe)

        df = pd.DataFrame(data, columns=["vendor", "year", "month", "day", "quantity", "item", "category", "P.unit", "importe"])
        return df
    except Exception as e:
        logger.error("Error processing %s: %s", pdf_path, e)
        return pd.DataFrame()
    
if __name__ == "__main__":

    logger.info(" MCP server started on port")
    print(" MCP server started on port")

    pdf_path = "invoices/20241024 Mercadona 133,46 €.pdf"
    invoices_csv_filename = "invoices_data.csv"


    df = extract_invoice_data(pdf_path)

    logger.info("Saving data to %s", invoices_csv_filename)
    df.to_csv(invoices_csv_filename, index=False)
    logger.info("Data saved to %s", invoices_csv_filename)

