#!/bin/bash

# Create a directory to store the output files
mkdir -p mercadona_output

# Copy the files from the Docker container to the host
docker cp 46b1aec531f9:/app/output/invoices.csv mercadona_output/
docker cp 46b1aec531f9:/app/output/monthly_spending.png mercadona_output/
docker cp 46b1aec531f9:/app/output/mercadona_processing.log mercadona_output/

echo "Files copied to mercadona_output directory."