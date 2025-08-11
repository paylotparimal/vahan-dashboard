# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from datetime import datetime
import os

st.set_page_config(page_title="VAHAN Dashboard (from VAHAN UI)", layout="wide")
st.title("VAHAN — Extracted Vehicle Registrations (vehicle-type & maker)")

CSV_PATH = "vahan_extracted.csv"

st.sidebar.header("Data source")
st.sidebar.write("This app expects `vahan_extracted.csv` produced by data_fetcher.py. If scraping fails, upload fallback CSV.")

# Load CSV (auto) or upload
df = None
if os.path.exists(CSV_PATH):
    try:
        df = pd.read_csv(CSV_PATH, parse_dates=['reg_date'])
        st.sidebar.success(f"Loaded {CSV_PATH} ({len(df):,} rows)")
    except Exception as e:
        st.sidebar.error("Error loading CSV: " + str(e))

uploaded = st.sidebar.file_uploader("Or upload CSV (same schema)", type=['csv'])
if uploaded is not None:
    df = pd.read_csv(uploaded, parse_dates=['reg_date'])
    st.sidebar.success(f"Uploaded {uploaded.name} ({len(df):,} rows)")

if df is None or len(df) == 0:
    st.warning("No data found. Run data_fetcher.py first or upload a CSV.")
    st.stop()

# Basic cleaning & category mapping if needed
df['category_type'] = df['category_type'].astype(str).str.upper()
df['category_or_maker'] = df['category_or_maker'].astype(str).str.upper()
df['count'] = pd.to_numeric(df['count'], errors='coerce').fillna(0).astype(int)
df['year'] = df['reg_date'].dt.year
# derive category for vehicle-classes heuristically
def map_category_from_text(s):
    s = s.upper()
    if any(k in s for k in ['MOTOR','SCOOTER','SCOOTER','SCOOTER','SCOOTER','SCOOTER','SCOOTER']):
        return '2W'
    if any(k in s for k in ['AUTO','RICKSHAW','THREE','3W']):
        return '3W'
    if any(k in s for k in ['CAR','MOTOR CAR','LMV','FOUR','4W','TATA','MAHINDRA']):
        return '4W'
    return 'OTHER'

# build a unified dataset: if category_type == CATEGORY then map to category; if MAKER, we can't deduce 2W/3W/4W so leave NA
df['category'] = df.apply(lambda r: map_category_from_text(r['category_or_maker']) if r['category_type']=='CATEGORY' else 'UNKNOWN', axis=1)

# Filters
st.sidebar.header("Filters")
cat_filter = st.sidebar.multiselect("Category type (CATEGORY/MAKER)", options=df['category_type'].unique(), default=df['category_type'].unique())
# If user wants to see specific makers
maker_list = df[df['category_type']=='MAKER']['category_or_maker'].unique().tolist()
selected_makers = st.sidebar.multiselect("Filter makers (optional)", options=sorted(maker_list), default=[])

mask = df['category_type'].isin(cat_filter)
if selected_makers:
    mask &= df['category_or_maker'].isin(selected_makers)

dfv = df[mask].copy()

st.header("Summary")
st.write("Total rows:", len(dfv))
# Show top categories and makers
st.subheader("Top Categories (if present)")
if 'CATEGORY' in dfv['category_type'].unique():
    cat_df = dfv[dfv['category_type']=='CATEGORY'].groupby('category_or_maker', as_index=False)['count'].sum().sort_values('count', ascending=False)
    st.dataframe(cat_df.head(20))
else:
    st.write("No CATEGORY rows present in the extracted data.")

st.subheader("Top Makers (if present)")
if 'MAKER' in dfv['category_type'].unique():
    maker_df = dfv[dfv['category_type']=='MAKER'].groupby('category_or_maker', as_index=False)['count'].sum().sort_values('count', ascending=False)
    st.dataframe(maker_df.head(30))
else:
    st.write("No MAKER rows present in the extracted data.")

# Simple chart: makers top 10
if 'MAKER' in dfv['category_type'].unique() and len(dfv[dfv['category_type']=='MAKER'])>0:
    top = maker_df.head(10)
    fig = px.bar(top, x='category_or_maker', y='count', title='Top 10 Makers (total)')
    st.plotly_chart(fig, use_container_width=True)

# Compute YoY if we have time-based granularity (reg_date not only ALL)
# If reg_date contains many unique dates, aggregate yearly
if dfv['reg_date'].nunique() > 1:
    st.subheader("Yearly aggregates (if available)")
    yearly = dfv.copy()
    yearly['year'] = yearly['reg_date'].dt.year
    # For categories
    ycat = yearly.groupby(['year','category_type','category_or_maker'], as_index=False)['count'].sum()
    st.dataframe(ycat.head(50))
    # YoY for a chosen maker
    maker_choice = st.selectbox("Pick a maker for YoY (if available)", options=['--'] + sorted(maker_list))
    if maker_choice != '--':
        mdf = ycat[(ycat['category_type']=='MAKER') & (ycat['category_or_maker']==maker_choice)].sort_values('year')
        if len(mdf) >= 2:
            mdf['prev'] = mdf['count'].shift(1)
            mdf['yoy_pct'] = (mdf['count'] - mdf['prev'])/mdf['prev']*100
            st.dataframe(mdf)
        else:
            st.write("Not enough yearly points for YoY.")
else:
    st.info("Extracted data appears to be a single snapshot (no time series). YoY/QoQ requires historical time series. If you need YoY/QoQ, run the fetcher periodically or fetch time-sliced data (state/month) from the dashboard by adjusting the fetcher selectors.")
