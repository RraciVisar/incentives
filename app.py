import streamlit as st
import pandas as pd
import plotly.express as px

# State abbreviations for map
state_to_abbr = {
    'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA',
    'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE', 'Florida': 'FL', 'Georgia': 'GA',
    'Hawaii': 'HI', 'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA',
    'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD',
    'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS', 'Missouri': 'MO',
    'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV', 'New Hampshire': 'NH', 'New Jersey': 'NJ',
    'New Mexico': 'NM', 'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH',
    'Oklahoma': 'OK', 'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC',
    'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT',
    'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY'
}

st.set_page_config(page_title="Visar's LA Comparator: Startup Incentives", layout="wide")
st.title("Louisiana Startup & Angel Incentives Explorer")
st.markdown("**Compare Louisiana to any state, or explore all incentives. Search, visualize, and spot policy gaps.**")

# --- Load Data ---
df = pd.read_excel("state_startup_incentives.xlsx")
df = df.fillna('')

# --- Louisiana Comparison Feature Switch ---
compare_mode = st.selectbox(
    "Enable Louisiana Comparison Feature?",
    ["No – Just Explore All States", "Yes – Compare to Louisiana"],
    index=0
)

# --- Search Bar Only ---
search_term = st.text_input("Quick Search (state, incentive, category, etc.):", "")
if search_term.strip():
    mask = df.apply(lambda row: row.astype(str).str.lower().str.contains(search_term.strip().lower()).any(), axis=1)
    df = df[mask]

# --- Louisiana Comparison Mode ---
if compare_mode == "Yes – Compare to Louisiana":
    la_df = df[df['State'] == "Louisiana"]
    other_states = sorted([s for s in df['State'].unique() if s != "Louisiana"])
    compare_state = st.selectbox("Select a state to compare with Louisiana:", other_states)

    filtered_other = df[df['State'] == compare_state]

    # --- Side-by-Side Comparison ---
    st.markdown(f"### Side-by-Side Comparison: Louisiana vs. {compare_state}")
    comparison_cols = [
        "Incentive Name", "Incentive Category", "Benefit Type", "Benefit Amount",
        "Eligibility Criteria", "Industries Eligible", "Expiration Date or Sunset Clause",
        "Legislative Status", "Application Link or Procedure", "Contact Information or Office"
    ]
    la_table = la_df[comparison_cols].reset_index(drop=True)
    other_table = filtered_other[comparison_cols].reset_index(drop=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"#### Louisiana Incentives ({len(la_table)})")
        st.dataframe(la_table, use_container_width=True)
    with c2:
        st.markdown(f"#### {compare_state} Incentives ({len(other_table)})")
        st.dataframe(other_table, use_container_width=True)

    # --- Metrics ---
    m1, m2, m3 = st.columns(3)
    m1.metric("Total LA Incentives", len(la_table))
    m2.metric(f"Total {compare_state} Incentives", len(other_table))
    m3.metric("Categories Compared", len(set(la_df['Incentive Category']) | set(filtered_other['Incentive Category'])))

    # --- Show all filtered table as well ---
    with st.expander("Show Full Table (search results/all states)"):
        st.dataframe(df, use_container_width=True)

else:
    # --- Normal Exploration Mode ---
    st.markdown("### Results")
    st.dataframe(df, use_container_width=True)
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Incentives", len(df))
    col2.metric("States Represented", df['State'].nunique())
    col3.metric("Incentive Categories", df['Incentive Category'].nunique())

# --- Charts ---
c1, c2 = st.columns(2)
with c1:
    st.markdown("#### Incentives by State")
    st.bar_chart(df['State'].value_counts().sort_index())
with c2:
    st.markdown("#### Incentive Types")
    st.bar_chart(df['Incentive Category'].value_counts().sort_index())

st.markdown("#### Benefit Types Distribution")
st.bar_chart(df['Benefit Type'].value_counts().sort_index())

# --- US Map Visualization ---
state_map = df['State'].value_counts().rename_axis('State').reset_index(name='Count')
state_map['abbr'] = state_map['State'].map(state_to_abbr)
la_color = "#F9D923"  # Gold for LA

fig = px.choropleth(
    state_map,
    locations='abbr',
    locationmode="USA-states",
    color='Count',
    color_continuous_scale="Viridis",
    scope="usa",
    title="Number of Incentives by State"
)
fig.update_traces(marker_line_color="black", marker_line_width=0.5)
fig.add_scattergeo(
    locations=["LA"], locationmode="USA-states",
    marker=dict(size=18, color=la_color, symbol="star"),
    showlegend=False,
    text="Louisiana",
)
fig.update_layout(
    geo=dict(bgcolor='rgba(0,0,0,0)'),
    plot_bgcolor='rgba(0,0,0,0)',
    paper_bgcolor='rgba(0,0,0,0)',
    font_color="#fafafa"
)
st.plotly_chart(fig, use_container_width=True)
