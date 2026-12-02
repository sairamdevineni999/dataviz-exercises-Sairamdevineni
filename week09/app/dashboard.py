#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Week 9 class exercise: World Happiness Dashboard (expanded)

Based on the Lecture 9 full dashboard (minimal_app.py, step 4).
Added: a diverging bar chart showing how far each region / country sits
above or below the global average happiness score. The global average is
the meaningful midpoint of the diverging colour scale and is labelled with
an annotation.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path


# Page configuration, title and data source
st.set_page_config(page_title="World Happiness Report", page_icon="🌐", layout='wide')
st.title("🌍 World Happiness Dashboard")
st.caption("Source: World Happiness Report 2023 | Kaggle")

# Data Ingestion
DATA = Path(__file__).resolve().parent.parent / "data" / "world_happiness_2023.csv"
df = pd.read_csv(DATA)

df.columns = ['Country','Region','Score','GDP','Social_Support',
              'Life_Expectancy','Freedom','Generosity','Corruption']

# Side bar filters
with st.sidebar:
    st.header("Filters")
    regions = ['All Regions'] + sorted(df['Region'].unique().tolist())
    selected_region = st.selectbox("Region", regions)
    top_n = st.slider("Show top N", 5, 25, 15)


# filter data by region and top_n
filtered = df if selected_region == 'All Regions' else df[df['Region'] == selected_region]
top = filtered.nlargest(top_n, 'Score').sort_values('Score')

# KPI row
col1, col2, col3 = st.columns(3)
col1.metric("Countries", len(filtered))
col2.metric("Avg Score", f"{filtered['Score'].mean():.2f}",
            f"{filtered['Score'].mean()-df['Score'].mean():+.2f} vs global")
col3.metric("Happiest", filtered.nlargest(1,'Score')['Country'].values[0])

st.divider()

# create top bar chart
fig = px.bar(top, x='Score', y='Country', orientation='h',
             labels={'Score': 'Happiness Score (0–10)', 'Country': ''},
             template='plotly_white',
             title=f'Happiest {top_n} Countries in 2023 - {selected_region}',
             height=600)

fig.update_layout(title_font=dict(family='Arial', size=13, color='slategrey'),
                  xaxis=dict(range=[0, 8.0]))


st.plotly_chart(fig, width='stretch')


# ── NEW: Diverging chart - distance from the global average ─────────────
st.divider()
st.subheader("Above or below the global average?")

# The meaningful midpoint: the global average happiness score (all countries)
global_avg = df['Score'].mean()
df['Diff'] = df['Score'] - global_avg

# "All Regions" -> compare regional averages; a single region -> compare its countries
if selected_region == 'All Regions':
    div = (df.groupby('Region', as_index=False)
             .agg(Score=('Score', 'mean'), Diff=('Diff', 'mean'))
             .rename(columns={'Region': 'Label'}))
    div_title = 'Average happiness by region vs the global average (2023)'
else:
    div = (df[df['Region'] == selected_region][['Country', 'Score', 'Diff']]
             .rename(columns={'Country': 'Label'}))
    div_title = f'Countries in {selected_region} vs the global average (2023)'

div = div.sort_values('Diff')

# Symmetric colour range from the whole dataset, so colours mean the same thing
# whatever the filter is, and 0 (the global average) always sits in the middle.
max_abs = df['Diff'].abs().max()

# Diverging scale: red (below average) -> neutral grey (average) -> blue (above)
diverging = [[0.0, '#b2182b'], [0.25, '#ef8a62'], [0.5, '#d9d9d9'],
             [0.75, '#67a9cf'], [1.0, '#2166ac']]

fig2 = px.bar(div, x='Diff', y='Label', orientation='h',
              color='Diff',
              color_continuous_scale=diverging,
              color_continuous_midpoint=0,
              range_color=[-max_abs, max_abs],
              custom_data=['Score'],
              labels={'Diff': 'Difference from global average', 'Label': ''},
              template='plotly_white',
              title=div_title,
              height=max(400, 28 * len(div) + 150))

fig2.update_traces(hovertemplate='<b>%{y}</b><br>Score: %{customdata[0]:.2f}'
                                 '<br>vs global avg: %{x:+.2f}<extra></extra>')

# Midpoint line + annotation labelling it
fig2.add_vline(x=0, line_width=1.5, line_dash='dash', line_color='dimgrey')
fig2.add_annotation(x=0, y=1, yref='paper', yanchor='bottom',
                    text=f'Global average = {global_avg:.2f}',
                    showarrow=False, font=dict(size=12, color='dimgrey'),
                    bgcolor='white')

fig2.update_layout(title_font=dict(family='Arial', size=13, color='slategrey'),
                   xaxis=dict(range=[-max_abs * 1.05, max_abs * 1.05],
                              zeroline=False, tickformat='+.1f'),
                   coloraxis_colorbar=dict(title='vs avg', tickformat='+.1f'),
                   margin=dict(t=80))

st.plotly_chart(fig2, width='stretch')
st.caption("Red = less happy than the global average, blue = happier. "
           "Choose a region in the sidebar to compare its individual countries.")


if st.button("Send balloons!"):
    st.balloons()

st.divider()
st.caption("Built with Streamlit + Plotly")
