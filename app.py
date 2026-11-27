import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="Spare Parts Inventory Analyzer", layout="wide")

st.title("🔧 Automated Spare-Parts Inventory & Reorder Analyzer")
st.markdown("Upload a raw inventory CSV or use the built-in sample dataset to clean duplicates, fix missing values, and flag low-stock SKUs.")

# Built-in messy sample dataset (modeled on two-wheeler service inventory)
SAMPLE_CSV = """SKU_ID,Part_Name,Category,Stock_Qty,Reorder_Level,Unit_Price_INR
YM-101,Brake Pad Front,Brakes,12,15,450
YM-102,Engine Oil 10W40,Lubricants,45,20,380
YM-102,Engine Oil 10W40,Lubricants,45,20,380
YM-103,Air Filter Element,Filters,,10,220
YM-104,Chain Sprocket Kit,Transmission,5,8,1250
YM-105,Spark Plug NGK,Ignition,30,15,180
YM-106,Clutch Plate Set,Transmission,4,10,890
YM-107,Headlight Bulb LED,Electrical,18,12,320
YM-108,Oil Filter,Filters,6,15,140
YM-109,Rear Shock Absorber,Suspension,3,5,2100
"""

# Sidebar: Data Source Selection
st.sidebar.header("1. Data Input")
uploaded_file = st.sidebar.file_uploader("Upload Raw Inventory CSV", type=["csv"])

if uploaded_file is not None:
    raw_df = pd.read_csv(uploaded_file)
else:
    st.sidebar.info("Using built-in Yamaha spare-parts sample data.")
    raw_df = pd.read_csv(io.StringIO(SAMPLE_CSV))

# --- DATA CLEANING PIPELINE ---
df = raw_df.copy()
initial_rows = len(df)

# 1. Remove duplicate SKUs
df = df.drop_duplicates(subset=["SKU_ID"], keep="first")
duplicates_removed = initial_rows - len(df)

# 2. Fill missing Stock_Qty with 0 and convert to integer
missing_filled = df["Stock_Qty"].isna().sum()
df["Stock_Qty"] = df["Stock_Qty"].fillna(0).astype(int)
df["Reorder_Level"] = df["Reorder_Level"].fillna(10).astype(int)

# 3. Calculate Stock Value & Reorder Status
df["Stock_Value_INR"] = df["Stock_Qty"] * df["Unit_Price_INR"]
df["Reorder_Qty_Needed"] = (df["Reorder_Level"] - df["Stock_Qty"]).clip(lower=0)
df["Status"] = df["Stock_Qty"].combine(
    df["Reorder_Level"], lambda s, r: "🔴 REORDER NOW" if s <= r else "🟢 OK"
)

# --- KPI METRICS ---
st.subheader("📊 Inventory Health Summary")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Unique SKUs", len(df))
col2.metric("Total Inventory Value", f"₹{df['Stock_Value_INR'].sum():,.0f}")
col3.metric("Low-Stock Alerts", int((df["Status"] == "🔴 REORDER NOW").sum()))
col4.metric("Data Issues Fixed", f"{duplicates_removed} dupes, {missing_filled} nulls")

# --- TABS FOR CLEAN DATA & REORDER LIST ---
tab1, tab2, tab3 = st.tabs(["🚨 Reorder Action List", "✅ Cleaned Master Data", "📈 Category Value Chart"])

with tab1:
    reorder_df = df[df["Status"] == "🔴 REORDER NOW"]
    st.write(f"**{len(reorder_df)} items** require immediate restocking:")
    st.dataframe(reorder_df, use_container_width=True)

with tab2:
    st.dataframe(df, use_container_width=True)

with tab3:
    cat_summary = df.groupby("Category")["Stock_Value_INR"].sum()
    st.bar_chart(cat_summary)

# --- EXPORT CLEANED REPORT ---
st.subheader("📥 Export Clean MIS Report")
csv_export = df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download Cleaned Inventory Report (CSV)",
    data=csv_export,
    file_name="cleaned_inventory_reorder_report.csv",
    mime="text/csv",
)
