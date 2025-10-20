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
import json

# This assumes the script is in the root, otherwise adjust accordingly.

project_root = os.path.dirname(os.path.abspath(__file__))

# Load categories from JSON file
with open("categories.json", 'r') as f:
    CATEGORIES = json.load(f)

# Create a config parser and read the config.ini file
config = configparser.ConfigParser()
config.read(os.path.join(project_root, 'config.ini'))

# Obtenemos la fecha de cuando se lanza para añadirlo al nombre del archivo
today = datetime.now().strftime("%Y%m%d")

# Configramos las folders
folder_path = config['paths']['data_folder']
output_folder = config['paths']['output_folder']
error_folder = config['paths']['error_folder']

process_log_abs = os.path.join(config['paths']['logs_path'], config['filenames']['mercadona_log'])

base, extension = os.path.splitext(process_log_abs)
process_log = f"{base}_{today}{extension}"

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s][%(levelname)s]: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(process_log),
        logging.StreamHandler()
    ]
)

logger.info(f"Path to the process log: {process_log}")

mcp = FastMCP("Processing_Mercadona_Invoices")

 
# Get the paths 
plot_path = os.path.join(config['paths']['output_folder'], config['filenames']['monthly_spending_plot'])
invoices_csv_filename = os.path.join(config['paths']['output_folder'],config['filenames']['invoices_csv'])


# Get the items others filename with config.ini
items_others_filename_abs = config['filenames']['items_others']
base, extension = os.path.splitext(items_others_filename_abs)
items_others_filename_relative = f"{base}_{today}{extension}"
items_others_filename = os.path.join(output_folder, items_others_filename_relative)

# Get the invalidad rows  with config.ini
invalid_rows_abs = config['filenames']['invalid_rows']
base, extension = os.path.splitext(invalid_rows_abs)
invalid_rows_relative = f"{base}_{today}{extension}"
invalid_rows_path = os.path.join(error_folder, invalid_rows_relative)

# Get the cleaned_csv  with config.ini
cleaned_csv_abs = config['filenames']['cleaned_csv']
base, extension = os.path.splitext(cleaned_csv_abs)
cleaned_csv_relative = f"{base}_{today}{extension}"
cleaned_csv_path = os.path.join(error_folder, cleaned_csv_relative)


# Get the tracking and categories month total 
tracking_filename = os.path.join(config['paths']['tracking_folder'],config['filenames']['tracking_file'])
categories_month_total_filename = os.path.join(config['paths']['output_folder'],config['filenames']['sum_cost_categories_month'])
 
# Now you can use these absolute paths in your tools
logger.info(f"Path to folder_path: {folder_path}")
logger.info(f"Path to output_folder: {output_folder}")
logger.info(f"Path to invoices_csv_filename: {invoices_csv_filename}")
logger.info(f"Path to tracking_filename: {tracking_filename}")
logger.info(f"Path to categories_month_total_filename: {categories_month_total_filename}")
logger.info(f"Path to invalid_rows_path: {invalid_rows_path}")
logger.info(f"Path to cleaned_csv_path: {cleaned_csv_path}")

# Example of how a tool would use this:
# process_all_invoices(folder_path=data_folder_abs, invoices_csv_filename=invoices_csv_abs)

