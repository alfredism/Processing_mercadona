import os
import pandas as pd
from datetime import datetime

# IMPORTANT:
# This function is provided as a Python code string for you to use in your
# local Python environment. You will need to ensure 'pandas' is installed
# (`pip install pandas`).
#
# The calls to 'default_api.extract_invoice_data' and
# 'default_api.categorize_item' are placeholders. In your actual script,
# you would replace these comments with the actual tool calls, ensuring
# you handle their return values correctly.
#
# For example, if you have a 'default_api' object available:
# extracted_data_raw = default_api.extract_invoice_data(pdf_path=pdf_path)
# category_result = default_api.categorize_item(item_name=item_name)


def process_invoices_incrementally(
    folder_path: str,
    invoices_csv_filename: str,
    processed_log_filename: str
):
    """
    Processes new PDF invoices incrementally, extracts data, categorizes items,
    and appends to a main CSV file.

    Args:
        folder_path (str): The absolute path to the folder containing PDF invoices.
        invoices_csv_filename (str): The absolute path to the main output CSV file.
        processed_log_filename (str): The absolute path to the log file storing
                                      paths of already processed invoices.
    """
    print(f"[{datetime.now()}] Starting incremental processing for folder: {folder_path}")

    # --- 1. Load already processed file paths ---
    processed_files = set()
    if os.path.exists(processed_log_filename):
        try:
            with open(processed_log_filename, 'r') as f:
                for line in f:
                    processed_files.add(line.strip())
            print(f"[{datetime.now()}] Loaded {len(processed_files)} previously processed files from log.")
        except Exception as e:
            print(f"[{datetime.now()}] Error reading processed log file: {e}. Starting fresh.")
            processed_files = set()
    else:
        print(f"[{datetime.now()}] No processed files log found at {processed_log_filename}. Starting fresh.")

    # --- 2. Find all PDF files in the folder ---
    all_pdf_files = []
    for root, _, files in os.walk(folder_path):
        for file in files:
            if file.lower().endswith('.pdf'):
                all_pdf_files.append(os.path.join(root, file))
    print(f"[{datetime.now()}] Found {len(all_pdf_files)} PDF files in the invoice folder.")

    new_data_frames = []
    newly_processed_paths = []

    # --- 3. Process only new files ---
    for pdf_path in sorted(all_pdf_files): # Sort for consistent processing order
        if pdf_path not in processed_files:
            print(f"[{datetime.now()}] Processing new invoice: {pdf_path}")
            try:
                # --- INTEGRATE default_api.extract_invoice_data HERE ---
                # Example:
                # extracted_df_raw = default_api.extract_invoice_data(pdf_path=pdf_path)
                # if extracted_df_raw and not extracted_df_raw.empty:
                #     extracted_data = pd.DataFrame(extracted_df_raw)
                # else:
                #     extracted_data = pd.DataFrame() # Ensure it's an empty DataFrame if no data

                # Placeholder for extracted data (replace with actual tool output)
                # Assuming default_api.extract_invoice_data returns a DataFrame or dict convertible to DataFrame
                extracted_data = pd.DataFrame({
                    'vendor': ['Mercadona'],
                    'date': ['2023-01-15'],
                    'quantity': [1.0],
                    'item': ['LECHE SEMIDESNATADA'],
                    'P.unit': [0.85],
                    'importe': [0.85]
                })
                # End Placeholder

                if not extracted_data.empty:
                    # Ensure 'date' column is datetime type for splitting
                    if 'date' in extracted_data.columns:
                        extracted_data['date'] = pd.to_datetime(extracted_data['date'], errors='coerce')
                        extracted_data['year'] = extracted_data['date'].dt.year
                        extracted_data['month'] = extracted_data['date'].dt.month
                        extracted_data['day'] = extracted_data['date'].dt.day
                        extracted_data.drop(columns=['date'], inplace=True)
                    else:
                        print(f"[{datetime.now()}] Warning: 'date' column not found in {pdf_path}. Skipping date split.")
                        extracted_data['year'] = None
                        extracted_data['month'] = None
                        extracted_data['day'] = None


                    # Categorize items
                    if 'item' in extracted_data.columns:
                        extracted_data['category'] = extracted_data['item'].apply(
                            # --- INTEGRATE default_api.categorize_item HERE ---
                            # Example:
                            # lambda item_name: default_api.categorize_item(item_name=item_name)['category']
                            # Placeholder for categorization (replace with actual tool output)
                            lambda item_name: "Lacteos" if "LECHE" in item_name.upper() else "Others"
                            # End Placeholder
                        )
                    else:
                        print(f"[{datetime.now()}] Warning: 'item' column not found in {pdf_path}. Skipping categorization.")
                        extracted_data['category'] = "Others"


                    new_data_frames.append(extracted_data)
                    newly_processed_paths.append(pdf_path)
                    print(f"[{datetime.now()}] Successfully processed {pdf_path}")
                else:
                    print(f"[{datetime.now()}] No data extracted from {pdf_path}")

            except Exception as e:
                print(f"[{datetime.now()}] Error processing {pdf_path}: {e}")
        else:
            print(f"[{datetime.now()}] Skipping already processed invoice: {pdf_path}")

    # --- 4. Append new data to main CSV ---
    if new_data_frames:
        combined_new_df = pd.concat(new_data_frames, ignore_index=True)
        print(f"[{datetime.now()}] Appending {len(combined_new_df)} new rows to {invoices_csv_filename}")

        if os.path.exists(invoices_csv_filename):
            try:
                existing_df = pd.read_csv(invoices_csv_filename)
                final_df = pd.concat([existing_df, combined_new_df], ignore_index=True)
            except Exception as e:
                print(f"[{datetime.now()}] Error reading existing CSV: {e}. Creating new CSV.")
                final_df = combined_new_df
        else:
            final_df = combined_new_df

        final_df.to_csv(invoices_csv_filename, index=False)
        print(f"[{datetime.now()}] Updated main invoices CSV: {invoices_csv_filename}")
    else:
        print(f"[{datetime.now()}] No new invoices processed. Main CSV not updated: {invoices_csv_filename}")

    # --- 5. Update the processed files log ---
    if newly_processed_paths:
        try:
            with open(processed_log_filename, 'a') as f: # 'a' for append mode
                for path in newly_processed_paths:
                    f.write(path + '\n')
            print(f"[{datetime.now()}] Updated processed files log: {processed_log_filename} with {len(newly_processed_paths)} new entries.")
        except Exception as e:
            print(f"[{datetime.now()}] Error writing to processed log file: {e}")
    else:
        print(f"[{datetime.now()}] No new entries to add to the processed files log: {processed_log_filename}")

    print(f"[{datetime.now()}] Incremental processing complete.")
