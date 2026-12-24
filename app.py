import pandas as pd
import streamlit as st

st.title("🏪 My Liquor Shop")
st.caption("Made-up brands and prices for testing")

SPIRIT = [50, 90, 180, 375, 750, 1000]

# Category: (bottle sizes, size the prices below are for, brand prices)
shop = {
    "Rum": (SPIRIT, 750, {"A": 700, "B": 500}),
    "Whisky": (SPIRIT, 750, {"A": 900, "B": 580, "C": 1500}),
    "Vodka": (SPIRIT, 750, {"A": 1100, "B": 760}),
    "Brandy": (SPIRIT, 750, {"A": 850, "B": 600}),
    "Gin": (SPIRIT, 750, {"A": 950, "B": 650}),
    "Tequila": ([50, 750], 750, {"A": 3500, "B": 2500}),
    "Liqueur": ([50, 375, 750], 750, {"A": 2200, "B": 1400}),
    "Wine": ([180, 375, 750], 750, {"A": 1200, "B": 700}),
    "Beer": ([330, 500, 650], 650, {"A": 220, "B": 170}),
}

category = st.selectbox("Choose category", list(shop))
search = st.text_input("Search brand")
sizes, base, brands = shop[category]

rows = []
for letter, price in sorted(brands.items(), key=lambda item: item[1]):
    name = f"{category} Brand {letter}"
    if search.lower() in name.lower():
        row = {"Brand": name}
        for size in sizes:
            row[f"{size} ml"] = f"₹{round(price * size / base)}"
        rows.append(row)

if rows:
    st.dataframe(pd.DataFrame(rows), hide_index=True)
else:
    st.info("No brand found.")
