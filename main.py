
import streamlit as st
import pandas as pd
import sqlite3
import platform
from datetime import datetime, timedelta

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Mindful Pause",
    page_icon="🌿",
    layout="wide"
)

# ==========================================
# 2. NOTIFICATION SETUP
# ==========================================

try:
    from winotify import Notification, audio
    HAS_WINOTIFY = True
except ImportError:
    Notification = None
    audio = None
    HAS_WINOTIFY = False


def send_notification(title, message):
    """
    Windows: Send desktop notification.
    Streamlit Cloud: Return an in-app fallback message.
    """

    if platform.system() != "Windows":
        return False, "Cloud par Windows notification supported nahi hai. App ke andar reminder dekho."

    if not HAS_WINOTIFY:
        return False, "winotify install nahi hai. Install using pip install winotify."

    try:
        toast = Notification(
            app_id="Mindful Pause",
            title=title,
            msg=message,
            duration="long"
        )

        toast.set_audio(audio.Default, loop=False)
        toast.show()

        return True, "Desktop notification sent successfully!"

    except Exception as error:
        return False, str(error)


# ==========================================
# 3. DATABASE SETUP
# ==========================================

DB_NAME = "mindful_pause.db"


def initialize_database():

    with sqlite3.connect(DB_NAME) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity TEXT NOT NULL,
                activity_time TEXT NOT NULL
            )
        """)


def save_activity(activity):

    with sqlite3.connect(DB_NAME) as conn:

        conn.execute("""
            INSERT INTO activities (activity, activity_time)
            VALUES (?, ?)
        """, (
            activity,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))


def get_data():

    with sqlite3.connect(DB_NAME) as conn:

        return pd.read_sql_query(
            "SELECT * FROM activities ORDER BY id DESC",
            conn
        )


initialize_database()


# ==========================================
# 4. SESSION STATE
# ==========================================

defaults = {
    "last_break": datetime.now(),
    "last_water": datetime.now(),
    "break_notified": False,
    "water_notified": False,
    "breathing_start": None,
    "breathing_done": False,
    "breathing_saved": False,
    "menu": "Dashboard",
    "break_interval": 30
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# 5. SIDEBAR
# ==========================================

st.sidebar.title("🌿 Mindful Pause")

st.sidebar.write("Your Daily Wellness Assistant")

st.sidebar.divider()

menu = st.sidebar.radio(
    "Select Menu",
    [
        "Dashboard",
        "Breathing Exercise",
        "Break Reminder",
        "Water Reminder",
        "Activity History"
    ],
    key="menu"
)

interval = st.sidebar.selectbox(
    "Break Interval",
    [1, 15, 30, 45, 60],
    index=2,
    format_func=lambda x: f"{x} Minutes",
    key="break_interval"
)

st.sidebar.divider()


# ==========================================
# 6. TEST NOTIFICATION
# ==========================================

st.sidebar.subheader("🔔 Test Notification")

if st.sidebar.button("Test Notification"):

    success, message = send_notification(
        "Mindful Pause 🌿",
        "Hello! Your notification test is working."
    )

    if success:
        st.sidebar.success(message)
    else:
        st.sidebar.info(message)


# ==========================================
# 7. DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.title("🌿 Mindful Pause Dashboard")

    st.write("Take a small break and refresh your mind!")

    df = get_data()

    total = len(df)

    breaks = len(df[df["activity"] == "Break"])

    water = len(df[df["activity"] == "Water"])

    breathing = len(df[df["activity"] == "Breathing"])

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Activities", total)

    col2.metric("Completed Breaks", breaks)

    col3.metric("Water Activities", water)

    col4.metric("Breathing Sessions", breathing)

    st.divider()

    st.subheader("📊 Activity Overview")

    if not df.empty:

        chart_data = df["activity"].value_counts()

        st.bar_chart(chart_data)

    else:

        st.info("No activities available. Start your first activity!")

    st.divider()

    st.subheader("🧘 Quick Breathing")

    if st.button("Start Breathing Exercise"):

        st.session_state.breathing_start = datetime.now()
        st.session_state.breathing_done = False
        st.session_state.breathing_saved = False
        st.session_state.menu = "Breathing Exercise"

        st.rerun()


# ==========================================
# 8. BREATHING EXERCISE
# ==========================================

elif menu == "Breathing Exercise":

    st.title("🧘 Breathing Exercise")

    st.write("Relax your mind with a 60-second breathing exercise.")

    if st.button("Start 60 Second Exercise"):

        st.session_state.breathing_start = datetime.now()
        st.session_state.breathing_done = False
        st.session_state.breathing_saved = False

    @st.fragment(run_every="1s")
    def breathing_timer():

        start = st.session_state.breathing_start

        if start is None:

            if st.session_state.breathing_done:
                st.success("🎉 Breathing exercise completed!")

            else:
                st.info("Click Start to begin your exercise.")

            return

        elapsed = int(
            (datetime.now() - start).total_seconds()
        )

        if elapsed >= 60:

            if not st.session_state.breathing_saved:

                save_activity("Breathing")
                st.session_state.breathing_saved = True

            st.session_state.breathing_start = None
            st.session_state.breathing_done = True

            st.success("🎉 Great! Exercise completed!")

            return

        cycle = elapsed % 12

        if cycle < 4:
            phase = "🌬️ Breathe In"
            seconds = 4 - cycle

        elif cycle < 8:
            phase = "😌 Hold Your Breath"
            seconds = 8 - cycle

        else:
            phase = "🍃 Breathe Out"
            seconds = 12 - cycle

        st.subheader(phase)

        st.metric("Time Remaining", f"{60 - elapsed} seconds")

        st.progress(elapsed / 60)

        st.write(f"Next phase in {seconds} seconds")

    breathing_timer()


# ==========================================
# 9. BREAK REMINDER
# ==========================================

elif menu == "Break Reminder":

    st.title("⏰ Break Reminder")

    st.write("Take regular breaks to stay productive.")

    @st.fragment(run_every="5s")
    def break_reminder():

        next_break = (
            st.session_state.last_break
            + timedelta(minutes=st.session_state.break_interval)
        )

        remaining = max(
            0,
            int((next_break - datetime.now()).total_seconds())
        )

        if remaining == 0:

            st.warning("🌿 Time for a mindful break!")

            if not st.session_state.break_notified:

                success, message = send_notification(
                    "Mindful Pause 🌿",
                    "Time to take a break!"
                )

                st.session_state.break_notified = True

                if not success:
                    st.info(message)

        else:

            st.info(
                f"Next break in {remaining // 60} minutes "
                f"and {remaining % 60} seconds."
            )

        if st.button("I Completed My Break"):

            save_activity("Break")

            st.session_state.last_break = datetime.now()

            st.session_state.break_notified = False

            st.success("Break completed! Well done.")

    break_reminder()


# ==========================================
# 10. WATER REMINDER
# ==========================================

elif menu == "Water Reminder":

    st.title("💧 Water Reminder")

    st.write("Remember to drink water regularly.")

    @st.fragment(run_every="5s")
    def water_reminder():

        next_water = (
            st.session_state.last_water
            + timedelta(minutes=1)
        )

        remaining = max(
            0,
            int((next_water - datetime.now()).total_seconds())
        )

        if remaining == 0:

            st.warning("💧 Time to drink water!")

            if not st.session_state.water_notified:

                success, message = send_notification(
                    "Water Reminder 💧",
                    "Please take a water break!"
                )

                st.session_state.water_notified = True

                if not success:
                    st.info(message)

        else:

            st.info(
                f"Next water reminder in {remaining // 60} minutes "
                f"and {remaining % 60} seconds."
            )

        if st.button("I Drank Water"):

            save_activity("Water")

            st.session_state.last_water = datetime.now()

            st.session_state.water_notified = False

            st.success("Water activity recorded!")

    water_reminder()


# ==========================================
# 11. ACTIVITY HISTORY
# ==========================================

elif menu == "Activity History":

    st.title("📊 Activity History")

    df = get_data()

    if not df.empty:

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="📥 Download Activity Report",
            data=csv,
            file_name="mindful_pause_report.csv",
            mime="text/csv"
        )

    else:

        st.info("No activity history available yet.")


# ==========================================
# 12. FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.caption(
    "Mindful Pause | Python Automation Project 🌿"
)
