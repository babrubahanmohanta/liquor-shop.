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

def load_table(file, texts, numbers):
    if os.path.exists(file):
        df = pd.read_csv(file, dtype=str)
    else:
        df = pd.DataFrame(columns=texts + numbers)
    df[texts] = df[texts].fillna("").astype(str)
    df[numbers] = df[numbers].apply(pd.to_numeric).fillna(0).astype(float)
    return df[texts + numbers]


def calculate(df):
    df = df.copy()
    df["Bottles"] = df["Cases"] * df["Per case"] + df["Loose"]
    less = df["Discount"].where(df["Discount type"] != "%",
                                df["Actual price"] * df["Discount"] / 100)
    df["Final price"] = (df["Actual price"] - less).clip(lower=0).round(2)
    df["Total"] = (df["Bottles"] * df["Final price"]).round(2)
    df["Good bottles"] = (df["Bottles"] - df["Damaged"]).clip(lower=0)
    return df


def purchases():
    banner("📦 Purchases", "Stock from the depot")
    spirit = [50, 90, 180, 375, 750, 1000]
    sizes = {"Rum": spirit, "Whisky": spirit, "Vodka": spirit,
             "Brandy": spirit, "Gin": spirit, "Tequila": [50, 750],
             "Liqueur": [50, 375, 750], "Wine": [180, 375, 750],
             "Beer": [330, 500, 650]}
    buy_tab, list_tab = st.tabs(["🧾 Purchase entry", "📝 Depot list"])

    with buy_tab:
        data = load_table(
            "purchases_v2.csv",
            ["Date", "Supplier", "Invoice", "Category", "Brand",
             "Discount type", "Payment", "Received by"],
            ["Size", "Cases", "Per case", "Loose", "Actual price",
             "Discount", "Damaged"])
        today = pd.Timestamp.now(tz="Asia/Kolkata").date()

        a, b, c = st.columns(3)
        date = a.date_input("Date", today, format="DD-MM-YYYY")
        supplier = b.text_input("Supplier", "OSBC Depot")
        invoice = c.text_input("Invoice number")
        a, b, c = st.columns(3)
        category = a.selectbox("Category", list(sizes))
        brand = b.text_input("Brand name").strip().upper()
        size = c.selectbox("Bottle size (ml)", sizes[category])
        a, b, c = st.columns(3)
        cases = a.number_input("Cases", min_value=0)
        per_case = b.number_input("Bottles per case", min_value=0, value=12)
        loose = c.number_input("Loose bottles", min_value=0)
        a, b, c = st.columns(3)
        actual = a.number_input("Actual price per bottle (₹)", min_value=0.0)
        kind = b.selectbox("Discount type", ["%", "₹ per bottle"])
        discount = c.number_input("Discount (0 if unknown)", min_value=0.0)
        a, b, c = st.columns(3)
        payment = a.selectbox("Payment", ["Pending", "Paid"])
        if "staff" in st.session_state:
            names = st.session_state.staff["Name"].dropna().tolist()
            received = b.selectbox("Received by", names)
        else:
            received = b.text_input("Received by")
        damaged = c.number_input("Damaged bottles", min_value=0)

        row = [str(date), supplier, invoice, category, brand, kind, payment,
               received or "", size, cases, per_case, loose, actual,
               discount, damaged]
        preview = calculate(pd.DataFrame([row], columns=data.columns)).iloc[0]
        a, b, c = st.columns(3)
        a.metric("Total bottles", f"{preview['Bottles']:.0f}")
        b.metric("Price after discount", f"₹{preview['Final price']:,.2f}")
        c.metric("Total amount", f"₹{preview['Total']:,.2f}")

        if st.button("➕ Add purchase", type="primary"):
            if not brand or preview["Bottles"] == 0 or actual == 0:
                st.warning("Enter the brand, quantity and actual price.")
            elif damaged > preview["Bottles"]:
                st.warning("Damaged bottles are more than total bottles.")
            elif kind == "%" and discount > 100:
                st.warning("Discount cannot be more than 100%.")
            else:
                data.loc[len(data)] = row
                data.to_csv("purchases_v2.csv", index=False)
                st.success("Purchase added.")

        full = calculate(data)
        month = full["Date"].str.startswith(str(today)[:7])
        a, b = st.columns(2)
        a.metric("Bought this month", f"₹{full[month]['Total'].sum():,.0f}")
        b.metric("Payment pending",
                 f"₹{full[full['Payment'] == 'Pending']['Total'].sum():,.0f}")

        st.subheader("Purchase history")
        edited = st.data_editor(
            full, num_rows="dynamic", hide_index=True,
            disabled=["Bottles", "Final price", "Total", "Good bottles"])
        if st.button("💾 Save corrections"):
            edited[data.columns].to_csv("purchases_v2.csv", index=False)
            st.rerun()

    with list_tab:
        st.write("Manager: write what the shop needs from the depot.")
        wanted = load_table(
            "depot_list.csv", ["Category", "Brand", "Status", "Note"],
            ["Size", "Cases", "Loose"])
        new_list = st.data_editor(
            wanted, num_rows="dynamic", hide_index=True,
            column_config={
                "Category": st.column_config.SelectboxColumn(
                    options=list(sizes)),
                "Status": st.column_config.SelectboxColumn(
                    options=["Needed", "Ordered", "Received"])})
        if st.button("💾 Save list"):
            new_list.to_csv("depot_list.csv", index=False)
            st.rerun()
        st.download_button("⬇️ Download depot list",
                           new_list.to_csv(index=False),
                           "depot_list.csv", "text/csv")
