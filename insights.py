import pandas as pd
import matplotlib.pyplot as plt
import os

# Correctly build the path to the CSV file
script_dir = os.path.dirname(os.path.abspath(__file__))
output_csv = os.path.join(script_dir, 'output', 'invoices.csv')
plot_path = os.path.join(script_dir, 'output', 'total_monthly_spending.png')

df = pd.read_csv(output_csv)

df['importe'] = df['importe'].str.replace(',', '.').astype(float)
df['date'] = pd.to_datetime(df[['year', 'month', 'day']])

# Total spending per month
monthly_spending = df.groupby(df['date'].dt.to_period('M'))['importe'].sum()

# Create a bar plot
plt.figure(figsize=(10, 6))
monthly_spending.plot(kind='bar')
plt.title('Total Spending per Month')
plt.xlabel('Month')
plt.ylabel('Total Spending')
plt.xticks(rotation=45)
plt.tight_layout()

# Save the plot
plt.savefig(plot_path)

print(f"Plot saved to {plot_path}")

print("## Data Insights")
print("\n### Total Spending per Category")
print(df.groupby('category')['importe'].sum().sort_values(ascending=False))

print("\n### Average Spending per Month")
print(monthly_spending)

print("\n### Most Expensive Items")
print(df.sort_values(by='importe', ascending=False).head(10))
