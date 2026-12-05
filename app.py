import altair as alt
import calendar
import datetime
import io
import re
import speech_recognition as sr
import streamlit as st
from streamlit_local_storage import LocalStorage
from translations import CATEGORIES, CATEGORY_KEYWORDS, LANGUAGES, UI

st.set_page_config(page_title="Quick Expense Log", page_icon="💸", layout="wide")

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; max-width: 1080px; }
    .hero-banner {
        background: linear-gradient(135deg, #10B981 0%, #3B82F6 100%);
        padding: 1.4rem 1.8rem; border-radius: 16px; color: white; margin-bottom: 1.2rem;
    }
    .hero-banner h1 { margin: 0; font-size: 2rem; }
    .hero-banner p { margin: 0.3rem 0 0; opacity: 0.92; }
    div[data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.2);
        padding: 1rem; border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def detect_category(text):
    lower = text.lower()
    for cat, words in CATEGORY_KEYWORDS.items():
        if any(w in lower for w in words):
            return cat
    return "📦 Other"


def parse_voice_expense(spoken):
    num_match = re.search(r"\d+(?:\.\d+)?", spoken)
    amount = float(num_match.group()) if num_match else 0.0
    cleaned = spoken.replace(num_match.group(), "") if num_match else spoken
    cleaned = re.sub(r"\b(paid|spent|bought|for|on|at|rupees|rupee|rs|inr)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = " ".join(cleaned.split()).strip(" ,.-").capitalize()
    return cleaned, amount, CATEGORIES.index(detect_category(spoken))


localS = LocalStorage()

for key, default in [
    ("expenses", []), ("ls_loaded", False), ("last_audio", None),
    ("voice_item", ""), ("voice_amount", 0.0), ("voice_cat_index", 0), ("voice_heard", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state.ls_loaded:
    saved_data = localS.getItem("quick_expense_log")
    if isinstance(saved_data, list):
        st.session_state.expenses = saved_data
        st.session_state.ls_loaded = True


def save_expenses():
    localS.setItem("quick_expense_log", st.session_state.expenses)
    st.session_state.ls_loaded = True


with st.sidebar:
    selected_lang = st.selectbox("🌐 Language / భాష", list(LANGUAGES.keys()), index=0)
    speech_lang, ui_key = LANGUAGES[selected_lang]
    t = UI[ui_key]

    st.header(t["settings"])
    currency = st.selectbox(t["currency"], ["₹", "$", "€", "£"], index=0)
    budget = st.number_input(t["budget"], min_value=0.0, value=2000.0, step=100.0)
    st.divider()

    if st.button(t["demo"], use_container_width=True):
        today = datetime.date.today()
        st.session_state.expenses = [
            {"Date": str(today - datetime.timedelta(days=3)), "Item": "Vegetables & Milk", "Category": "🛒 Groceries", "Amount": 240.0},
            {"Date": str(today - datetime.timedelta(days=2)), "Item": "Auto Rickshaw", "Category": "🚌 Travel", "Amount": 80.0},
            {"Date": str(today - datetime.timedelta(days=2)), "Item": "Movie Night (1/3 split)", "Category": "🎬 Entertainment", "Amount": 180.0},
            {"Date": str(today - datetime.timedelta(days=1)), "Item": "Phone Recharge", "Category": "💡 Bills", "Amount": 299.0},
            {"Date": str(today), "Item": "Cold Coffee", "Category": "🍔 Food", "Amount": 95.0},
        ]
        save_expenses()
        st.toast("Demo expenses loaded & saved!")

    st.caption("💾 Auto-saved in your browser.")

st.markdown(f'<div class="hero-banner"><h1>{t["title"]}</h1><p>{t["subtitle"]}</p></div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs([t["tab1"], t["tab2"], t["tab3"]])

with tab1:
    left, right = st.columns([1, 1.4], gap="large")

    with left:
        st.subheader(t["quick_add"])
        today_str = str(datetime.date.today())
        q1, q2, q3 = st.columns(3)
        for col, label, item_name, cat, amt in [
            (q1, "☕ Chai (20)", "Chai", "🍔 Food", 20.0),
            (q2, "🍿 Snacks (50)", "Snacks", "🍔 Food", 50.0),
            (q3, "🚌 Auto (40)", "Auto", "🚌 Travel", 40.0),
        ]:
            if col.button(label, use_container_width=True):
                st.session_state.expenses.append({"Date": today_str, "Item": item_name, "Category": cat, "Amount": amt})
                save_expenses()
                st.toast(f"Added {item_name}!")
                st.rerun()

        st.subheader(t["new_exp"])
        audio = st.audio_input(t["voice"])
        if audio is not None and (audio.name, audio.size) != st.session_state.last_audio:
            st.session_state.last_audio = (audio.name, audio.size)
            try:
                with sr.AudioFile(io.BytesIO(audio.getvalue())) as source:
                    audio_data = sr.Recognizer().record(source)
                spoken = sr.Recognizer().recognize_google(audio_data, language=speech_lang)
                st.session_state.voice_item, st.session_state.voice_amount, st.session_state.voice_cat_index = parse_voice_expense(spoken)
                st.session_state.voice_heard = spoken
                st.rerun()
            except sr.UnknownValueError:
                st.warning("Couldn't understand the audio—please try speaking clearly.")
            except sr.RequestError:
                st.error("Speech service is temporarily unavailable.")

        if st.session_state.voice_heard:
            st.success(f"Heard: **{st.session_state.voice_heard}**")

        category = st.selectbox(t["cat"], CATEGORIES, index=st.session_state.voice_cat_index)
        custom_category = st.text_input("Type your custom category", placeholder="e.g., Gifts, Gaming") if category == "📦 Other" else ""

        with st.form("add_expense", clear_on_submit=True):
            expense_date = st.date_input(t["date"], datetime.date.today())
            item = st.text_input(t["item"], value=st.session_state.voice_item, placeholder="e.g., Coffee, Milk, Bus ticket")
            amount = st.number_input(f"{t['amount']} ({currency})", min_value=0.0, value=st.session_state.voice_amount, step=10.0)
            if st.form_submit_button(t["add_btn"], use_container_width=True, type="primary") and item:
                final_cat = f"📦 {custom_category.strip()}" if category == "📦 Other" and custom_category.strip() else category
                st.session_state.expenses.append({"Date": str(expense_date), "Item": item, "Category": final_cat, "Amount": amount})
                save_expenses()
                st.session_state.voice_item, st.session_state.voice_amount, st.session_state.voice_cat_index, st.session_state.voice_heard = "", 0.0, 0, ""
                st.toast(f"Added {item} ({currency}{amount:.2f})")
                st.rerun()

        with st.expander("📌 Fixed Monthly Bills (1-Click)"):
            use_recharge = st.checkbox("📱 Phone Recharge (299)", value=True)
            use_wifi = st.checkbox("🌐 Wi-Fi Bill (499)")
            use_bus = st.checkbox("🚌 Monthly Bus Pass (300)")
            if st.button("Log Selected Monthly Bills", use_container_width=True):
                bills = [
                    (use_recharge, "Phone Recharge", "💡 Bills", 299.0),
                    (use_wifi, "Wi-Fi Bill", "💡 Bills", 499.0),
                    (use_bus, "Monthly Bus Pass", "🚌 Travel", 300.0),
                ]
                added = [st.session_state.expenses.append({"Date": today_str, "Item": n, "Category": c, "Amount": a}) for ok, n, c, a in bills if ok]
                if added:
                    save_expenses()
                    st.toast(f"Logged {len(added)} monthly bill(s)!")
                    st.rerun()

        with st.expander("👥 Split a Bill with Friends"):
            split_name = st.text_input("What did you split?", placeholder="e.g., Pizza night", key="split_name")
            split_total = st.number_input(f"Total Bill ({currency})", min_value=0.0, step=50.0, key="split_total")
            split_people = st.number_input("Split between (people)", min_value=2, value=2, step=1, key="split_people")
            my_share = split_total / split_people
            st.write(f"Each person pays: **{currency}{my_share:,.2f}**")
            if st.button("Log My Share", use_container_width=True) and split_name and split_total > 0:
                st.session_state.expenses.append({"Date": today_str, "Item": f"{split_name} (1/{split_people} split)", "Category": "🍔 Food", "Amount": round(my_share, 2)})
                save_expenses()
                st.toast(f"Logged your share: {currency}{my_share:,.2f}")
                st.rerun()

    with right:
        st.subheader(t["snapshot"])
        amounts = [float(e.get("Amount") or 0) for e in st.session_state.expenses]
        total, remaining = sum(amounts), budget - sum(amounts)
        today = datetime.date.today()
        days_left = max(calendar.monthrange(today.year, today.month)[1] - today.day + 1, 1)
        daily_safe = max(remaining, 0.0) / days_left

        vibe = "💎 Money Master" if (budget <= 0 or total / budget < 0.4) else ("😎 Chill Spender" if total / budget < 0.75 else ("⚠️ Careful Mode" if total <= budget else "🚨 Broke Mode"))

        m1, m2, m3 = st.columns(3)
        m1.metric(t["spent"], f"{currency}{total:,.2f}")
        m2.metric(t["remain"], f"{currency}{remaining:,.2f}")
        m3.metric(t["safe_day"], f"{currency}{daily_safe:,.0f}")
        st.write(f"**Current Vibe:** {vibe}")

        if budget > 0:
            pct = min(total / budget, 1.0)
            st.progress(pct, text=f"{pct * 100:.0f}% of {currency}{budget:,.0f} budget used ({days_left} days left)")
            if total > budget:
                st.warning("You've gone over your monthly budget!")

        if st.session_state.expenses:
            biggest = max(st.session_state.expenses, key=lambda e: float(e.get("Amount") or 0))
            st.info(f"💡 **Smart Insight:** Average spend is **{currency}{total / len(amounts):,.2f}**. Biggest: **{biggest['Item']}** ({currency}{float(biggest.get('Amount') or 0):,.2f}).")
            st.write(f"**{t['recent']}**")
            st.dataframe(st.session_state.expenses[-5:][::-1], use_container_width=True, hide_index=True)
        else:
            st.info("Tap a quick button on the left, or click **✨ Load Demo Data** in the sidebar!")

with tab2:
    if not st.session_state.expenses:
        st.info("Add expenses (or load Demo Data from the sidebar) to unlock charts and percentages.")
    else:
        all_cats = sorted({e["Category"] for e in st.session_state.expenses})
        selected_cats = st.multiselect("Filter by Category", all_cats, default=all_cats)
        category_totals = {}
        for e in st.session_state.expenses:
            if e["Category"] in selected_cats:
                category_totals[e["Category"]] = category_totals.get(e["Category"], 0) + float(e.get("Amount") or 0)

        if category_totals:
            st.subheader("🎨 Spending by Category")
            chart_data = alt.Data(values=[{"Category": k, "Amount": v} for k, v in category_totals.items()])

            c1, c2 = st.columns(2)
            with c1:
                bar = (
                    alt.Chart(chart_data)
                    .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
                    .encode(
                        x=alt.X("Category:N", sort="-y", title=""),
                        y=alt.Y("Amount:Q", title=f"Amount ({currency})"),
                        color=alt.Color("Category:N", legend=None, scale=alt.Scale(scheme="tableau10")),
                        tooltip=["Category:N", "Amount:Q"],
                    )
                    .properties(height=300)
                )
                st.altair_chart(bar, use_container_width=True)

            with c2:
                donut = (
                    alt.Chart(chart_data)
                    .mark_arc(innerRadius=55)
                    .encode(
                        theta=alt.Theta("Amount:Q"),
                        color=alt.Color("Category:N", scale=alt.Scale(scheme="tableau10")),
                        tooltip=["Category:N", "Amount:Q"],
                    )
                    .properties(height=300)
                )
                st.altair_chart(donut, use_container_width=True)

            PALETTE = ["#10B981", "#3B82F6", "#F59E0B", "#EC4899", "#8B5CF6", "#06B6D4", "#F43F5E", "#84CC16"]
            st.subheader("📊 Category Percentage Breakdown")
            filtered_total = sum(category_totals.values())
            for idx, (cat, amt) in enumerate(sorted(category_totals.items(), key=lambda x: x[1], reverse=True)):
                pct = (amt / filtered_total * 100) if filtered_total > 0 else 0.0
                color = PALETTE[idx % len(PALETTE)]
                st.markdown(
                    f"""
                    <div style="margin-bottom:0.6rem;">
                        <div style="display:flex;justify-content:space-between;font-size:0.95rem;margin-bottom:3px;">
                            <span><b>{cat}</b></span>
                            <span>{currency}{amt:,.2f} ({pct:.1f}%)</span>
                        </div>
                        <div style="background:rgba(128,128,128,0.2);border-radius:8px;height:10px;overflow:hidden;">
                            <div style="width:{pct:.1f}%;background:{color};height:100%;border-radius:8px;"></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            top_cat = max(category_totals, key=category_totals.get)
            st.subheader("🎯 What-If Savings Simulator")
            cut_pct = st.slider(f"What if you reduce **{top_cat}** spending by:", 5, 50, 20, step=5, format="%d%%")
            monthly_save = category_totals[top_cat] * (cut_pct / 100)
            yearly_save = monthly_save * 12

            s1, s2 = st.columns(2)
            s1.markdown(f'<div style="background:linear-gradient(135deg,#10B981,#059669);padding:1rem;border-radius:12px;color:white;"><div style="font-size:0.85rem;opacity:0.9;">Monthly Savings</div><div style="font-size:1.7rem;font-weight:700;">{currency}{monthly_save:,.2f}</div></div>', unsafe_allow_html=True)
            s2.markdown(f'<div style="background:linear-gradient(135deg,#3B82F6,#6366F1);padding:1rem;border-radius:12px;color:white;"><div style="font-size:0.85rem;opacity:0.9;">Yearly Savings</div><div style="font-size:1.7rem;font-weight:700;">{currency}{yearly_save:,.2f}</div></div>', unsafe_allow_html=True)

with tab3:
    if not st.session_state.expenses:
        st.info("No expenses to edit or export yet.")
    else:
        search = st.text_input("🔍 Search expenses", placeholder="Type a date (2026-12-05), item, or category...")
        if search:
            matches = [e for e in st.session_state.expenses if any(search.lower() in str(e.get(k, "")).lower() for k in ("Date", "Item", "Category"))]
            st.dataframe(matches, use_container_width=True, hide_index=True)
        else:
            st.caption("Double-click any cell to edit it, or select rows and press Delete.")
            edited = st.data_editor(st.session_state.expenses, num_rows="dynamic", use_container_width=True)
            if edited != st.session_state.expenses:
                st.session_state.expenses = edited
                save_expenses()
                st.rerun()

        csv_data = "\n".join(["Date,Item,Category,Amount"] + [f"{e.get('Date', '')},{e.get('Item', '')},{e.get('Category', '')},{float(e.get('Amount') or 0):.2f}" for e in st.session_state.expenses])
        c1, c2 = st.columns(2)
        c1.download_button("⬇️ Export Report (.csv)", data=csv_data, file_name="expenses.csv", mime="text/csv", use_container_width=True)
        if c2.button("🗑️ Clear All", use_container_width=True):
            st.session_state.expenses = []
            save_expenses()
            st.rerun()