@mcp.tool()
def validate_invoice_data(invoices_csv_filename: str) -> str:
    """
    Validates the extracted invoice data.

    Args:
        invoices_csv_filename (str): The path to the input invoices CSV file.

    Returns:
        str: The path to the cleaned CSV file.
    """
    logger.info("Validating invoice data.")
    
    df = pd.read_csv(invoices_csv_filename)
    
    # 1. Convert 'importe' to numeric, handling comma decimals
    df['importe'] = df['importe'].str.replace(',', '.',).astype(float)

    # 1. Convert 'quantity' to numeric, handling comma decimals
    df['quantity'] = df['quantity'].str.replace(',', '.').astype(float)
   
    # 2. Check for positive 'quantity' and 'importe'
    invalid_rows = df[(df['quantity'] <= 0) | (df['importe'] <= 0)]
    
    # 3. Check for valid date ranges
    invalid_rows = pd.concat([invalid_rows, df[(df['month'] < 1) | (df['month'] > 12)]])
    invalid_rows = pd.concat([invalid_rows, df[(df['day'] < 1) | (df['day'] > 31)]])
    
    # 4. Check for missing critical values
    invalid_rows = pd.concat([invalid_rows, df[df['item'].isnull() | df['importe'].isnull()]])
    
    # 5. Check for valid categories
    valid_categories = list(CATEGORIES.keys()) + ['Others']
    invalid_rows = pd.concat([invalid_rows, df[~df['category'].isin(valid_categories)]])
    
    if not invalid_rows.empty:
        logger.warning(f"Found {len(invalid_rows)} invalid rows. Saving them to {invalid_rows_path}")
        invalid_rows.to_csv(invalid_rows_path, index=False)
        
        # Drop invalid rows from the main dataframe
        df.drop(invalid_rows.index, inplace=True)

    cleaned_csv_path = invoices_csv_filename.replace('.csv', '_cleaned.csv')
    df.to_csv(cleaned_csv_path, index=False)
    
    logger.info(f"Data validation complete. Cleaned data saved to {cleaned_csv_path}")
    
    return cleaned_csv_path

