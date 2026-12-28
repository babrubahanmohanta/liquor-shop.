import os
import pandas as pd
import streamlit as st

st.set_page_config(page_title="My Liquor Shop", page_icon="🏪", layout="wide")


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
              "Sample address", "15-12-2026", 10000]],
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
    st.subheader("📅 Attendance Register")
    st.caption("P = Present, A = Absent, H = Half day, L = Leave, "
               "- = before joining or a future date")
    people = st.session_state.staff.dropna(subset=["Name", "Joining date"])
    joins = {
        n: pd.to_datetime(j, format="%d-%m-%Y", errors="coerce")
        for n, j in zip(people["Name"], people["Joining date"])}
    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
    joins = {n: j for n, j in joins.items() if pd.notna(j) and j <= today}
    if not joins:
        st.info("Add an employee with a joining date (DD-MM-YYYY).")
        return

    months = pd.period_range(min(joins.values()), today, freq="M")
    labels = [m.strftime("%B %Y") for m in months]
    label = st.selectbox("Month", labels, index=len(labels) - 1)
    month = months[labels.index(label)]
    days = pd.date_range(month.start_time, periods=month.days_in_month)
    cols = [f"{d.day} {d:%a}" for d in days]

    records = st.session_state.setdefault("attendance", {})
    rows = []
    for name, joined in joins.items():
        row = {"Name": name}
        for col, d in zip(cols, days):
            open_day = joined <= d <= today
            row[col] = records.get((name, d), "") if open_day else "-"
        rows.append(row)

    config = {c: st.column_config.SelectboxColumn(
        options=["", "P", "A", "H", "L", "-"], width="small") for c in cols}
    config["Name"] = st.column_config.TextColumn(pinned=True)
    marked = st.data_editor(
        pd.DataFrame(rows), hide_index=True, disabled=["Name"],
        column_config=config, key=f"register-{label}")

    if st.button("Save attendance"):
        for _, row in marked.iterrows():
            for col, d in zip(cols, days):
                if joins[row["Name"]] <= d <= today:
                    records[(row["Name"], d)] = row[col]
        st.rerun()

    st.subheader("💰 Salary for this month")
    basis = st.number_input("Salary is divided by how many days?",
                            min_value=1, max_value=31, value=30)
    salaries = dict(zip(people["Name"], people["Salary"].fillna(0)))
    totals = []
    for _, r in marked.iterrows():
        present = sum(r[c] == "P" for c in cols)
        half = sum(r[c] == "H" for c in cols)
        paid = present + half * 0.5
        salary = salaries[r["Name"]]
        pay = min(salary, salary / basis * paid)
        totals.append({
            "Name": r["Name"],
            "Present": present,
            "Half day": half,
            "Absent": sum(r[c] == "A" for c in cols),
            "Leave": sum(r[c] == "L" for c in cols),
            "Paid days": paid,
            "Salary (₹)": round(salary),
            "To pay (₹)": round(pay)})
    st.dataframe(pd.DataFrame(totals), hide_index=True)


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
