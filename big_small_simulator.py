import streamlit as st
import pandas as pd
import random
from io import BytesIO

st.set_page_config(
    page_title="BIG SMALL Simulator",
    page_icon="🎲",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Mobile-friendly spacing and readable tables.
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        padding-left: max(1rem, 3vw);
        padding-right: max(1rem, 3vw);
        max-width: 1500px;
    }
    div[data-testid="stMetric"] {
        padding: 0.65rem;
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 0.65rem;
    }
    div.stButton > button {
        min-height: 2.8rem;
        white-space: normal;
    }
    @media (max-width: 640px) {
        .block-container {
            padding-top: 0.65rem;
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }
        h1 {
            font-size: 1.65rem !important;
        }
        h2, h3 {
            font-size: 1.2rem !important;
        }
        div[data-testid="stMetric"] {
            padding: 0.45rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("🎲 BIG / SMALL Simulator")

# --------------------------------
# SESSION STATE
# --------------------------------

defaults = {
    "started": False,
    "history": [],
    "round_no": 0,
    "initial_bet": 1.0,
    "big_balance": 2000.0,
    "small_balance": 2000.0,
    "combined_balance": 2000.0,
    "big_min_balance": 2000.0,
    "small_min_balance": 2000.0,
    "combined_min_balance": 2000.0,
    "big_bet": 1.0,
    "small_bet": 1.0,
    "combined_big_bet": 1.0,
    "combined_small_bet": 1.0,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------
# HELPER FUNCTIONS
# --------------------------------

def calculate(balance, bet, result, target, initial_bet):
    if balance < bet:
        return {
            "status": "SKIPPED",
            "profit": 0.0,
            "balance": balance,
            "next_bet": bet
        }

    if result == target:
        profit = bet
        next_bet = initial_bet
        status = "WIN"
    else:
        profit = -bet
        next_bet = bet * 2
        status = "LOSS"

    return {
        "status": status,
        "profit": profit,
        "balance": round(balance + profit, 2),
        "next_bet": round(next_bet, 2)
    }


def streak_stats(results, target):
    current = 0
    maximum = 0

    for result in results:
        if result == target:
            current += 1
            maximum = max(maximum, current)
        else:
            current = 0

    return current, maximum


# --------------------------------
# ROUND PROCESSING
# --------------------------------

def process_round(result, mode):
    initial_bet = st.session_state.initial_bet
    round_no = st.session_state.round_no + 1

    # BIG STRATEGY
    bb = st.session_state.big_bet
    big = calculate(
        st.session_state.big_balance,
        bb,
        result,
        "BIG",
        initial_bet
    )

    # SMALL STRATEGY
    sb = st.session_state.small_bet
    small = calculate(
        st.session_state.small_balance,
        sb,
        result,
        "SMALL",
        initial_bet
    )

    # COMBINED STRATEGY
    cb = st.session_state.combined_big_bet
    cs = st.session_state.combined_small_bet
    combined_before = st.session_state.combined_balance
    combined_total = cb + cs

    if combined_before < combined_total:
        combined = {
            "big_status": "SKIPPED",
            "small_status": "SKIPPED",
            "big_profit": 0.0,
            "small_profit": 0.0,
            "profit": 0.0,
            "balance": combined_before,
            "next_big": cb,
            "next_small": cs
        }
    else:
        if result == "BIG":
            bp = cb
            sp = -cs
            bs = "WIN"
            ss = "LOSS"
            next_cb = initial_bet
            next_cs = cs * 2
        else:
            bp = -cb
            sp = cs
            bs = "LOSS"
            ss = "WIN"
            next_cb = cb * 2
            next_cs = initial_bet

        combined_profit = bp + sp
        combined = {
            "big_status": bs,
            "small_status": ss,
            "big_profit": bp,
            "small_profit": sp,
            "profit": combined_profit,
            "balance": round(combined_before + combined_profit, 2),
            "next_big": round(next_cb, 2),
            "next_small": round(next_cs, 2)
        }

    # UPDATE CURRENT BALANCES
    st.session_state.big_balance = big["balance"]
    st.session_state.small_balance = small["balance"]
    st.session_state.combined_balance = combined["balance"]

    # SAVE LOWEST BALANCE REACHED SO FAR (never increases after a recovery)
    st.session_state.big_min_balance = min(
        st.session_state.big_min_balance, big["balance"]
    )
    st.session_state.small_min_balance = min(
        st.session_state.small_min_balance, small["balance"]
    )
    st.session_state.combined_min_balance = min(
        st.session_state.combined_min_balance, combined["balance"]
    )

    # UPDATE NEXT BETS
    st.session_state.big_bet = big["next_bet"]
    st.session_state.small_bet = small["next_bet"]
    st.session_state.combined_big_bet = combined["next_big"]
    st.session_state.combined_small_bet = combined["next_small"]
    st.session_state.round_no = round_no

    # MASTER HISTORY
    st.session_state.history.append({
        "Round": round_no,
        "Mode": mode,
        "Result": result,

        "BIG Bet": bb,
        "BIG Status": big["status"],
        "BIG P/L": big["profit"],
        "BIG Balance": big["balance"],
        "BIG Minimum Balance": st.session_state.big_min_balance,
        "BIG Next Bet": big["next_bet"],

        "SMALL Bet": sb,
        "SMALL Status": small["status"],
        "SMALL P/L": small["profit"],
        "SMALL Balance": small["balance"],
        "SMALL Minimum Balance": st.session_state.small_min_balance,
        "SMALL Next Bet": small["next_bet"],

        "Combined BIG Bet": cb,
        "Combined SMALL Bet": cs,
        "Combined Total Bet": combined_total,
        "Combined BIG Status": combined["big_status"],
        "Combined SMALL Status": combined["small_status"],
        "Combined BIG P/L": combined["big_profit"],
        "Combined SMALL P/L": combined["small_profit"],
        "Combined Net P/L": combined["profit"],
        "Combined Balance": combined["balance"],
        "Combined Minimum Balance": st.session_state.combined_min_balance,
        "Next Combined BIG Bet": combined["next_big"],
        "Next Combined SMALL Bet": combined["next_small"]
    })


# --------------------------------
# CONTROL PANEL
# --------------------------------

with st.expander(
    "⚙️ Starting Settings  |  START / RESET",
    expanded=not st.session_state.started
):
    setting_col1, setting_col2 = st.columns(2)

    with setting_col1:
        starting_balance = st.number_input(
            "Starting Balance (₹)",
            min_value=1.0,
            value=2000.0,
            step=100.0,
            key="starting_balance_input"
        )

    with setting_col2:
        starting_bet = st.number_input(
            "Starting Bet (₹)",
            min_value=0.01,
            value=1.0,
            step=1.0,
            key="starting_bet_input"
        )

    if st.button(
        "START / RESET",
        type="primary",
        use_container_width=True
    ):
        st.session_state.started = True
        st.session_state.history = []
        st.session_state.round_no = 0
        st.session_state.initial_bet = starting_bet

        st.session_state.big_balance = starting_balance
        st.session_state.small_balance = starting_balance
        st.session_state.combined_balance = starting_balance

        # Reset all three minimums to the new starting balance.
        st.session_state.big_min_balance = starting_balance
        st.session_state.small_min_balance = starting_balance
        st.session_state.combined_min_balance = starting_balance

        st.session_state.big_bet = starting_bet
        st.session_state.small_bet = starting_bet
        st.session_state.combined_big_bet = starting_bet
        st.session_state.combined_small_bet = starting_bet
        st.rerun()


# --------------------------------
# ROUND CONTROLS - MAIN PAGE
# --------------------------------

if st.session_state.started:
    st.subheader("🎮 Round Controls")
    control1, control2, control3 = st.columns(3)

    with control1:
        if st.button("▶ NEXT ROUND", type="primary", use_container_width=True):
            process_round(random.choice(["BIG", "SMALL"]), "RANDOM")
            st.rerun()

    with control2:
        if st.button("🔵 BIG", use_container_width=True):
            process_round("BIG", "MANUAL BIG")
            st.rerun()

    with control3:
        if st.button("🟠 SMALL", use_container_width=True):
            process_round("SMALL", "MANUAL SMALL")
            st.rerun()

    st.caption(f"Total rounds: {st.session_state.round_no}")

    # Live minimum balances remain visible above the tables.
    st.subheader("📉 Lowest Balance Reached (Live)")
    min_col1, min_col2, min_col3 = st.columns(3)

    with min_col1:
        st.metric("🔵 BIG Minimum", f"₹{st.session_state.big_min_balance:,.2f}")
    with min_col2:
        st.metric("🟠 SMALL Minimum", f"₹{st.session_state.small_min_balance:,.2f}")
    with min_col3:
        st.metric("🟣 Combined Minimum", f"₹{st.session_state.combined_min_balance:,.2f}")

    # --------------------------------
    # MAIN DASHBOARD
    # --------------------------------

    history = st.session_state.history
    results = [row["Result"] for row in history]

    total_big = results.count("BIG")
    total_small = results.count("SMALL")

    _, max_big = streak_stats(results, "BIG")
    _, max_small = streak_stats(results, "SMALL")

    big_wins = sum(row["BIG Status"] == "WIN" for row in history)
    big_losses = sum(row["BIG Status"] == "LOSS" for row in history)
    small_wins = sum(row["SMALL Status"] == "WIN" for row in history)
    small_losses = sum(row["SMALL Status"] == "LOSS" for row in history)

    combined_wins = sum(
        (row["Combined BIG Status"] == "WIN") +
        (row["Combined SMALL Status"] == "WIN")
        for row in history
    )
    combined_losses = sum(
        (row["Combined BIG Status"] == "LOSS") +
        (row["Combined SMALL Status"] == "LOSS")
        for row in history
    )

    st.subheader("📊 Strategy Performance Dashboard")

    summary = pd.DataFrame([
        {
            "Strategy": "🔵 BIG",
            "Total Count": total_big,
            "Maximum Streak": max_big,
            "Balance (₹)": st.session_state.big_balance,
            "Minimum Balance (₹)": st.session_state.big_min_balance,
            "Net P/L (₹)": sum(row["BIG P/L"] for row in history),
            "W / L": f"{big_wins} / {big_losses}",
            "Next Bet (₹)": st.session_state.big_bet
        },
        {
            "Strategy": "🟠 SMALL",
            "Total Count": total_small,
            "Maximum Streak": max_small,
            "Balance (₹)": st.session_state.small_balance,
            "Minimum Balance (₹)": st.session_state.small_min_balance,
            "Net P/L (₹)": sum(row["SMALL P/L"] for row in history),
            "W / L": f"{small_wins} / {small_losses}",
            "Next Bet (₹)": st.session_state.small_bet
        },
        {
            "Strategy": "🟣 Combined",
            "Total Count": st.session_state.round_no,
            "Maximum Streak": max(max_big, max_small),
            "Balance (₹)": st.session_state.combined_balance,
            "Minimum Balance (₹)": st.session_state.combined_min_balance,
            "Net P/L (₹)": sum(row["Combined Net P/L"] for row in history),
            "W / L": f"{combined_wins} / {combined_losses}",
            "Next Bet (₹)": (
                f'{st.session_state.combined_big_bet:g} + '
                f'{st.session_state.combined_small_bet:g}'
            )
        }
    ])

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------
    # MASTER HISTORY
    # --------------------------------

    st.divider()
    st.subheader("📚 Complete Master History")

    if history:
        # Newest round first; history remains stored chronologically.
        df = (
            pd.DataFrame(history)
            .iloc[::-1]
            .reset_index(drop=True)
        )

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            height=450
        )

        # --------------------------------
        # EXPORT
        # --------------------------------

        st.divider()
        st.subheader("📥 Export History")

        csv_data = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Download CSV",
            data=csv_data,
            file_name="big_small_history.csv",
            mime="text/csv",
            use_container_width=True
        )

        excel_buffer = BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            df.to_excel(
                writer,
                index=False,
                sheet_name="Master History"
            )
            summary.to_excel(
                writer,
                index=False,
                sheet_name="Strategy Performance"
            )

        st.download_button(
            "Download Excel",
            data=excel_buffer.getvalue(),
            file_name="big_small_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    else:
        st.info("No rounds played yet.")

else:
    st.info(
        "Open Starting Settings, enter your starting balance and bet, "
        "then press START / RESET. Round controls and results will appear here."
    )

st.divider()
st.caption(
    "Educational simulator only. "
    "No real betting platform connected."
)
