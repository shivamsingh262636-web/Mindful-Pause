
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
# 2. WINDOWS NOTIFICATION SETUP
# ==========================================

try:
    from winotify import Notification, audio
    HAS_NOTIFICATION = True
except ImportError:
    Notification = None
    audio = None
    HAS_NOTIFICATION = False


def send_notification(title, message):
    """Send Windows desktop notification."""

    if platform.system() != "Windows":
        return False, "Windows desktop notification is only available on Windows."

    if not HAS_NOTIFICATION:
        return False, "winotify is not installed. Run pip install winotify."

    try:
        toast = Notification(
            app_id="Mindful Pause",
            title=title,
            msg=message,
            duration="long"
        )

        toast.set_audio(audio.Default, loop=False)
        toast.show()

        return True, "Notification sent successfully!"

    except Exception as e:
        return False, str(e)


def show_notification_result(title, message):
    success, result = send_notification(title, message)

    if success:
        st.success(result)
    else:
        st.warning(result)
        st.info("Please check Windows notification permissions.")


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


initialize_database()


# ==========================================
# 4. SAVE ACTIVITY
# ==========================================

def save_activity(activity):

    with sqlite3.connect(DB_NAME) as conn:

        conn.execute(
            """
            INSERT INTO activities (activity, activity_time)
            VALUES (?, ?)
            """,
            (
                activity,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )


# ==========================================
# 5. GET ACTIVITY DATA
# ==========================================

def get_data():

    with sqlite3.connect(DB_NAME) as conn:

        return pd.read_sql_query(
            "SELECT * FROM activities ORDER BY id DESC",
            conn
        )


# ==========================================
# 6. SESSION STATE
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
# 7. SIDEBAR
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
# 8. TEST NOTIFICATION
# ==========================================

st.sidebar.subheader("🔔 Notification Test")

if st.sidebar.button("Test Notification", use_container_width=True):

    success, result = send_notification(
        "Mindful Pause 🌿",
        "Hello! Your Windows notification is working."
    )

    if success:
        st.sidebar.success(result)
    else:
        st.sidebar.error(result)


# ==========================================
# 9. DASHBOARD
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
# 10. BREATHING EXERCISE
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

                st.info("Click Start to begin your breathing exercise.")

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

            st.success("🎉 Great! Your exercise is completed.")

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

        st.metric(
            "Time Remaining",
            f"{60 - elapsed} seconds"
        )

        st.progress(elapsed / 60)

        st.write(f"Next phase in {seconds} seconds")

    breathing_timer()


# ==========================================
# 11. BREAK REMINDER
# ==========================================

elif menu == "Break Reminder":

    st.title("⏰ Break Reminder")

    @st.fragment(run_every="5s")
    def break_reminder():

        next_break = (
            st.session_state.last_break
            + timedelta(minutes=st.session_state.break_interval)
        )

        remaining = max(
            0,
            int(
                (next_break - datetime.now()).total_seconds()
            )
        )

        if remaining == 0:

            st.warning("Time for a mindful break! 🌿")

            if not st.session_state.break_notified:

                success, result = send_notification(
                    "Mindful Pause 🌿",
                    "Time to take a break. Relax your mind!"
                )

                st.session_state.break_notified = True

                if not success:
                    st.warning(f"Notification issue: {result}")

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
# 12. WATER REMINDER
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
            int(
                (next_water - datetime.now()).total_seconds()
            )
        )

        if remaining == 0:

            st.warning("Time to drink water! 💧")

            if not st.session_state.water_notified:

                success, result = send_notification(
                    "Water Reminder 💧",
                    "Please take a water break!"
                )

                st.session_state.water_notified = True

                if not success:
                    st.warning(f"Notification issue: {result}")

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
# 13. ACTIVITY HISTORY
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
# 14. FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.caption(
    "Mindful Pause | Python Automation Project 🌿"
)
