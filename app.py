import pandas as pd
import streamlit as st

st.title("🏪 My Liquor Shop")
st.caption("Made-up sample prices")

data = pd.DataFrame(
    [["Whisky", "Brand C", 400, 790, 1550],
     ["Whisky", "Brand A", 150, 300, 580],
     ["Whisky", "Brand B", 220, 440, 860],
     ["Rum", "Brand D", 130, 260, 500],
     ["Vodka", "Brand E", 200, 390, 760]],
    columns=["Category", "Brand", "180 ml", "375 ml", "750 ml"])

category = st.selectbox("Choose category", data["Category"].unique())
search = st.text_input("Search brand")

shown = data[(data["Category"] == category)
             & data["Brand"].str.contains(search, case=False, regex=False)]

st.dataframe(shown.sort_values("750 ml").drop(columns="Category"),
             hide_index=True)
