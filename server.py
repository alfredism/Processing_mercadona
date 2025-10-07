import asyncio
import logging
import re
import pandas as pd
from PyPDF2 import PdfReader
import os

from fastmcp import FastMCP
from fastmcp.prompts.prompt import Message, PromptMessage, TextContent

logger = logging.getLogger(__name__)
logging.basicConfig(format="[%(levelname)s]: %(message)s", level=logging.INFO)

mcp = FastMCP("Processing_Mercadona_Invoices")


import configparser

config = configparser.ConfigParser()
config.read('config.ini')

folder_path = config['paths']['mercadona_folder']
output_csv = config['paths']['output_csv']

@mcp.tool()
def categorize_item(item_name: str) -> str:
    """
    Categorizes an item based on its name.

    Args:
        item_name (str): The name of the item.

    Returns:
        str: The category of the item.
    """
    item_name_lower = item_name.lower()
    if "pizza" in item_name_lower:
        return "Pizzas"
    if "tomate" in item_name_lower:
        return "Conservas"
    if "banderilla" in item_name_lower:
        return "Encurtidos"
    if any(keyword in item_name_lower for keyword in ["turrón", "barrita cacahuete", "caramelo", "azúcaritos morenos", "caramel eucalipto 0%"]):
        return "Postres"
    if any(keyword in item_name_lower for keyword in ["tortitas de maiz", "crackers espelta", "tortita maíz serrano", "maiz frito crujiente", "pipas barbacoa", "cocktail crunchy"]):
        return "Snacks"
    if any(keyword in item_name_lower for keyword in ["crunchy chicken", "alas bbq cong", "alas picantes", "delicias mar"]):
        return "Congelados"
    if any(keyword in item_name_lower for keyword in ["tom. receta artesana", "allioli tarrina", "mayonesa hellmann¿s", "fritada pisto"]):
        return "Salsas"
    if any(keyword in item_name_lower for keyword in ["reparación ac encías", "aceite solar fps15", "serum a. hialurónico", "vitalift men expert", "taco pulidor", "laca 31 negro mistic"]):
        return "Cosmetica"
    if any(keyword in item_name_lower for keyword in ["sazonador paella", "sazonador fajita", "pimienta negra molid"]):
        return "Condimentos"
    if any(keyword in item_name_lower for keyword in ["sandwich mixto j y q", "ensaladilla rusa", "lasaña boloñesa", "cocido", "torta gazpacho.", "gazpacho manchego", "poke salmón", "gazpacho tradicional"]):
        return "Platos Preparados"
    if "huevos" in item_name_lower:
        return "Huevos"
    if any(keyword in item_name_lower for keyword in ["jamón c fl pack 2", "carpaccio", "sangre hervida", "pate de jamón", "muslo c/h adobado"]):
        return "Carne"
    if any(keyword in item_name_lower for keyword in ["q. lonchas edam tier", "q. lonchas light"]):
        return "Queso"
    if "masa de hojaldre" in item_name_lower:
        return "Panaderia"
    if any(keyword in item_name_lower for keyword in ["te verde maracuya 0", "yak soja cup", "fresi pink mix"]):
        return "Bebidas"
    if "castañas peladas" in item_name_lower:
        return "Frutos Secos"
    if "moldes air fryer" in item_name_lower:
        return "Utensilios de Cocina"
    elif "pasta" in item_name_lower or "macarr" in item_name_lower or "noodle" in item_name_lower or "yakisoba" in item_name_lower or "tortellini" in item_name_lower or "lasaña" in item_name_lower or "ñoquis" in item_name_lower:
        return "Pasta"
    elif any(keyword in item_name_lower for keyword in ["pescado", "atun", "salmo", "anchoa", "sardina", "navajas", "langostino", "cigala"]):
        return "Pescado"
    elif any(keyword in item_name_lower for keyword in ["drogueria", "limpia", "papel", "jabon", "suavizante", "limpiador", "higienico"]):
        return "Drogueria"
    elif any(keyword in item_name_lower for keyword in ["embutido", "jamon", "chorizo", "pavo", "paleta"]):
        return "Embutidos"
    elif any(keyword in item_name_lower for keyword in ["coca", "pan", "panaderia", "tostad", "chapata", "integral"]):
        return "Panaderia"
    elif any(keyword in item_name_lower for keyword in ["refresco", "cola", "fanta"]):
        return "Refrescos"
    elif any(keyword in item_name_lower for keyword in ["cebolla", "patata"]):
        return "Verdura"
    elif "cerveza" in item_name_lower:
        return "Cerveza"
    elif any(keyword in item_name_lower for keyword in ["tierno", "leche", "yogur", "queso", "+prot", "rallado", "petit"]):
        return "Lacteos"
    elif any(keyword in item_name_lower for keyword in ["carpacio", "filete", "carne", "pollo", "ternera", "cerdo", "lomo", "solomillo", "pechuga", "burger", "longaniza", "croqueta", "canelones"]):
        return "Carne"
    elif any(keyword in item_name_lower for keyword in ["helado", "hel.", "turron", "ice cream"]):
        return "Ice Cream"
    else:
        return "Others"

