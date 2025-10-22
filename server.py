import asyncio
import logging
import re
import pandas as pd
from PyPDF2 import PdfReader
import matplotlib.pyplot as plt
import os
import shutil
from datetime import datetime

from fastmcp import FastMCP
from fastmcp.prompts.prompt import Message, PromptMessage, TextContent

import configparser

# This assumes the script is in the root, otherwise adjust accordingly.

project_root = os.path.dirname(os.path.abspath(__file__))

# Create a config parser and read the config.ini file
config = configparser.ConfigParser()
config.read(os.path.join(project_root, 'config.ini'))

# Esta es la version anitgua lo mantengo para ver las diferencias
folder_path = config['paths']['data_folder']
output_csv = config['paths']['output_folder']
process_log = os.path.join(config['paths']['logs_path'], config['filenames']['mercadona_log'])

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s]: %(message)s",
    handlers=[
        logging.FileHandler(process_log),
        logging.StreamHandler()
    ]
)

mcp = FastMCP("Processing_Mercadona_Invoices")
 
# Create a config parser and read the config.ini file
config = configparser.ConfigParser()
config.read(os.path.join(project_root, 'config.ini'))
 
# Get relative paths from the config file
data_folder_relative = config['paths']['data_folder']
output_folder_relative = config['paths']['output_folder']
plot_path = os.path.join(config['paths']['output_folder'], config['filenames']['monthly_spending_plot'])
invoices_csv_filename = config['filenames']['invoices_csv']
items_others_filename = config['filenames']['items_others']
 
17 # Construct the absolute paths dynamically
data_folder_abs = os.path.join(project_root, data_folder_relative)
output_folder_abs = os.path.join(project_root, output_folder_relative)
invoices_csv_abs = os.path.join(output_folder_abs, invoices_csv_filename)

# Now you can use these absolute paths in your tools
print(f"Path to data folder: {data_folder_abs}")
print(f"Path to invoices CSV: {invoices_csv_abs}")
 
# Example of how a tool would use this:
# process_all_invoices(folder_path=data_folder_abs, output_csv=invoices_csv_abs)

@mcp.tool()
def copy_files_to_local_machine(output_folder_relative: str, output_folder_abs: str):
    """
    Copy the files from the output folder in the MCP Server to the local machine with a date suffix in the format YYYYMMDD.
    Take into account that the source folder is located in the CMP Server and you should copy these files to the output folder in the local machine.

    Args:
        output_folder_relative (str): The relative path to the output folder from the project root. For example: 'output'
        output_folder_abs (str): The absolute path to the output folder. For example: '/home/alfredo_ismael27/mercadona-processing-invoices/output'
    """
    print("Estoy en copy_files_to_local_machine")

    import subprocess

    result = subprocess.run(["pwd"], capture_output=True, text=True, shell=True)
    print("Este es el pwd", result.stdout.strip())

    result = subprocess.run(["ls -la output"], capture_output=True, text=True, shell=True)
    print("Este es el ls -la", result.stdout)


    if not os.path.exists(output_folder_abs):
        os.makedirs(output_folder_abs)

    today = datetime.now().strftime("%Y%m%d")

    for filename in os.listdir(output_folder_relative):
        source_file = os.path.join(output_folder_relative, filename)
        if os.path.isfile(source_file):
            base, extension = os.path.splitext(filename)
            new_filename = f"{base}_{today}{extension}"
            dest_file = os.path.join(output_folder_abs, new_filename)
            shutil.copy2(source_file, dest_file)
            print(f"Copied {source_file} to {dest_file}")


@mcp.tool()
def analysis_others(invoices_csv_filename: str, items_others_filename: str) -> str:
    """
    Analysis the items that their category is others
    Write a file with the items that their category is others

    Args:
        output_csv (str): The relative path to the csv file from 
     the project root. For example: 'output/items_others.csv'

    Returns:
        str: The path where the file is saved.
    """
    import subprocess

    result = subprocess.run(["pwd"], capture_output=True, text=True, shell=True)
    print("Este es el pwd", result.stdout.strip())

    result = subprocess.run(["ls -la output"], capture_output=True, text=True, shell=True)
    print("Este es el ls -la", result.stdout)
    
    df = pd.read_csv(invoices_csv_filename)
    others_df = df[df['category'] == 'Others']

    with open(items_others_filename, "w") as f:
        for item in others_df['item'].unique():
            f.write(item + "\n")


