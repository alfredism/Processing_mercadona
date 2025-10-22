
import pandas as pd

df = pd.read_csv('/home/alfredo_ismael27/mercadona-processing-invoices/output/invoices.csv')
others_df = df[df['category'] == 'Others']

for item in others_df['item'].unique():
    print(item)
