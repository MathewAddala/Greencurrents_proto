import streamlit as st
import pandas as pd
import random
from datetime import datetime

st.set_page_config(page_title="Community Solar Trading", layout="wide")

# -------------------------
# Initialize Session State
# -------------------------
if "df" not in st.session_state:
    num_households = 30
    num_institutions = 5
    houses_list = [f"House {i}" for i in range(1, num_households + 1)]
    institutions_list = [f"Institution {i}" for i in range(1, num_institutions + 1)]

    data = []
    for h in houses_list:
        generated = round(random.uniform(2, 10), 1)
        consumed = round(random.uniform(1, 8), 1)
        surplus = max(round(generated - consumed, 1), 0)
        price = random.randint(5, 15)
        data.append({"Seller": h, "Type": "Household", "Generated": generated, "Consumed": consumed,
                     "Surplus": surplus, "Price": price})

    for i in institutions_list:
        generated = round(random.uniform(50, 200), 1)
        consumed = round(random.uniform(20, 100), 1)
        surplus = max(round(generated - consumed, 1), 0)
        price = random.randint(3, 12)
        data.append({"Seller": i, "Type": "Institution", "Generated": generated, "Consumed": consumed,
                     "Surplus": surplus, "Price": price})

    st.session_state.df = pd.DataFrame(data)

if "energy_sold" not in st.session_state:
    st.session_state.energy_sold = {s: 0 for s in st.session_state.df["Seller"]}
if "energy_bought" not in st.session_state:
    st.session_state.energy_bought = {s: 0 for s in st.session_state.df["Seller"]}

if "trades" not in st.session_state:
    st.session_state.trades = []
if "trade_history" not in st.session_state:
    st.session_state.trade_history = []

if "page_number" not in st.session_state:
    st.session_state.page_number = 0

# -------------------------
# Sidebar Navigation
# -------------------------
page = st.sidebar.radio("Navigation", ["Marketplace", "Trade Log", "Leaderboard", "Charts", "Export CSV"])
buyers = st.session_state.df["Seller"].tolist()

# -------------------------
# Buyer Selection
# -------------------------
buyer = st.sidebar.selectbox("Select Your House/Institution", buyers)
buyer_type = st.session_state.df.loc[st.session_state.df["Seller"] == buyer, "Type"].values[0]

# -------------------------
# Resimulate Energy
# -------------------------
if st.sidebar.button("Resimulate Energy"):
    for i, row in st.session_state.df.iterrows():
        if row["Type"] == "Household":
            generated = round(random.uniform(2, 10), 1)
            consumed = round(random.uniform(1, 8), 1)
        else:
            generated = round(random.uniform(50, 200), 1)
            consumed = round(random.uniform(20, 100), 1)
        surplus = max(round(generated - consumed, 1), 0)
        st.session_state.df.at[i, "Generated"] = generated
        st.session_state.df.at[i, "Consumed"] = consumed
        st.session_state.df.at[i, "Surplus"] = surplus
    st.success("Energy values updated")

