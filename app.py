"""
Build Smart - Python-Based Smart Building Material Estimation and
Budget Optimization System.

Run with:  streamlit run app.py
"""
import streamlit as st

import estimator as est
import report

st.set_page_config(page_title="Build Smart", page_icon="🏗️", layout="wide")
st.title("🏗️ Build Smart")
st.caption("Building Material Estimation and Budget Optimization System")

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("1. Building Configuration")
    project_name = st.text_input("Project name", "My House")
    config = st.selectbox("Select configuration", ["1BHK", "2BHK", "3BHK", "Custom"])
    preset = est.PRESETS.get(config, {"length": 30.0, "width": 20.0, "floors": 1})
    custom = config == "Custom"
    length = st.number_input("Length (ft)", 5.0, 500.0, preset["length"], 1.0, disabled=not custom)
    width = st.number_input("Width (ft)", 5.0, 500.0, preset["width"], 1.0, disabled=not custom)
    floors = st.number_input("Floors", 1, 10, int(preset["floors"]), 1, disabled=not custom)

    st.header("2. Material Prices (Rs.)")
    prices = {}
    for m in est.MATERIALS:
        prices[m] = st.number_input(f"{m} (per {est.UNITS[m]})", 0.0,
                                    value=est.DEFAULT_PRICES[m], step=1.0, key=f"p_{m}")

    with st.expander("3. Wastage % (editable)"):
        wastage = {m: st.number_input(f"{m} wastage %", 0.0, 50.0, est.DEFAULT_WASTAGE[m],
                                      0.5, key=f"w_{m}") for m in est.MATERIALS}

    st.header("4. Budget")
    labour_pct = st.slider("Labour & other costs (% of material cost)", 0, 100, 40)
    budget = st.number_input("Available budget (Rs.)", 0.0, value=1_000_000.0, step=50_000.0)

# ------------------------------------------------------------ calculations
area = est.built_up_area(length, width, floors)
materials_df = est.material_table(area, prices, wastage)
stage_df = est.stage_table(materials_df, labour_pct)
summ = est.summary(area, materials_df, labour_pct, budget)
scen_df = est.optimization_scenarios(area, prices, wastage, labour_pct, budget)
tips = est.advice(area, prices, wastage, labour_pct, budget)

# ---------------------------------------------------------------- summary
c1, c2, c3, c4 = st.columns(4)
c1.metric("Built-up area", f"{area:,.0f} sq ft")
c2.metric("Estimated cost", f"Rs. {summ['Total Estimated Cost']:,.0f}")
c3.metric("Cost per sq ft", f"Rs. {summ['Cost per sq ft']:,.0f}")
balance = summ["Balance (Budget - Cost)"]
c4.metric("Budget balance", f"Rs. {balance:,.0f}",
          delta="Within budget" if balance >= 0 else "Over budget",
          delta_color="normal" if balance >= 0 else "inverse")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Materials", "Wastage", "Stage-wise Cost", "Budget Optimization", "Charts & PDF"])

with tab1:
    st.subheader("Material requirements")
    st.dataframe(materials_df[["Material", "Unit", "Base Qty", "Wastage Qty", "Total Qty",
                               "Rate", "Cost"]], use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Material wastage analysis")
    st.dataframe(materials_df[["Material", "Wastage %", "Wastage Qty", "Wastage Cost"]],
                 use_container_width=True, hide_index=True)
    st.info(f"Total wastage cost: Rs. {summ['Total Wastage Cost']:,.0f} "
            f"({summ['Total Wastage Cost'] / summ['Material Cost'] * 100:.1f}% of material cost)")
    st.pyplot(report.wastage_chart(materials_df))

with tab3:
    st.subheader("Stage-wise cost estimation")
    st.dataframe(stage_df, use_container_width=True, hide_index=True)
    st.pyplot(report.stage_cost_chart(stage_df))

with tab4:
    st.subheader("Budget optimization")
    st.dataframe(scen_df, use_container_width=True, hide_index=True)
    for tip in tips:
        st.write("- " + tip)

with tab5:
    st.subheader("Graphical representation")
    st.pyplot(report.material_cost_chart(materials_df))
    st.subheader("PDF report")
    cfg_text = (f"{config} | {length:g} x {width:g} ft | {floors} floor(s) | "
                f"{area:,.0f} sq ft built-up")
    pdf_bytes = report.generate_pdf(project_name, cfg_text, summ, materials_df,
                                    stage_df, scen_df, tips)
    st.download_button("Download PDF report", pdf_bytes,
                       file_name=f"{project_name.replace(' ', '_')}_estimate.pdf",
                       mime="application/pdf")

st.caption("Estimates use general thumb rules and default prices; edit prices in the sidebar "
           "to match current market rates. Confirm with an engineer before construction.")