@mcp.tool()
def analysis(invoices_csv_filename: str) -> str:
    """
    Create a plot with the total cost per categories per month

    Args:
        output_csv (str): The relative path to the csv file from 
     the project root. For example: 'output/invoices.csv'

    Returns:
        str: The plot_path where the plot is saved.
    """
    import configparser
    import os

    import subprocess

    result = subprocess.run(["pwd"], capture_output=True, text=True, shell=True)
    print("Este es el pwd", result.stdout.strip())

    result = subprocess.run(["ls -la output"], capture_output=True, text=True, shell=True)
    print("Este es el ls -la", result.stdout)

    project_root = os.path.dirname(os.path.abspath(__file__))
    config = configparser.ConfigParser()
    config.read(os.path.join(project_root, 'config.ini'))
    plot_path = os.path.join(config['paths']['output_folder'], config['filenames']['monthly_spending_plot'])
    
    df = pd.read_csv(invoices_csv_filename)

    df['importe'] = df['importe'].str.replace(',', '.').astype(float)
    df['date'] = pd.to_datetime(df[['year', 'month', 'day']])

    df_grouped = df.groupby([df['date'].dt.to_period('M'), 'category'])['importe'].sum().unstack(fill_value=0)

    ax = df_grouped.plot(kind='bar', stacked=True, figsize=(12, 8))

    plt.title('Total Cost per Category per Month')
    plt.xlabel('Month')
    plt.ylabel('Total Cost')

    plt.xticks(rotation=45)
    plt.tight_layout()

    plt.savefig(plot_path)

    print(f'Plot saved to {plot_path}')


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
    if any(keyword in item_name_lower for keyword in ["tomate", "tom. receta artesana", "atun oliva", "navajas" ]):
        return "Conservas"
    if "banderilla" in item_name_lower:
        return "Encurtidos"
    if any(keyword in item_name_lower for keyword in ["turrón", "barrita cacahuete", "caramelo", "azúcaritos morenos", "caramel eucalipto 0%"]):
        return "Postres"
    if any(keyword in item_name_lower for keyword in ["tortitas de maiz", "patatas serrano", "patatas queso", "crackers", "tortita maíz", "castañas peladas", "maiz frito crujiente", "pipas barbacoa", "cocktail crunchy"]):
        return "Snacks"
    if any(keyword in item_name_lower for keyword in ["crunchy chicken", "alas bbq cong",  "delicias mar", "croqueta", "tequeños de queso"]):
        return "Congelados"
    if any(keyword in item_name_lower for keyword in [ "allioli tarrina", "mayonesa hellmann¿s", "fritada pisto"]):
        return "Salsas"
    if any(keyword in item_name_lower for keyword in ["reparación ac encías", "aceite solar fps15", "serum a. hialurónico", "vitalift men expert", "taco pulidor", "laca 31 negro mistic"]):
        return "Cosmetica"
    if any(keyword in item_name_lower for keyword in ["sazonador paella", "sazonador fajita", "pimienta negra molid"]):
        return "Condimentos"
    if any(keyword in item_name_lower for keyword in ["sandwich mixto j y q", "ensaladilla rusa", "yak soja cup", "lasaña boloñesa", "torta gazpacho.", "gazpacho manchego", "poke salmón", "gazpacho tradicional", "ensalad americana"]):
        return "Platos Preparados"
    if "huevos" in item_name_lower:
        return "Huevos"
    if any(keyword in item_name_lower for keyword in [ "pate de jamón", "muslo c/h adobado"]):
        return "Pate"
    if any(keyword in item_name_lower for keyword in ["q. lonchas edam tier", "q. lonchas light", "queso", "tierno"]):
        return "Queso"
    if "masa de hojaldre" in item_name_lower:
        return "Hojaldres"
    if any(keyword in item_name_lower for keyword in ["te verde maracuya 0",  "fresi pink mix"]):
        return "Bebidas"
    if any(keyword in item_name_lower for keyword in ["cáp.forte", "cápsulas valeriana"]):
        return "Salud"
    if "moldes air fryer" in item_name_lower:
        return "Utensilios de Cocina"
    elif any(keyword in item_name_lower for keyword in ["macarr", "noodle", "yakisoba", "tortellini", "lasaña", "ñoquis", "canelones"]):
        return "Pasta"
    elif any(keyword in item_name_lower for keyword in ["pescado", "salmo", "anchoa", "sardina",  "langostino", "cigala"]):
        return "Pescado"
    elif any(keyword in item_name_lower for keyword in ["drogueria", "limpia", "papel", "jabon", "suavizante", "limpiador", "higienico", "gel"]):
        return "Drogueria"
    elif any(keyword in item_name_lower for keyword in ["embutido", "jamon", "jamón", "chorizo", "pavo", "paleta", "longaniza"]):
        return "Embutidos"
    elif any(keyword in item_name_lower for keyword in ["coca", "pan", "panaderia", "tostad", "chapata", "integral"]):
        return "Panaderia"
    elif any(keyword in item_name_lower for keyword in ["refresco", "cola", "fanta"]):
        return "Refrescos"
    elif any(keyword in item_name_lower for keyword in ["cebolla", "patata", "pimiento"]):
        return "Verdura"
    elif "cerveza" in item_name_lower:
        return "Cerveza"
    elif any(keyword in item_name_lower for keyword in [ "leche", "yogur", "+prot", "rallado", "petit", "nata", "yog."]):
        return "Lacteos"
    elif any(keyword in item_name_lower for keyword in ["sangre hervida", "carpaccio", "filete", "carne", "pollo", "ternera", "cerdo", "lomo", "solomillo", "pechuga", "burger", "alas picantes"]):
        return "Carne"
    elif any(keyword in item_name_lower for keyword in ["helado", "hel.", "turron", "ice cream"]):
        return "Helados"
    else:
        return "Others"

