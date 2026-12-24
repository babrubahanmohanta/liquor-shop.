import os
import pandas as pd
import streamlit as st

st.set_page_config(page_title="My Liquor Shop", page_icon="🏪", layout="wide")


def staff():
    def staff():
    st.header("👥 Staff")
    st.warning("Anyone with the link can open this page. "
               "Use made-up details only.")
    if "staff" not in st.session_state:
        st.session_state.staff = pd.DataFrame(
            [["EMPLOYEE 1", "Manager", "0000000000",
              "Sample address", "01-12-2026", 20000],
             ["EMPLOYEE 2", "Assistant Manager", "0000000000",
              "Sample address", "07-12-2026", 16000],
             ["EMPLOYEE 3", "Cashier", "0000000000",
              "Sample address", "15-12-2026", 13000]],
            columns=["Name", "Occupation", "Phone", "Address",
                     "Joining date", "Salary"])
    edited = st.data_editor(
        st.session_state.staff, num_rows="dynamic", hide_index=True,
        column_config={
            "Occupation": st.column_config.SelectboxColumn(
                options=["Manager", "Assistant Manager", "Cashier",
                         "Salesman", "Helper", "Security"]),
            "Joining date": st.column_config.TextColumn(
                "Joining date (DD-MM-YYYY)"),
            "Salary": st.column_config.NumberColumn(
                "Monthly salary (₹)", min_value=0, step=500)})
    st.metric("Total monthly salary", f"₹{edited['Salary'].sum():,.0f}")
    if st.button("Save staff"):
        edited["Name"] = edited["Name"].str.upper()
        st.session_state.staff = edited
        st.rerun()
    attendance()


def attendance():
    st.subheader("📅 Attendance")
    people = st.session_state.staff.dropna(subset=["Name", "Joining date"])
    if people.empty:
        st.info("Add an employee with a joining date first.")
        return
    name = st.selectbox("Employee", people["Name"])
    joined = pd.to_datetime(
        people.loc[people["Name"] == name, "Joining date"].iloc[0],
        format="%d-%m-%Y", errors="coerce")
    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
    if pd.isna(joined) or joined > today:
        st.warning("Check the joining date. Use DD-MM-YYYY.")
        return

    days = pd.date_range(joined, today)
    months = list(days.strftime("%B %Y").unique())
    month = st.selectbox("Month", months, index=len(months) - 1)
    days = days[days.strftime("%B %Y") == month]

    records = st.session_state.setdefault("attendance", {})
    sheet = pd.DataFrame({
        "Date": days.strftime("%d-%m-%Y"),
        "Day": days.strftime("%A")})
    sheet["Status"] = [records.get((name, d), "Not marked")
                       for d in sheet["Date"]]
    marked = st.data_editor(
        sheet, hide_index=True, disabled=["Date", "Day"],
        key=f"att-{name}-{month}",
        column_config={"Status": st.column_config.SelectboxColumn(
            options=["Not marked", "Present", "Absent",
                     "Half day", "Leave"], required=True)})
    if st.button("Save attendance"):
        for date, status in zip(marked["Date"], marked["Status"]):
            records[(name, date)] = status
        st.success("Attendance saved for this visit only.")

    counts = marked["Status"].value_counts()
    for box, label in zip(st.columns(4),
                          ["Present", "Absent", "Half day", "Leave"]):
        box.metric(label, int(counts.get(label, 0)))


def price_list():
    st.header("🏷️ Price List")
    spirit = [50, 90, 180, 375, 750, 1000]
    shop = {
        "Rum": (spirit, 750, {"A": 700, "B": 500}),
        "Whisky": (spirit, 750, {"A": 900, "B": 580, "C": 1500}),
        "Vodka": (spirit, 750, {"A": 1100, "B": 760}),
        "Brandy": (spirit, 750, {"A": 850, "B": 600}),
        "Gin": (spirit, 750, {"A": 950, "B": 650}),
        "Tequila": ([50, 750], 750, {"A": 3500, "B": 2500}),
        "Liqueur": ([50, 375, 750], 750, {"A": 2200, "B": 1400}),
        "Wine": ([180, 375, 750], 750, {"A": 1200, "B": 700}),
        "Beer": ([330, 500, 650], 650, {"A": 220, "B": 170}),
    }
    cols = ["Category", "Brand", "Size", "Price"]
    added = (pd.read_csv("items.csv") if os.path.exists("items.csv")
             else pd.DataFrame(columns=cols))

    with st.expander("➕ Add or correct an item"):
        cat = st.selectbox("Category", list(shop), key="new_cat")
        brand = st.text_input("Brand name").strip()
        size = st.selectbox("Bottle size (ml)", shop[cat][0])
        price = st.number_input("Price (₹)", min_value=1, step=10)
        if st.button("Save item"):
            if brand:
                added.loc[len(added)] = [cat, brand, size, price]
                added.to_csv("items.csv", index=False)
                st.success("Item saved.")
            else:
                st.warning("Please type the brand name.")

    samples = [[c, f"{c} Brand {x}", s, round(p * s / base)]
               for c, (sizes, base, brands) in shop.items()
               for x, p in brands.items() for s in sizes]
    items = pd.concat([pd.DataFrame(samples, columns=cols), added])
    items = items.astype({"Size": int, "Price": int})
    items = items.drop_duplicates(["Category", "Brand", "Size"], keep="last")

    category = st.selectbox("Choose category", list(shop))
    search = st.text_input("Search brand")
    base = shop[category][1]
    view = items[items["Category"] == category]
    order = (view.assign(v=view["Price"] / view["Size"] * base)
             .groupby("Brand")["v"].mean())
    order.update(view[view["Size"] == base]
                 .set_index("Brand")["Price"].astype(float))
    table = view.pivot(index="Brand", columns="Size", values="Price")
    table = table.loc[order.sort_values().index]
    table = table[table.index.str.contains(search, case=False, regex=False)]
    table.columns = [f"{s} ml" for s in table.columns]
    st.dataframe(table.map(lambda p: "-" if pd.isna(p) else f"₹{p:.0f}"))


def coming_soon():
    st.info("We will build this section next.")


pages = {
    "Staff": staff,
    "Price List": price_list,
    "Purchases": coming_soon,
    "Sales": coming_soon,
    "Shop Tracker": coming_soon,
    "Expenses": coming_soon,
}
choice = st.sidebar.radio("🏪 My Liquor Shop", list(pages))
pages[choice]()
