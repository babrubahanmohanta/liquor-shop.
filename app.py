import os
import pandas as pd
import streamlit as st

st.set_page_config(page_title="My Liquor Shop", page_icon="🏪", layout="wide")


def banner(title, subtitle):
    st.markdown(f"""
<div style="background:linear-gradient(135deg,#3b0d1f,#8a1c3c);
padding:24px;border-radius:14px;margin-bottom:16px">
<h2 style="color:white;margin:0">{title}</h2>
<p style="color:#f5d7df;margin:0">{subtitle}</p>
</div>""", unsafe_allow_html=True)


def price_chart():
    banner("🏷️ Price Chart", "Find and update prices quickly")
    spirit = [50, 90, 180, 375, 750, 1000]
    # Category: (icon, sizes, main size, sample prices for main size)
    shop = {
        "Rum": ("🥃", spirit, 750, {"A": 700, "B": 500}),
        "Whisky": ("🥃", spirit, 750, {"A": 900, "B": 580, "C": 1500}),
        "Vodka": ("🍸", spirit, 750, {"A": 1100, "B": 760}),
        "Brandy": ("🥃", spirit, 750, {"A": 850, "B": 600}),
        "Gin": ("🍸", spirit, 750, {"A": 950, "B": 650}),
        "Tequila": ("🍹", [50, 750], 750, {"A": 3500, "B": 2500}),
        "Liqueur": ("🍹", [50, 375, 750], 750, {"A": 2200, "B": 1400}),
        "Wine": ("🍷", [180, 375, 750], 750, {"A": 1200, "B": 700}),
        "Beer": ("🍺", [330, 500, 650], 650, {"A": 220, "B": 170}),
    }
    cols = ["Category", "Brand", "Size", "Price"]
    if os.path.exists("chart.csv"):
        items = pd.read_csv("chart.csv")
    else:
        items = pd.DataFrame(
            [[c, f"{c} Brand {x}", s, round(p * s / base)]
             for c, (_, sizes, base, brands) in shop.items()
             for x, p in brands.items() for s in sizes], columns=cols)
        if os.path.exists("items.csv"):
            items = pd.concat([items, pd.read_csv("items.csv")])
    items = items.drop_duplicates(["Category", "Brand", "Size"], keep="last")

    category = st.radio("Category", list(shop), horizontal=True,
                        format_func=lambda c: f"{shop[c][0]} {c}")
    _, sizes, base, _ = shop[category]
    view = items[items["Category"] == category]
    prices = {(r.Brand, r.Size): r.Price for r in view.itertuples()}

    def rank(brand):
        if (brand, base) in prices:
            return prices[(brand, base)]
        found = [p / s * base for (b, s), p in prices.items() if b == brand]
        return sum(found) / len(found)

    brands = sorted(view["Brand"].unique(), key=rank)
    labels = [f"{s} ml" for s in sizes]
    table = pd.DataFrame(
        [[b] + [prices.get((b, s)) for s in sizes] for b in brands],
        columns=["Brand"] + labels)
    table = table.astype({label: "float" for label in labels})
    money = {label: st.column_config.NumberColumn(
        label, min_value=1, step=1, format="₹%d") for label in labels}
    money["Brand"] = st.column_config.TextColumn(pinned=True)
    view_tab, edit_tab = st.tabs(["👀 View prices", "✏️ Edit prices"])
    

    with view_tab:
        search = st.text_input("🔍 Search any brand",
                               placeholder="Type a brand name").strip()
        if search:
            found = items[items["Brand"].str.contains(
                search, case=False, regex=False)]
            if found.empty:
                st.info("No brand found. Check the spelling.")
            else:
                st.dataframe(found.sort_values("Price"), hide_index=True,
                             width="stretch")
        else:
            st.caption(f"{len(table)} brands, lowest price first")
            st.dataframe(table, hide_index=True, width="stretch",
                         column_config=money)
        st.download_button("⬇️ Download full price list",
                           items.to_csv(index=False),
                           "price_list.csv", "text/csv")

    with edit_tab:
        st.info("Change a price, or add a brand in the empty bottom row. "
                "Then press Save.")
        version = st.session_state.get("chart_version", 0)
        edited = st.data_editor(
            table, num_rows="dynamic", hide_index=True, column_config=money,
            key=f"chart-{category}-{version}")
        if st.button("💾 Save changes", type="primary"):
            new = edited.dropna(subset=["Brand"]).copy()
            new["Brand"] = new["Brand"].astype(str).str.strip().str.upper()
            new = new[new["Brand"] != ""]
            long = new.melt(id_vars="Brand", var_name="Size",
                            value_name="Price").dropna(subset=["Price"])
            long["Size"] = long["Size"].str.replace(" ml", "").astype(int)
            long["Category"] = category
            other = items[items["Category"] != category]
            pd.concat([other, long[cols]]).to_csv("chart.csv", index=False)
            st.session_state.chart_version = version + 1
            st.rerun()


def staff():
    banner("👥 Staff", "Employee details, attendance and salary")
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
               "- = before joining or a future date, None = not marked")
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

def purchases():
    banner("📦 Purchases", "Record the stock you buy")
    spirit = [50, 90, 180, 375, 750, 1000]
    sizes = {"Rum": spirit, "Whisky": spirit, "Vodka": spirit,
             "Brandy": spirit, "Gin": spirit, "Tequila": [50, 750],
             "Liqueur": [50, 375, 750], "Wine": [180, 375, 750],
             "Beer": [330, 500, 650]}
    cols = ["Date", "Category", "Brand", "Size", "Quantity",
            "Buying price", "Invoice"]
    if os.path.exists("purchases.csv"):
        data = pd.read_csv("purchases.csv",
                           dtype={"Brand": str, "Invoice": str})
    else:
        data = pd.DataFrame(columns=cols)

    today = pd.Timestamp.now(tz="Asia/Kolkata").date()
    with st.container(border=True):
        a, b, c = st.columns(3)
        date = a.date_input("Date", today, format="DD-MM-YYYY")
        category = b.selectbox("Category", list(sizes))
        size = c.selectbox("Bottle size (ml)", sizes[category])
        d, e, f = st.columns(3)
        brand = d.text_input("Brand name").strip().upper()
        quantity = e.number_input("Number of bottles", min_value=1)
        price = f.number_input("Buying price per bottle (₹)", min_value=1.0)
        invoice = st.text_input("Invoice number")
        if st.button("➕ Add purchase", type="primary"):
            if brand:
                data.loc[len(data)] = [str(date), category, brand, size,
                                       quantity, price, invoice]
                data.to_csv("purchases.csv", index=False)
                st.success("Purchase added.")
            else:
                st.warning("Please type the brand name.")

    this_month = data["Date"].astype(str).str.startswith(str(today)[:7])
    cost = data["Quantity"] * data["Buying price"]
    st.metric("Bought this month", f"₹{cost[this_month].sum():,.0f}")

    st.subheader("Purchase history")
    edited = st.data_editor(data, num_rows="dynamic", hide_index=True)
    if st.button("💾 Save corrections"):
        edited.to_csv("purchases.csv", index=False)
        st.rerun()
def coming_soon():
    st.info("We will build this section next.")


pages = {
    "🏷️ Price Chart": price_chart,
    "👥 Staff": staff,
    "📦 Purchases": purchases,,
    "💵 Sales": coming_soon,
    "📍 Shop Tracker": coming_soon,
    "🧾 Expenses": coming_soon,
}
choice = st.sidebar.radio("🏪 My Liquor Shop", list(pages))
pages[choice]()