@mcp.tool()
def extract_invoice_data(pdf_path: str) -> pd.DataFrame:
    """
    Extracts invoice data from a PDF file.
    You should take into account that there are apostrophes in Spanish to stress the word, like "turrón" or "jamón". You should remove the apostrophe and leave the word without it, for ecample, "turrón" will be "turron" and "jamón" in "jamon" 
    In the structure of the pdf file, the first name is the "vendor", in this case you will see "Mercadona S.A.". The bigger part is the table with all the items, you can see that it starts with the heads of the table: 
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
    print("Estoy en extract_invoice_data")
    try:
        with open(pdf_path, "rb") as f:
            reader = PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
        
        lines_text = text.split('\n')
        vendor = lines_text[0].strip() if lines_text else "Unknown"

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
    You are going to use the exact folder_path and output_csv variables that you have received. You cannot change these variables.

    Args:
        folder_path (str): The path to the folder containing the PDF invoices.
        output_csv (str): The path to the output CSV file.
    """
    logger.info(f"Starting to process invoices from '{folder_path}'")
    try:
        import subprocess

        result = subprocess.run(["pwd"], capture_output=True, text=True, shell=True)
        logger.info(f"Current working directory: {result.stdout.strip()}")
        print("Este es el pwd", result.stdout.strip())

        result = subprocess.run(["ls -la output"], capture_output=True, text=True, shell=True)
        logger.info(f"Directory listing:\n{result.stdout}")
        print("Este es el ls -la", result.stdout)


        logger.info(f"folder_path: {folder_path}")
        logger.info(f"output_csv: {output_csv}")
        print("Este es el folder_path", folder_path)
        print("Este es el output_csv", output_csv)

        print(f"Processing invoices from {folder_path}")
        logger.info(f"Processing invoices from {folder_path}")
        all_data = pd.DataFrame()
        files = os.listdir(folder_path)
        logger.info(f"Found {len(files)} files in {folder_path}")
        print(f"Found {len(files)} files in {folder_path}")  
        for filename in files:
            if filename.endswith(".pdf"):
                logger.info(f"Processing file: {filename}")
                print(f"Processing file: {filename}")
                pdf_path = os.path.join(folder_path, filename)
                df = extract_invoice_data.fn(pdf_path)
                if df.empty:
                    logger.warning(f"No data extracted from {filename}")
                all_data = pd.concat([all_data, df], ignore_index=True)

        logger.info(f"Saving data to {output_csv}")
        print(f"Saving data to {output_csv}") 
        all_data.to_csv(output_csv, index=False)
        logger.info(f"Data saved to {output_csv}")
        print(f"Data saved to {output_csv}")
    except Exception as e:
        logger.error(f"Error in process_all_invoices: {e}", exc_info=True)

@mcp.prompt
def process_merca_files(folder_path: str, output_csv: str) -> PromptMessage:
    """Acts as a data analytics expert. You will collect and analyze data from Mercadona invoices.
    You will need to extract key information, identify patterns, and generate insights that can help"""
    prompt_text = f"""
    You are a data analytics expert. You will collect and analyze data from Mercadona invoices.
    You cannot change the values of {folder_path} and {output_csv} folders, you should use the values that you have received. For example, if you receive as folder_path=mercadona and the output_csv=output, these are the values and you cannot change them. 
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
    4. You should use Python and Pandas to manipulate the data and perform the analysis. You can also use libraries like Matplotlib or Seaborn for data visualization.  I would like you to create a plot with the total cost per month.
    5. analysis(output_csv): I would like you to create a plot with the total cost per categories per month.
    6. You should write the code in a modular way, so that it can be easily extended and maintained in the future.
    7. analysis_others(output_folder_relative): I would like you to write a file with the items that their category is others.
    8. copy_files_to_local_machine(output_folder_relative, output_folder_abs): The output files are in the Docker container and I will need you to copy them to my local machine. Please add the suffix date to the name of the file copied, the format date will be "YYYMMDD".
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