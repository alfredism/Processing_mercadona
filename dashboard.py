
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(layout="wide")

# Load data
df = pd.read_csv('/home/alfredo_ismael27/mercadona-processing-invoices/output/invoices.csv')
df['importe'] = df['importe'].str.replace(',', '.').astype(float)
df['date'] = pd.to_datetime(df[['year', 'month', 'day']])

st.title('Mercadona Invoice Analysis')

# Display raw data
st.header('Raw Data')
st.dataframe(df)

# Display monthly spending plot
st.header('Monthly Spending')
fig, ax = plt.subplots(figsize=(12, 8))
df_grouped = df.groupby([df['date'].dt.to_period('M'), 'category'])['importe'].sum().unstack(fill_value=0)
df_grouped.plot(kind='bar', stacked=True, ax=ax)
ax.set_title('Total Cost per Category per Month')
ax.set_xlabel('Month')
ax.set_ylabel('Total Cost')
plt.xticks(rotation=45)
plt.tight_layout()
st.pyplot(fig)

# Display insights
col1, col2 = st.columns(2)

with col1:
    st.header('Top 5 Most Expensive Categories')
    category_spending = df.groupby('category')['importe'].sum().sort_values(ascending=False)
    st.dataframe(category_spending.head())

with col2:
    st.header('Top 5 Most Frequent Items')
    item_frequency = df['item'].value_counts().head()
    st.dataframe(item_frequency)
