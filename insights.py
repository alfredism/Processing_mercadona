import pandas as pd

df = pd.read_csv('/home/alfredo_ismael27/mercadona-processing-invoices/output/invoices.csv')
df['importe'] = df['importe'].str.replace(',', '.').astype(float)

print("## Data Insights")
print("\n### Total Spending per Category")
print(df.groupby('category')['importe'].sum().sort_values(ascending=False))

print("\n### Average Spending per Month")
df['date'] = pd.to_datetime(df[['year', 'month', 'day']])
print(df.groupby(df['date'].dt.to_period('M'))['importe'].sum())

print("\n### Most Expensive Items")
print(df.sort_values(by='importe', ascending=False).head(10))