@mcp.tool()
def analysis(invoices_csv_filename: str) -> str:
    """
    Create a plot with the total cost per categories per month

    Args:
        invoices_csv_filename (str): The relative path to the csv file from 
     the project root. For example: 'output/invoices.csv'

    Returns:
        str: The plot_path where the plot is saved.
    """
    import configparser
    import os

    import subprocess

    logger.info("Estoy en analysis")
    
    df = pd.read_csv(invoices_csv_filename)

     # sanitize and convert 'importe' to numeric (handles commas, currency symbols, etc.)
    df['importe'] = pd.to_numeric(
        df['importe'].astype(str)
            .str.replace(',', '.', regex=False)
            .str.replace(r'[^\d\.-]', '', regex=True),
        errors='coerce'
    )
    # ensure year/month/day are numeric before building dates
    for col in ('year', 'month', 'day'):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(r'[^\d]', '', regex=True), errors='coerce')

    # build datetime (coerce invalid dates to NaT)
    df['date'] = pd.to_datetime(df[['year', 'month', 'day']], errors='coerce')

    # identify invalid rows (missing importe/date/category/quantity)
    invalid_mask = df['importe'].isna() | df['date'].isna()
    if 'quantity' in df.columns:
        invalid_mask |= df['quantity'].isna()
    if 'category' in df.columns:
        invalid_mask |= df['category'].isna()

    invalid_rows = df[invalid_mask]
    if not invalid_rows.empty:
        logger.warning("Found %d rows with invalid importe/date/quantity/category; saving to %s", len(invalid_rows), invalid_rows_path)
        invalid_rows.to_csv(invalid_rows_path, index=False)

    # keep only valid rows for grouping
    df_valid = df[~invalid_mask].copy()

    df_grouped = df_valid.groupby([df_valid['date'].dt.to_period('M'), 'category'])['importe'].sum().unstack(fill_value=0)

    ax = df_grouped.plot(kind='bar', stacked=True, figsize=(12, 8))

    # df['date'] = pd.to_datetime(df[['year', 'month', 'day']])

    # df_grouped = df.groupby([df['date'].dt.to_period('M'), 'category'])['importe'].sum().unstack(fill_value=0)

    # ax = df_grouped.plot(kind='bar', stacked=True, figsize=(12, 8))

    plt.title('Total Cost per Category per Month')
    plt.xlabel('Month')
    plt.ylabel('Total Cost')

    plt.xticks(rotation=45)
    plt.tight_layout()

    plt.savefig(plot_path)

    logger.info(f'Plot saved to {plot_path}')
    return plot_path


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
    for category, keywords in CATEGORIES.items():
        if any(keyword in item_name_lower for keyword in keywords):
            return category
    
    # If no category is found, log it and return "Others"
    logger.info(f"Path to item others: {items_others_filename}")
    mode = "a" if os.path.exists(items_others_filename) else "w"
    with open(items_others_filename, mode) as f:
        f.write(item_name_lower + "\n")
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
    We have two exceptions: the first one is when in the pdf line only appears the word "PESCADO", in that case, we should go to the next line a the word that we will see is the "item" field, for example "LUBINA", and then we will go to the next line.
    In this other line, we will have the first value is the field "quantity" such as "0,790 kg" but we will remove "kg" and the field "quantity" will become "0,790".
    The second value in this line is the "P.unit" field but in this case is the unit price en € per kg, so, we will have for example "9,75 €/kg", we will remove "€/kg" and we will save (9,75) in the field "P.unit".
    The third value in this line is the "importe" unit, such as "7,70".
    The second exception is when in the pdf line we have the first value "quantity" and the next value "item" but not any other more values in that line. In that situation, we should go to the next line.
    In this line, we will have 3 values. The first value is the "quantity" such as "1,082 kg", we will remove "kg" so we will save in the qunatity field "1,08".
    The second value is the "P.unit" field but in this case is the unit price en € per kg, so, we will have for example "2,90 €/kg", we will remove "€/kg" and we will save (2,90) in the field "P.unit".
    The third value in this line is the "importe" unit, such as "3,14".
    
    Args:
        pdf_path (str): The path to the PDF file.

    Returns:
        pd.DataFrame: A DataFrame containing the extracted invoice data.
    """
    logger.info(f"Processing invoice: {pdf_path}")
    try:
        with open(pdf_path, "rb") as f:
            reader = PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
        
        lines = text.split('\n')
        
        vendor = lines[0].split(',')[0].strip() if lines else "Unknown"
        
        date_match = re.search(r"(\d{2}/\d{2}/\d{4})", text)
        if not date_match:
            date_match = re.search(r"(\d{2}\.\d{2}\.\d{4})", text)
            if not date_match:
                return pd.DataFrame()
            date = date_match.group(1).replace('.', '/')
        else:
            date = date_match.group(1)

        day, month, year = date.split("/")

        items_text = ""
        if "Descripción" in text:
            items_text = text.split("Descripción")[1].split("TOTAL")[0]
        elif "FACTURA SIMPLIFICADA" in text:
            items_text = text.split("FACTURA SIMPLIFICADA")[1].split("TOTAL")[0]
        else:
            logger.warning(f"Could not find items section in {pdf_path}")
            return pd.DataFrame()

        lines = items_text.strip().split('\n')
        data = []
        pescado_fruta = False
        
        for line in lines:

            # Skip headers and empty lines
            if not line or "Descripción" in line or "P. Unit" in line or "Importe" in line:
                continue

            # Handle accent characters
            line = line.replace("Ã³", "o").replace("Ã¡", "a").replace("Ã©", "e").replace("Ã-", "i").replace("Ãº", "u")

            # Handle Pescado exception. We will have a line just with the word "PESCADO"
            if "PESCADO" in line:
                pescado_fruta = True
                logger.info("EStoy en el PESCADO")
                continue
           
            parts = line.strip().split()

            # In case Pescado, in the line next we have the name of the Pescado and save it in item_pescado_fruta

            if len(parts) < 2 and pescado_fruta is True:
                item_pescado_fruta = parts[0]
                logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta)
                continue

            # Handle FRUTA exception, in this case we have the name of the Fruta alone, but in this format "1KAKI"
            # We separate 1 and KAKI that we save in item_pescado_fruta

            if len(parts) < 2:
                pescado_fruta = True
                item_pescado_fruta_bruto = parts[0]
                print("Estas son las partes: %s", parts)
                logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta_bruto)
                match = re.match(r"^(\d+)(.*)", item_pescado_fruta_bruto)
                if match:
                    item_pescado_fruta = match.group(2)
                logger.info("EStoy en la fruta")
                logger.info("Esta es el item_pescado_fruta %s", item_pescado_fruta)
                continue

            # We get the importe that it is always the last part of the line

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
                logger.info("Actualizo p_unit con el importe para %s", item)

            # in case of Pescado and FRUTA, we are going to have the same next line
            # where we get the quantity, p_unit and importe

            if len(parts) == 5 and pescado_fruta is True:
                logger.info("EStoy en la segunda excepcion de pescado y fruta")
                item = item_pescado_fruta
                quantity = parts[0]
                p_unit = parts[2]
                importe = parts[-1]
                pescado_fruta = False
                item_pescado_fruta = ""
                logger.info("Estos son los item, quantity, p_unit, import %s %s %s %s", item, quantity, p_unit, importe)
                                
            category = categorize_item.fn(item)
            data.append([vendor, year, month, day, quantity, item, p_unit, category, importe])

            

        df = pd.DataFrame(data, columns=["vendor", "year", "month", "day", "quantity", "item", "category", "P.unit", "importe"])
        return df
    except Exception as e:
        logger.error(f"Error processing {pdf_path}: {e}", exc_info=True)
        return pd.DataFrame()

@mcp.tool()
def process_all_invoices(folder_path: str, invoices_csv_filename: str):
    """
    Processes all invoices in a folder and saves the data to a CSV file.
    You are going to use the exact folder_path and invoices_csv_filename variables that you have received. You cannot change these variables.

    Args:
        folder_path (str): The path to the folder containing the PDF invoices.
        invoices_csv_filename (str): The path to the output CSV file.
    """
    logger.info(f"Starting to process invoices from '{folder_path}'")
    try:
        import subprocess

        logger.info(f"folder_path: {folder_path}")
        logger.info(f"invoices_csv_filename: {invoices_csv_filename}")

        logger.info(f"Processing invoices from {folder_path}")
        all_data = pd.DataFrame()
        files = os.listdir(folder_path)
        logger.info(f"Found {len(files)} files in {folder_path}") 
        for filename in files:
            if filename.endswith(".pdf"):
                logger.info(f"Processing file: {filename}")
                mode = "a" if os.path.exists(tracking_filename) else "w"
                with open(tracking_filename, mode) as f:
                    f.write(filename + "\n")
                    logger.info(f"{filename} has been added to the tracking file")

                pdf_path = os.path.join(folder_path, filename)
                df = extract_invoice_data.fn(pdf_path)
                if df.empty:
                    logger.warning(f"No data extracted from {filename}")
                all_data = pd.concat([all_data, df], ignore_index=True)

        logger.info(f"Saving data to {invoices_csv_filename}")
        all_data.to_csv(invoices_csv_filename, index=False)
        logger.info(f"Data saved to {invoices_csv_filename}")

        # Validate the data
        cleaned_csv_path = validate_invoice_data.fn(invoices_csv_filename)
        logger.info(f"Cleaned data available at {cleaned_csv_path}")
    except Exception as e:
        logger.error(f"Error in process_all_invoices: {e}", exc_info=True)

@mcp.tool()
def calculate_cost_per_category_per_month(invoices_csv_filename: str, categories_month_total_filename: str) -> str:
    """
    Calculates the total cost per category per month and saves it to a CSV file.

    Args:
        invoices_csv_filename (str): The path to the input invoices CSV file.
        output_csv_filename (str): The path to save the output CSV file.

    Returns:
        str: The path to the saved CSV file.
    """
    logger.info("Calculating total cost per category per month.")
    logger.info(f"Path to categories_month_total_filename: {categories_month_total_filename}")
    
    df = pd.read_csv(invoices_csv_filename)

    # sanitize and convert 'importe' to numeric (handle commas, currency symbols, etc.)
    df['importe'] = pd.to_numeric(
        df['importe'].astype(str)
            .str.replace(',', '.', regex=False)           # comma -> dot
            .str.replace(r'[^\d\.-]', '', regex=True),    # remove non-numeric chars except dot/minus
        errors='coerce'
    )

    # ensure year/month/day are numeric so to_datetime works reliably
    df[['year', 'month', 'day']] = df[['year', 'month', 'day']].apply(
        lambda s: pd.to_numeric(s.astype(str).str.replace(r'[^\d]', '', regex=True), errors='coerce').astype('Int64')
    )

    # build date, drop rows with invalid dates or importe before grouping
    df['date'] = pd.to_datetime(df[['year', 'month', 'day']], errors='coerce')

    # warn / persist invalid rows if needed
    invalid_rows = df[df['importe'].isna() | df['date'].isna()]
    if not invalid_rows.empty:
        logger.warning("Found %d rows with invalid importe or date", len(invalid_rows))
        invalid_rows.to_csv(invalid_rows_path, index=False)

    # proceed with grouping using only valid rows
    df_valid = df.dropna(subset=['date', 'importe', 'category'])
    df_grouped = df_valid.groupby([df_valid['date'].dt.to_period('M'), 'category'])['importe'].sum().unstack(fill_value=0)


    # df['importe'] = df['importe'].str.replace(',', '.').astype(float)
    # df['date'] = pd.to_datetime(df[['year', 'month', 'day']])

    # df_grouped = df.groupby([df['date'].dt.to_period('M'), 'category'])['importe'].sum().unstack(fill_value=0)
    

    df_grouped.to_csv(categories_month_total_filename)
    
    logger.info(f"Saved monthly cost per category to {categories_month_total_filename}")
    return categories_month_total_filename

@mcp.prompt
def process_merca_files(folder_path: str, invoices_csv_filename: str) -> PromptMessage:
    """Acts as a data analytics expert. You will collect and analyze data from Mercadona invoices.
    You will need to extract key information, identify patterns, and generate insights that can help"""
    prompt_text = f"""
    You are a data analytics expert. You will collect and analyze data from Mercadona invoices.
    You cannot change the values of {folder_path} and {invoices_csv_filename} folders, you should use the values that you have received. For example, if you receive as folder_path=mercadona and the invoices_csv_filename=output, these are the values and you cannot change them. 
    Go through all the PDF files in the {folder_path} and extract the following information into a single table: `vendor`, `date`, `quantity`, `item`, `P.unit`, 'category',  and  `importe`.
    The 'vendor' column is the company which creates the invoice, in these cases is Mercadona.
    You should split the 'date' in three columns: 'year', 'month' and 'day'.
    The `item` column should contain the full description of each product.
    The 'category' column depends on the item value,  I would like you to categorize each item into one of the following  categories: Pizzas, Pasta, Pescado, Conservas, Cosmetica,  Drogueria, Embutidos, Panaderia, Refrescos, Cerveza, Lacteos, Carne, Ice Cream, and Others for anything that doesn't fit.
    Finally, write the resulting table to a CSV file at {invoices_csv_filename}.
    Make sure to handle any inconsistencies in the data, such as missing values or varying formats

    Once you have the data, you should identify patterns, and generate insights that can help
    drive business decisions. I am going to need your help to improve this process in the future. I would like you to suggest improvements to the code and the process and also new tools that could be useful to analyze this data.
    I am thinking to have a dashboard to visualize the data and get insights from it. I would like you to suggest improvements to the code and the process and also new tools that could be useful to analyze this data.
    Use the following tools to assist you in your analysis:
    1. extract_invoice_data(pdf_path): Extracts invoice data from a PDF file located at {folder_path}.
    2. categorize_item(item_name): Categorizes an item based on its name.
    3. process_all_invoices(folder_path, invoices_csv_filename): Processes all invoices in a folder and saves the data to a CSV file located at {invoices_csv_filename}.
    4. You should use Python and Pandas to manipulate the data and perform the analysis. You can also use libraries like Matplotlib or Seaborn for data visualization.  I would like you to create a plot with the total cost per month.
    5. analysis(invoices_csv_filename): I would like you to create a plot with the total cost per categories per month.
    6. calculate_cost_per_category_per_month(invoices_csv_filename, categories_month_total_filename).I would like to get the total cost per category and per month and write all those values to an csv file.
    7. You should write the code in a modular way, so that it can be easily extended and maintained in the future.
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