# -------------------------
# Marketplace Page
# -------------------------
if page == "Marketplace":
    st.title("Marketplace")
    search_name = st.text_input("Search Seller")
    min_surplus = st.number_input("Minimum Surplus (kWh)", min_value=0.0, step=0.1)
    max_price = st.number_input("Maximum Price (₹/kWh)", min_value=0, step=1, value=100)
    seller_type = st.multiselect("Seller Type", ["Household", "Institution"], default=["Household", "Institution"])

    # Filter df
    df_filtered = st.session_state.df[
        (st.session_state.df["Seller"] != buyer) &
        (st.session_state.df["Surplus"] >= min_surplus) &
        (st.session_state.df["Price"] <= max_price) &
        (st.session_state.df["Type"].isin(seller_type)) &
        (st.session_state.df["Surplus"] > 0)
    ]
    if search_name:
        df_filtered = df_filtered[df_filtered["Seller"].str.contains(search_name, case=False)]

    sort_option = st.radio("Sort Sellers By", ["Default", "Lowest Price", "Highest Surplus"])
    df_display = df_filtered.copy()
    if sort_option == "Lowest Price":
        df_display = df_display.sort_values(by="Price", ascending=True)
    elif sort_option == "Highest Surplus":
        df_display = df_display.sort_values(by="Surplus", ascending=False)

    # Pagination
    sellers_per_page = 6
    total_pages = (len(df_display) - 1) // sellers_per_page + 1 if len(df_display) > 0 else 1
    st.session_state.page_number = min(st.session_state.page_number, total_pages - 1)
    start_idx = st.session_state.page_number * sellers_per_page
    end_idx = start_idx + sellers_per_page
    df_page = df_display.iloc[start_idx:end_idx]

    # Display sellers in cards
    cols_per_row = 3
    for i in range(0, len(df_page), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, idx in enumerate(range(i, min(i + cols_per_row, len(df_page)))):
            row = df_page.iloc[idx]
            with cols[j]:
                style = "background-color:#f5f5f5; padding:10px; border-radius:8px; margin-bottom:5px;"
                st.markdown(f"<div style='{style}'>", unsafe_allow_html=True)
                st.markdown(f"### {row['Seller']} ({row['Type']})")
                st.markdown(f"Surplus: {row['Surplus']} kWh")
                st.markdown(f"Price: ₹{row['Price']}/kWh")
                st.progress(min(row['Surplus'] / max(row['Generated'], 1), 1))

                seller_name = row["Seller"]
                seller_idx = st.session_state.df.index[st.session_state.df["Seller"] == seller_name][0]

                # Custom claim amount input with max-value fix
                max_claim = row["Surplus"]
                default_value = 1.0 if row["Type"]=="Household" else 10.0
                default_value = min(default_value, max_claim)

                trade_amount = st.number_input(
                    f"Amount to claim (kWh)",
                    min_value=0.0,
                    max_value=max_claim,
                    value=default_value,
                    step=0.1,
                    key=f"{idx}_input"
                )

                price = row["Price"]

                if st.button(f"Claim", key=f"{idx}_trade"):
                    claimed = min(trade_amount, st.session_state.df.at[seller_idx, "Surplus"])
                    if claimed <= 0:
                        st.warning("Cannot claim zero kWh")
                    else:
                        st.session_state.df.at[seller_idx, "Surplus"] -= claimed
                        st.session_state.df.at[seller_idx, "Consumed"] += claimed
                        st.session_state.energy_sold[seller_name] += claimed
                        st.session_state.energy_bought[buyer] += claimed
                        st.session_state.trades.append(
                            f"{buyer} claimed {claimed} kWh from {seller_name} at ₹{price}"
                        )
                        st.session_state.trade_history.append({
                            "buyer": buyer,
                            "seller": seller_name,
                            "amount": claimed,
                            "price": price,
                            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        })
                st.markdown("</div>", unsafe_allow_html=True)

    # Pagination buttons
    col_prev, col_page, col_next = st.columns([1, 2, 1])
    with col_prev:
        if st.button("Previous") and st.session_state.page_number > 0:
            st.session_state.page_number -= 1
    with col_page:
        st.markdown(f"Page {st.session_state.page_number + 1} / {total_pages}")
    with col_next:
        if st.button("Next") and st.session_state.page_number < total_pages - 1:
            st.session_state.page_number += 1

# -------------------------
# Trade Log Page
# -------------------------
elif page == "Trade Log":
    st.title("Trade Log")
    trades_per_page = 10
    total_pages = (len(st.session_state.trade_history)-1)//trades_per_page + 1 if st.session_state.trade_history else 1
    page_num = st.number_input("Page Number", 1, total_pages, 1, key="trade_page")
    start_idx = (page_num-1)*trades_per_page
    end_idx = start_idx + trades_per_page
    df_trades = pd.DataFrame(st.session_state.trade_history)
    if not df_trades.empty:
        st.dataframe(df_trades.iloc[start_idx:end_idx])
    else:
        st.info("No trades yet")

# -------------------------
# Leaderboard Page
# -------------------------
elif page == "Leaderboard":
    st.title("Leaderboard")
    leaderboard_type = st.selectbox("View Leaderboard for", ["Energy Sold", "Energy Bought"])
    entity_type = st.multiselect("Entity Type", ["Household", "Institution"], default=["Household", "Institution"])

    if leaderboard_type == "Energy Sold":
        data_dict = {k: v for k, v in st.session_state.energy_sold.items()
                     if st.session_state.df.loc[st.session_state.df["Seller"]==k, "Type"].values[0] in entity_type}
    else:
        data_dict = {k: v for k, v in st.session_state.energy_bought.items()
                     if st.session_state.df.loc[st.session_state.df["Seller"]==k, "Type"].values[0] in entity_type}

    sorted_items = sorted(data_dict.items(), key=lambda x: x[1], reverse=True)
    lb_per_page = 6
    total_pages = (len(sorted_items)-1)//lb_per_page + 1 if sorted_items else 1
    page_num = st.number_input("Page Number", 1, total_pages, 1, key="lb_page")
    start_idx = (page_num-1)*lb_per_page
    end_idx = start_idx+lb_per_page

    cols_per_row = 3
    for i in range(start_idx, min(end_idx, len(sorted_items)), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, idx in enumerate(range(i, min(i+cols_per_row, len(sorted_items)))):
            seller, val = sorted_items[idx]
            with cols[j]:
                style = "background-color:#f0f0f0; padding:10px; border-radius:8px; margin-bottom:5px;"
                st.markdown(f"<div style='{style}'>", unsafe_allow_html=True)
                st.markdown(f"### {seller}")
                st.markdown(f"{leaderboard_type}: {val:.1f}")
                st.markdown("</div>", unsafe_allow_html=True)

# -------------------------
# Charts Page
# -------------------------
elif page == "Charts":
    st.title("Charts")
    chart_per_page = 10
    df_plot = st.session_state.df.copy()
    total_pages = (len(df_plot)-1)//chart_per_page + 1
    page_num = st.number_input("Page Number", 1, total_pages, 1, key="chart_page")
    start_idx = (page_num-1)*chart_per_page
    end_idx = start_idx+chart_per_page
    df_chart_page = df_plot.iloc[start_idx:end_idx]
    st.bar_chart(df_chart_page.set_index("Seller")[["Generated","Consumed","Surplus"]])

# -------------------------
# Export CSV Page
# -------------------------
elif page == "Export CSV":
    st.title("Export Trade History")
    if st.session_state.trade_history:
        df_export = pd.DataFrame(st.session_state.trade_history)
        st.download_button("Download CSV", df_export.to_csv(index=False), "trade_history.csv")
    else:
        st.info("No trade history to export")