@mcp.tool()
def extract_invoice_data(pdf_path: str) -> pd.DataFrame:
    """
    Extracts invoice data from a PDF file.
    You should take into account that there are apostrophes in Spanish to stress the word, like "turrón" or "jamón". You should remove the apostrophe and leave the word without it, for ecample, "turrón" will be "turron" and "jamón" in "jamon" 
    In the structure of the pdf file, the bigger part is the table with all the items, you can see that it starts with the heads of the table: 
    "Descripción", "P.Unit" and "Importe" and we need to extract the values below that line. 
    We need to extract the values in this way, the first one is a number and this is the "quantity". 
    The second one is located in the "Descripción" column and this is the "item". 
    The next one is the "P.Unit" meaning the "price unit of the item", as you can see not all the items have this "P.unit". 
    And the last one is the "Importe" that is the price in euros. 

    Args:
        pdf_path (str): The path to the PDF file.

    Returns:
        pd.DataFrame: A DataFrame containing the extracted invoice data.
    """
    try:
        with open(pdf_path, "rb") as f:
            reader = PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()

        vendor = "Mercadona"
        date_match = re.search(r"(\d{2}/\d{2}/\d{4})", text)
        if not date_match:
            date_match = re.search(r"(\d{2}\.\d{2}\.\d{4})", text)
            if not date_match:
                return pd.DataFrame()
            date = date_match.group(1).replace('.', '/')
        else:
            date = date_match.group(1)

        day, month, year = date.split("/")

        try:
            items_text = text.split("Descripción")[1].split("TOTAL")[0]
        except IndexError:
            try:
                items_text = text.split("FACTURA SIMPLIFICADA")[1].split("TOTAL")[0]
            except IndexError:
                return pd.DataFrame()

        lines = items_text.strip().split("\n")
        data = []

        for line in lines:
            if "Descripción" in line or "P. Unit" in line or "Importe" in line or "€/kg" in line:
                continue

            parts = line.strip().split()
            if len(parts) < 2:
                continue

            importe = parts[-1]
            if not re.match(r"^\d+,\d+$", importe):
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
            match = re.match(r"^(\d+)(.*)", quantity_str)
            if match:
                quantity = match.group(1)
                item_parts[0] = match.group(2)
                if not item_parts[0]:
                    item_parts.pop(0)
            else:
                quantity = "1"

            item = " ".join(item_parts)
            item = item.replace("Ã³", "o").replace("Ã¡", "a").replace("Ã©", "e").replace("Ã-", "i").replace("Ãº", "u")
            
            category = categorize_item.fn(item)
            data.append([vendor, year, month, day, quantity, item, p_unit, category, importe])

        df = pd.DataFrame(data, columns=["vendor", "year", "month", "day", "quantity", "item", "P.unit", "category", "importe"])
        return df
    except Exception as e:
        print(f"Error processing {pdf_path}: {e}")
        return pd.DataFrame()

@mcp.tool()
def process_all_invoices(folder_path: str, output_csv: str):
    """
    Processes all invoices in a folder and saves the data to a CSV file.

    Args:
        folder_path (str): The path to the folder containing the PDF invoices.
        output_csv (str): The path to the output CSV file.
    """
    all_data = pd.DataFrame()
    for filename in os.listdir(folder_path):
        if filename.endswith(".pdf"):
            pdf_path = os.path.join(folder_path, filename)
            df = extract_invoice_data.fn(pdf_path)
            all_data = pd.concat([all_data, df], ignore_index=True)

    all_data.to_csv(output_csv, index=False)
    print(f"Data saved to {output_csv}")

@mcp.prompt
def process_merca_files(folder_path: str, output_csv: str) -> PromptMessage:
    """Acts as a data analytics expert. You will collect and analyze data from Mercadona invoices.
    You will need to extract key information, identify patterns, and generate insights that can help"""
    prompt_text = f"""
    You are a data analytics expert. You will collect and analyze data from Mercadona invoices.
    Go through all the PDF files in the {folder_path} and extract the following information into a single table: `vendor`, `date`, `quantity`, `item`, `P.unit`, 'category',  and  `importe`.
    The 'vendor' column is the company which creates the invoice, in these cases is Mercadona.
    You should split the 'date' in three columns: 'year', 'month' and 'day'.
    The `item` column should contain the full description of each product.
    The 'category' column depends on the item value,  I would like you to categorize each item into one of the following  categories: Pizzas, Pasta, Pescado, Conservas, Cosmetica,  Drogueria, Embutidos, Panaderia, Refrescos, Cerveza, Lacteos, Carne, Ice Cream, and Others for anything that doesn't fit.
    Finally, write the resulting table to a CSV file at {output_csv}.
    Make sure to handle any inconsistencies in the data, such as missing values or varying formats

    Once you have the data, you should identify patterns, and generate insights that can help
    drive business decisions. I am going to need your help to improve this process in the future. I would like you to suggest improvements to the code and the process and also new tools that could be useful to analyze this data.
    I am thinking to have a dashboard to visualize the data and get insights from it. I would like you to suggest improvements to the code and the process and also new tools that could be useful to analyze this data.
    Use the following tools to assist you in your analysis:
    1. extract_invoice_data(pdf_path): Extracts invoice data from a PDF file located at {folder_path}.
    2. categorize_item(item_name): Categorizes an item based on its name.
    3. process_all_invoices(folder_path, output_csv): Processes all invoices in a folder and saves the data to a CSV file located at {output_csv}.
    4. You should use Python and Pandas to manipulate the data and perform the analysis. You can also use libraries like Matplotlib or Seaborn for data visualization.  I would like you to create a dashboard to visualize the data and get insights from it.
    5. I would like you to create a plot with the total cost per categories per month.
    6. You should write the code in a modular way, so that it can be easily extended and maintained in the future.
    """
    return PromptMessage(role="user", content=TextContent(type="text", text=prompt_text))
if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    logger.info(f"🚀 MCP server started on port {port}")
    asyncio.run(
        mcp.run_async(
            transport="http",
            host="0.0.0.0",
            port=port,
        )
    )