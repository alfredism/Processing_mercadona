
import pandas as pd
import matplotlib.pyplot as plt

import configparser

config = configparser.ConfigParser()
config.read('config.ini')

output_csv = config['paths']['output_csv']
plot_path = config['paths']['plot_path']

df = pd.read_csv(output_csv)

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