def book_read(file, cols):
    if os.path.exists(file):
        return pd.read_csv(file)
    return pd.DataFrame(columns=cols)


def book_table(title, file, date, texts, numbers):
    st.markdown(f"**{title}**")
    data = book_read(file, ["Date"] + texts + numbers)
    rows = data[data["Date"] == date][texts + numbers].reset_index(drop=True)
    rows[texts] = rows[texts].fillna("").astype(str)
    rows[numbers] = rows[numbers].apply(pd.to_numeric).fillna(0).astype(float)
    version = st.session_state.get("book_version", 0)
    edited = st.data_editor(rows, num_rows="dynamic", hide_index=True,
                            key=f"{file}-{date}-{version}")
    edited[numbers] = edited[numbers].fillna(0)
    return data, edited


def daily_book():
    banner("💵 Daily Book", "Sales, cash, credit and expenses")
    st.warning("Use made-up names and amounts for now.")
    day_tab, month_tab = st.tabs(["📝 Daily entry", "📊 Monthly report"])
    today = pd.Timestamp.now(tz="Asia/Kolkata").date()

    with day_tab:
        date = str(st.date_input("Date", today, format="DD-MM-YYYY",
                                 key="book_date"))
        daily = book_read("daily.csv", ["Date"])
        match = daily[daily["Date"] == date]
        old = match.iloc[0].to_dict() if len(match) else {}

        def money(label, col):
            return st.number_input(label, min_value=0.0,
                                   value=float(old.get(col, 0)),
                                   key=f"{col}-{date}")

        sale = money("Today's total sale, before discount (₹)", "Sale")
        discount = money("Discount given (₹)", "Discount")
        credit = book_table("Credit (name, given, repaid)", "credit.csv",
                            date, ["Name"], ["Given", "Repaid"])
        broken = book_table("Breakage (value in ₹ for all bottles)",
                            "breakage.csv", date, ["Brand"],
                            ["Size", "Bottles", "Value"])
        spent = book_table("Expenses paid from cash", "expenses.csv",
                           date, ["Detail"], ["Amount"])
        given = credit[1]["Given"].sum()
        repaid = credit[1]["Repaid"].sum()
        breakage = broken[1]["Value"].sum()
        expense = spent[1]["Amount"].sum()

        st.subheader("💰 Cash counting")
        counts = {}
        boxes = st.columns(3)
        for i, note in enumerate([500, 200, 100, 50, 20, 10, 5, 2, 1]):
            counts[note] = boxes[i % 3].number_input(
                f"Number of ₹{note}", min_value=0,
                value=int(old.get(f"N{note}", 0)), key=f"N{note}-{date}")
        cash = sum(note * count for note, count in counts.items())
        st.metric("Cash counted", f"₹{cash:,.0f}")
        opening = money("Opening change kept in the drawer (₹)", "Opening")
        online = money("Online total: Paytm, PhonePe (₹)", "Online")
        card = money("Card total (₹)", "Card")

        collection = cash - opening + online + card
        st.metric("Today's Collection", f"₹{collection:,.0f}")
        expected = sale - discount - given + repaid - expense
        difference = round(collection - expected, 2)
        a, b, c = st.columns(3)
        a.metric("Today's sale", f"₹{sale:,.0f}")
        b.metric("Today's credit", f"₹{given:,.0f}")
        c.metric("Collection", f"₹{collection:,.0f}")
        if difference == 0:
            st.success(f"Money matches: ₹{expected:,.0f}")
        elif difference < 0:
            st.error(f"Short by ₹{-difference:,.2f}")
        else:
            st.warning(f"Extra ₹{difference:,.2f}")

        if st.button("💾 Save day", type="primary"):
            record = {"Date": date, "Sale": sale, "Discount": discount,
                      "Credit": given, "Repaid": repaid,
                      "Collection": collection, "Breakage": breakage,
                      "Expense": expense, "Difference": difference,
                      "Opening": opening, "Online": online, "Card": card}
            record.update({f"N{n}": c for n, c in counts.items()})
            rows = daily[daily["Date"] != date].to_dict("records") + [record]
            pd.DataFrame(rows).to_csv("daily.csv", index=False)
            for file, (data, edited) in [("credit.csv", credit),
                                         ("breakage.csv", broken),
                                         ("expenses.csv", spent)]:
                other = data[data["Date"] != date].to_dict("records")
                new = edited.assign(Date=date).to_dict("records")
                pd.DataFrame(other + new, columns=data.columns).to_csv(
                    file, index=False)
            st.session_state.book_version = (
                st.session_state.get("book_version", 0) + 1)
            st.rerun()

    with month_tab:
        daily = book_read("daily.csv", ["Date"])
        months = sorted(set(daily["Date"].astype(str).str[:7])
                        | {str(today)[:7]}, reverse=True)
        month = pd.Period(st.selectbox("Month", months), freq="M")
        days = pd.date_range(month.start_time, periods=month.days_in_month)
        names = ["Sale", "Discount", "Credit", "Repaid", "Collection",
                 "Breakage", "Expense", "Difference"]
        report = (daily.set_index("Date")
                  .reindex(index=days.strftime("%Y-%m-%d"), columns=names)
                  .apply(pd.to_numeric).fillna(0))
        st.caption(f"{month.days_in_month} days in this month")
        boxes = st.columns(4)
        for i, name in enumerate(names):
            boxes[i % 4].metric(f"Total {name.lower()}",
                                f"₹{report[name].sum():,.0f}")
        st.dataframe(report)
        st.download_button("⬇️ Download report", report.to_csv(),
                           f"report-{month}.csv", "text/csv")
