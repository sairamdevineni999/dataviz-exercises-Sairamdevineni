#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Week 10 class exercise: CO2 Emissions Dashboard (week10/app/dashboard.py)

Based on the Lecture 10 dashboard (lecture10_app.py).
Added:
  1. A KPI row above the charts:
       - Total CO2 in the last year of the selected range (sum of selected countries)
       - % change in total CO2 from the first to the last year of the selection
       - Country with the highest emissions in the last year
  2. Edge-case handling: no countries selected, no data in the selected
     year range, and a first-year total of zero (% change undefined).
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path


# --- Page configuration and title -------------------------------------------
# st.set_page_config must be the first Streamlit command in the script.
st.set_page_config(page_title="CO2 Emissions Dashboard", page_icon="🌱", layout="wide")
st.title("🌱 CO2 Emissions Explorer")
st.caption("Source: [Our World in Data — CO₂ emissions](https://ourworldindata.org/co2-emissions)")


# --- Data ingestion -----------------------------------------------------------
# @st.cache_data: Streamlit reruns the whole script on every widget interaction.
# Caching reads the CSV once and reuses the result until the file changes.
@st.cache_data
def load_data():
    path = Path(__file__).resolve().parent.parent / 'data' / 'co2_emissions.csv'
    df = pd.read_csv(path)
    df['Date'] = pd.to_datetime(df['Year'].astype(str) + '-01-01')
    return df

df = load_data()


# --- Sidebar filters ------------------------------------------------------------
# Chained: Region (selectbox) narrows Countries (multiselect),
# then Year range (slider) and Metric (radio).
with st.sidebar:
    st.header("Filters")

    regions = ['All regions'] + sorted(df['Region'].unique())
    selected_region = st.selectbox(label="Region", options=regions)

    if selected_region == 'All regions':
        country_options = sorted(df['Country'].unique())
    else:
        country_options = sorted(df[df['Region'] == selected_region]['Country'].unique())

    selected_countries = st.multiselect(
        label="Countries",
        options=country_options,
        default=country_options[:3])

    # Tuple default -> two-handle range slider
    year_min, year_max = int(df['Year'].min()), int(df['Year'].max())
    year_range = st.slider(
        label="Year range",
        min_value=year_min,
        max_value=year_max,
        value=(max(2000, year_min), min(2022, year_max)))

    st.divider()
    # radio: 2-4 exclusive options, clearer than a selectbox
    metric = st.radio("Metric", ["Total CO2 (Mt)", "CO2 per capita"])

# Edge case 1: nothing selected
if not selected_countries:
    st.warning("👈 Select at least one country in the sidebar.")
    st.stop()


# --- Filter data ------------------------------------------------------------------
filtered = (df[df['Country'].isin(selected_countries)]
            .query("@year_range[0] <= Year <= @year_range[1]"))

# Edge case 2: the selection has no rows (e.g. countries with no data in these years)
if filtered.empty:
    st.warning("No data for the selected countries in this year range. "
               "Try widening the years or choosing other countries.")
    st.stop()

y_col = 'CO2_Mt' if metric == "Total CO2 (Mt)" else 'CO2_per_capita'
y_label = 'CO2 Emissions (Mt)' if y_col == 'CO2_Mt' else 'CO2 per Capita'

# Show the selection for clarity
st.caption(f"Showing {len(selected_countries)} of {len(country_options)} countries | "
           f"{selected_region} | {year_range[0]}–{year_range[1]} | {metric}")


# --- KPI row ------------------------------------------------------------------------
# Use the first/last years that actually have data in the selection
# (the data may not cover the full slider range).
first_year = int(filtered['Year'].min())
last_year = int(filtered['Year'].max())

totals_by_year = filtered.groupby('Year')['CO2_Mt'].sum(min_count=1)
first_total = totals_by_year.get(first_year)
last_total = totals_by_year.get(last_year)

latest = filtered[filtered['Year'] == last_year]
latest_valid = latest.dropna(subset=['CO2_Mt'])

kpi1, kpi2, kpi3 = st.columns(3)

# KPI 1: total CO2 in the last year of the selection
if pd.notna(last_total):
    kpi1.metric(f"Total CO2 in {last_year}", f"{last_total:,.0f} Mt",
                help="Sum across the selected countries")
else:
    kpi1.metric(f"Total CO2 in {last_year}", "n/a")

# KPI 2: % change first -> last year
# Edge case 3: % change is undefined if the first-year total is 0 or missing,
# and meaningless if the range covers a single year.
if first_year == last_year:
    kpi2.metric("% change", "n/a", help="Select a range of more than one year")
elif pd.isna(first_total) or pd.isna(last_total) or first_total == 0:
    kpi2.metric(f"% change {first_year}–{last_year}", "n/a",
                help="Not defined: first-year total is zero or missing")
else:
    pct_change = (last_total - first_total) / first_total * 100
    # delta_color="inverse": a decrease in emissions shows green, an increase red
    kpi2.metric(f"% change {first_year}–{last_year}", f"{pct_change:+.1f}%",
                delta=f"{last_total - first_total:+,.0f} Mt",
                delta_color="inverse")

# KPI 3: country with the highest emissions in the last year
if not latest_valid.empty:
    top_row = latest_valid.loc[latest_valid['CO2_Mt'].idxmax()]
    kpi3.metric(f"Highest emitter in {last_year}", top_row['Country'],
                f"{top_row['CO2_Mt']:,.0f} Mt", delta_color="off")
else:
    kpi3.metric(f"Highest emitter in {last_year}", "n/a")

st.divider()


# --- Charts --------------------------------------------------------------------------
col1, col2 = st.columns(2)
with col1:
    fig1 = px.line(filtered, x='Year', y=y_col, color='Country',
                   labels={y_col: y_label},
                   title=f'{metric} over time',
                   template='plotly_white',
                   hover_name='Country', hover_data={'Country': False},
                   color_discrete_sequence=px.colors.qualitative.Safe)
    fig1.update_layout(font=dict(family='Arial'),
                       xaxis=dict(title=''),
                       showlegend=False)
    st.plotly_chart(fig1, width='stretch')

with col2:
    latest_sorted = latest.sort_values(y_col)
    fig2 = px.bar(latest_sorted, x=y_col, y='Country', orientation='h',
                  color_discrete_sequence=['#2E75B6'], labels={y_col: y_label},
                  title=f"{last_year} ranking",
                  template='plotly_white')
    bar_max = latest_sorted[y_col].max()
    fig2.update_layout(font=dict(family='Arial'),
                       xaxis=dict(range=[0, (bar_max if pd.notna(bar_max) and bar_max > 0 else 1) * 1.15]))
    fig2.update_traces(marker_line_width=0)
    st.plotly_chart(fig2, width='stretch')

st.caption("Built with Streamlit + Plotly")
