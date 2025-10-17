import os
import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
import google.generativeai as genai
import altair as alt

# -----------------------------
# 1. Setup
# -----------------------------
st.set_page_config(
    page_title="Faculty Wellness Dashboard",
    page_icon="🧘‍♂️",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
client = gspread.authorize(creds)

sheet = client.open("Mental Wellness Analysis Form (Responses)").sheet1
data = pd.DataFrame(sheet.get_all_records())

# -----------------------------
# 2. Metrics
# -----------------------------
avg_stress = data["Stress Level"].mean()
common_sleep = data["Sleep Hours"].mode()[0]
common_workload = data["Workload Overwhelming Feeling Frequency"].mode()[0]
common_exercise = data["Exercise Frequency"].mode()[0]
common_connectivity = data["Connectivity with Friends on Campus"].mode()[0]
common_comfort = data["Comfort in Reaching Out"].mode()[0]
common_mood = data["Overall Mood"].mode()[0]

high_stress_count = data[data["Stress Level"] >= 8].shape[0]
low_connectivity_count = data[data["Connectivity with Friends on Campus"].str.lower().isin(["low", "rarely", "none"])].shape[0]
low_comfort_count = data[data["Comfort in Reaching Out"].str.lower().isin(["low", "uncomfortable", "rarely"])].shape[0]

# -----------------------------
# 3. Dashboard Header
# -----------------------------
st.title("Faculty Dashboard: Student Wellness Insights 🧘‍♀️📊")
st.markdown(
    "Get a quick overview of student mental health and actionable recommendations.\n"
    "Use the chat below to ask the Wellness Bot for advice on improving student well-being."
)

# -----------------------------
# 4. Key Metrics (Emoji + Colors)
# -----------------------------
with st.container():
    col1, col2, col3 = st.columns(3)
    col1.metric("Average Stress 😰", f"{avg_stress:.2f}/10", delta=f"{high_stress_count} high stress")
    col2.metric("Common Sleep 🛌", common_sleep)
    col3.metric("Common Mood 🙂", common_mood)

with st.container():
    col1, col2, col3 = st.columns(3)
    col1.metric("Overwhelming Workload 😓", common_workload)
    col2.metric("Exercise Frequency 🏃‍♂️", common_exercise)
    col3.metric("Connectivity with Friends 👥", common_connectivity)

with st.container():
    col1, col2 = st.columns(2)
    col1.metric("Comfort in Reaching Out 💬", common_comfort)

# -----------------------------
# 5. Charts
# -----------------------------
st.divider()
st.subheader("Student Wellness Distribution Charts 📈")

# Stress Level Distribution
stress_chart = alt.Chart(data).mark_bar(color="#f44336").encode(
    x=alt.X("Stress Level:O", title="Stress Level"),
    y=alt.Y("count()", title="Number of Students"),
)
st.altair_chart(stress_chart, use_container_width=True)

# Mood Distribution
mood_chart = alt.Chart(data).mark_bar(color="#4caf50").encode(
    x=alt.X("Overall Mood:O", title="Mood"),
    y=alt.Y("count()", title="Number of Students"),
)
st.altair_chart(mood_chart, use_container_width=True)

# -----------------------------
# 6. Observations
# -----------------------------
with st.expander("Wellness Trends & Observations"):
    st.write(f"- Students with high stress (>=8/10): {high_stress_count}")
    st.write(f"- Students reporting low connectivity: {low_connectivity_count}")
    st.write(f"- Students uncomfortable reaching out: {low_comfort_count}")

# -----------------------------
# 7. Initialize Chatbot
# -----------------------------
if "model" not in st.session_state:
    st.session_state.model = genai.GenerativeModel("gemini-flash-latest")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "intro_sent" not in st.session_state:
    intro_message = (
        "Hello Faculty! 👋 Here is a quick overview of student wellness trends.\n\n"
        "You can ask me for actionable suggestions to improve student mental health "
        "based on these trends (e.g., organizing clubs, workshops, peer support initiatives)."
    )
    st.session_state.chat_history.append(("Bot", intro_message))
    st.session_state.intro_sent = True

faculty_input = st.text_input("Ask the Wellness Bot for recommendations:")

if faculty_input:
    st.session_state.chat_history.append(("Faculty", faculty_input))
    trends_summary = (
        f"Summary of student wellness:\n"
        f"- Average stress: {avg_stress:.2f}/10\n"
        f"- Most common mood: {common_mood}\n"
        f"- Most common sleep hours: {common_sleep}\n"
        f"- Most overwhelming workload frequency: {common_workload}\n"
        f"- Most common exercise frequency: {common_exercise}\n"
        f"- Students with low peer connectivity: {low_connectivity_count}\n"
        f"- Students uncomfortable reaching out: {low_comfort_count}\n"
    )
    prompt = f"{trends_summary}\nImagine your are a mental health counselor addressing me, the faculty, in response to this question I asked: {faculty_input}\nProvide actionable suggestions to improve student mental health."

    try:
        response = st.session_state.model.generate_content(prompt)
        bot_reply = response.text.strip()
    except Exception:
        bot_reply = "Oops! I'm having trouble connecting to the API. Please try again."

    st.session_state.chat_history.append(("Bot", bot_reply))

# -----------------------------
# 8. Display Chat
# -----------------------------
for speaker, message in st.session_state.chat_history:
    if speaker == "Faculty":
        st.chat_message("user").markdown(message)
    else:
        st.chat_message("assistant").markdown(message)