def stock_count():
    banner("📋 Stock Count", "Bottles in the shop and godown")
    keys = ["Category", "Brand", "Size"]
    chart = book_read("chart.csv", keys + ["Price"])
    if chart.empty:
        st.info("First open Price Chart, then Edit prices, "
                "and press Save changes once.")
        return
    chart = chart.drop_duplicates(keys, keep="last")
    cols = ["Date"] + keys + ["Shop", "Invoice price", "Cases",
                              "Per case", "Loose"]
    data = book_read("stock_now.csv", cols)

    options = {f"{r.Brand} | {int(r.Size)} ml | {r.Category}": r
               for r in chart.itertuples()}
    pick = st.selectbox("🔍 Search brand and size", list(options),
                        index=None, placeholder="Type a brand name")
    if pick:
        item = options[pick]
        same = ((data["Category"] == item.Category)
                & (data["Brand"] == item.Brand)
                & (data["Size"] == item.Size))
        old = data[same].iloc[-1] if same.any() else {}

        def box(label, col, start=0):
            return st.number_input(label, min_value=0,
                                   value=int(old.get(col, start)),
                                   key=f"{col}-{pick}")

        st.metric("Actual price (from Price Chart)", f"₹{item.Price:,.0f}")
        invoice = st.number_input(
            "Invoice price per bottle (₹)", min_value=0.0,
            value=float(old.get("Invoice price", 0)), key=f"inv-{pick}")
        a, b = st.columns(2)
        with a:
            st.markdown("**Shop**")
            shop_qty = box("Bottles in the shop", "Shop")
        with b:
            st.markdown("**Godown**")
            cases = box("Cases", "Cases")
            per_case = box("Bottles per case", "Per case", 12)
            loose = box("Loose bottles", "Loose")

        a, b = st.columns(2)
        if a.button("💾 Save item", type="primary"):
            today = str(pd.Timestamp.now(tz="Asia/Kolkata").date())
            row = [today, item.Category, item.Brand, item.Size,
                   shop_qty, invoice, cases, per_case, loose]
            rows = data[~same].to_dict("records")
            rows.append(dict(zip(cols, row)))
            pd.DataFrame(rows, columns=cols).to_csv("stock_now.csv",
                                                    index=False)
            st.rerun()
        if same.any() and b.button("🗑️ Remove item"):
            data[~same].to_csv("stock_now.csv", index=False)
            st.rerun()

    st.subheader("Stock list")
    if data.empty:
        st.info("No stock saved yet.")
        return
    view = data.merge(chart[keys + ["Price"]], on=keys, how="left")
    view = view.rename(columns={"Price": "Actual price"})
    view["Godown"] = view["Cases"] * view["Per case"] + view["Loose"]
    view["Total bottles"] = view["Shop"] + view["Godown"]
    view["Actual value"] = view["Total bottles"] * view["Actual price"]
    view["Invoice value"] = view["Total bottles"] * view["Invoice price"]

    a, b, c = st.columns(3)
    a.metric("Total bottles", f"{view['Total bottles'].sum():,.0f}")
    b.metric("Actual value", f"₹{view['Actual value'].sum():,.0f}")
    c.metric("Invoice value", f"₹{view['Invoice value'].sum():,.0f}")
    st.dataframe(view, hide_index=True)
    st.download_button("⬇️ Download stock list", view.to_csv(index=False),
                       "stock_list.csv", "text/csv")
