import pandas as pd
import logging

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def perform_analysis(invoices_csv_filename):
    try:
        logging.info(f"Attempting to read CSV file: {invoices_csv_filename}")
        df = pd.read_csv(invoices_csv_filename)

        # --- Add logging for data validation ---
        if df.empty:
            logging.warning("CSV file is empty or contains no data rows.")
        else:
            logging.info("Successfully loaded CSV file. Displaying first 5 rows and data types:")
            logging.info(f"\n{df.head().to_string()}") # .to_string() for better multi-line logging
            logging.info(f"\n{df.info()}") # Prints info including data types and non-null counts

            # Check for numeric columns (example)
            numeric_cols = df.select_dtypes(include=['number']).columns
            if numeric_cols.empty:
                logging.warning("No numeric columns found in the CSV data, which might cause 'no numeric data to plot' error.")
            else:
                logging.info(f"Numeric columns identified: {numeric_cols.tolist()}")
                logging.info(f"Summary statistics for numeric columns:\n{df[numeric_cols].describe().to_string()}")
        # --- End of logging for data validation ---

        # Now, proceed with calling your actual 'analysis' tool logic
        # For demonstration, let's simulate the analysis tool
        if numeric_cols.empty:
            raise ValueError("no numeric data to plot")
        else:
            logging.info("Analysis tool would proceed here with numeric data.")
            # ... call your actual analysis tool logic ...

    except FileNotFoundError:
        logging.error(f"Error: The file {invoices_csv_filename} was not found.")
    except pd.errors.EmptyDataError:
        logging.error(f"Error: The file {invoices_csv_filename} is empty.")
    except Exception as e:
        logging.error(f"An unexpected error occurred during data loading or analysis: {e}", exc_info=True)

# Example usage:
# This would be called by your main application logic
perform_analysis("/mount/output/mercadona/invoices.csv")
