import pandas as pd
import streamlit as st

from kscharmssolver import solve

st.set_page_config(
    page_title="Kingshot Charm Optimizer",
    layout="wide"
)

st.title("Kingshot Charm Optimizer")

# =====================================================
# RESOURCES
# =====================================================

st.header("Resources")

col1, col2 = st.columns(2)

with col1:
    guides = st.number_input(
        "Guides",
        min_value=0,
        value=3000,
        step=100
    )

with col2:
    designs = st.number_input(
        "Designs",
        min_value=0,
        value=2500,
        step=100
    )

# =====================================================
# TALISMANS
# =====================================================

st.header("Talismans")

slots = [
    "cap",
    "watch",
    "coat",
    "pant",
    "belt",
    "weapon",
]

talismans = {}

for slot in slots:

    cols = st.columns(3)

    values = []

    for i in range(3):

        with cols[i]:
            value = st.selectbox(
                f"{slot.capitalize()} #{i+1}",
                options=list(range(12)),
                index=3,
                key=f"{slot}_{i}"
            )

            values.append(value)

    talismans[slot] = values

# =====================================================
# OPTIONS
# =====================================================

st.header("Options")

apply_pareto = st.checkbox(
    "Apply Pareto filter",
    value=True
)

# =====================================================
# COMPUTE
# =====================================================

if st.button("Compute", type="primary"):

    with st.spinner("Searching..."):

        results = solve(
            talismans=talismans,
            guides=guides,
            designs=designs,
            apply_pareto=apply_pareto
        )

    rows = []

    for idx, result in enumerate(results, start=1):

        solution = ", ".join(
            f"Lev {lvl} : {cnt}"
            for lvl, cnt in result.counts.items()
            if cnt > 0
        )

        rows.append(
            {
                "Idx": idx,
                "Solution": solution,
                "KVK Points": result.total_kvk * 70,
                "Power Gain": result.total_power,
                "Upgrades": result.upgrades_done,
                "Guides Left": result.remaining_guides,
                "Designs Left": result.remaining_designs,
            }
        )

    df = pd.DataFrame(rows)

    st.success(f"{len(df)} solutions found")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    # =================================================
    # PARETO CHART
    # =================================================

    if len(df) > 0:

        chart_df = df.copy()

        st.subheader("KVK / Power")

        st.scatter_chart(
            chart_df,
            x="Power Gain",
            y="KVK Points"
        )