def expenses():
    banner("🧾 Expenses", "Monthly bills and spending")
    today = pd.Timestamp.now(tz="Asia/Kolkata").date()
    cols = ["Date", "Detail", "Amount"]
    bills = book_read("bills.csv", cols)

    with st.form("bill", clear_on_submit=True):
        st.markdown("**Add a bill paid online or by bank**")
        date = st.date_input("Date", today, format="DD-MM-YYYY")
        detail = st.selectbox("Type", ["Rent", "Electricity", "Licence fee",
                                       "Salary", "Transport", "Other"])
        amount = st.number_input("Amount (₹)", min_value=0)
        if st.form_submit_button("➕ Add") and amount > 0:
            bills.loc[len(bills)] = [str(date), detail, amount]
            bills.to_csv("bills.csv", index=False)

    cash = book_read("expenses.csv", cols)
    everything = pd.DataFrame(
        cash[cols].assign(Paid="Cash").to_dict("records")
        + bills.assign(Paid="Online/Bank").to_dict("records"),
        columns=cols + ["Paid"])
    everything["Date"] = everything["Date"].astype(str)
    everything["Amount"] = pd.to_numeric(everything["Amount"]).fillna(0)

    months = sorted(set(everything["Date"].str[:7]) | {str(today)[:7]},
                    reverse=True)
    month = st.selectbox("Month", months)
    view = everything[everything["Date"].str.startswith(month)]
    st.metric("Total expenses", f"₹{view['Amount'].sum():,.0f}")
    st.dataframe(view.sort_values("Date"), hide_index=True)
    st.download_button("⬇️ Download", view.to_csv(index=False),
                       f"expenses-{month}.csv", "text/csv")
def coming_soon():
    st.info("We will build this section next.")


pages = {
    "🏷️ Price Chart": price_chart,
    "👥 Staff": staff,
    "📦 Purchases": purchases,
    "💵 Daily Book": daily_book,
    "📋 Stock Count": stock_count,
    "🧾 Expenses": expenses,
}
choice = st.sidebar.radio("🏪 My Liquor Shop", list(pages))
pages[choice]()
