# ==========================================================
# FULL UPDATED PROJECT CODE
# Includes:
# Login/Register/Forgot/Reset Password
# Camera Mood Detection
# Stable Mood Detection
# Manual Recommendations
# Auto Recommendations
# Working Dashboard History
# Stop Camera & Save Mood Button
# Made by Tanisha, Vishal
# ==========================================================

import streamlit as st
import cv2
import sqlite3
import pandas as pd
import datetime
from fer import FER
from collections import deque, Counter
from googleapiclient.discovery import build

# ---------------- CONFIG ----------------
st.set_page_config(page_title="Emotion AI Pro", layout="wide")

API_KEY = "AIzaSyDZR_Ew1zqOKlIizyi7yVFPYCz77Hq28pU"

youtube = build("youtube", "v3", developerKey=API_KEY)
detector = FER()

# ---------------- DATABASE ----------------
conn = sqlite3.connect("users.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users(
username TEXT PRIMARY KEY,
password TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS history(
username TEXT,
mood TEXT,
date TEXT
)
""")

conn.commit()

# ---------------- SESSION ----------------
if "login" not in st.session_state:
    st.session_state.login = False

if "user" not in st.session_state:
    st.session_state.user = ""

if "detected_mood" not in st.session_state:
    st.session_state.detected_mood = "neutral"

# ---------------- CSS ----------------
st.markdown("""
<style>
.main-title{
text-align:center;
font-size:40px;
font-weight:bold;
color:#ff4b4b;
}
.footer{
text-align:center;
color:gray;
margin-top:30px;
}
.stButton>button{
background:#ff4b4b;
color:white;
border-radius:10px;
height:45px;
width:100%;
}
</style>
""", unsafe_allow_html=True)

# ---------------- FUNCTIONS ----------------

def register_user(u,p):
    c.execute("INSERT OR IGNORE INTO users VALUES (?,?)",(u,p))
    conn.commit()

def login_user(u,p):
    c.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p))
    return c.fetchall()

def user_exists(u):
    c.execute("SELECT * FROM users WHERE username=?",(u,))
    return c.fetchall()

def reset_password(u,newp):
    c.execute("UPDATE users SET password=? WHERE username=?",(newp,u))
    conn.commit()

def save_history(user,mood):
    now = str(datetime.datetime.now())
    c.execute("INSERT INTO history VALUES (?,?,?)",(user,mood,now))
    conn.commit()

def get_history(user):
    c.execute("SELECT mood,date FROM history WHERE username=?",(user,))
    return c.fetchall()

def get_query(mood,cat):

    data = {

        "happy":{
            "Songs":"happy songs party music",
            "Comedy":"funny comedy videos",
            "Study":"focus study music",
            "Motivation":"success motivation"
        },

        "sad":{
            "Songs":"sad healing songs",
            "Comedy":"funny standup comedy",
            "Study":"peace study music",
            "Motivation":"positive life motivation"
        },

        "angry":{
            "Songs":"calm relaxing music",
            "Comedy":"funny memes videos",
            "Study":"deep concentration music",
            "Motivation":"anger control motivation"
        },

        "neutral":{
            "Songs":"trending songs",
            "Comedy":"viral comedy",
            "Study":"study beats coding",
            "Motivation":"discipline motivation"
        },

        "surprise":{
            "Songs":"party songs",
            "Comedy":"unexpected funny clips",
            "Study":"brain boost study sounds",
            "Motivation":"mindset motivation"
        }
    }

    return data[mood][cat]

def get_videos(query):

    request = youtube.search().list(
        part="snippet",
        q=query,
        maxResults=10,
        type="video"
    )

    response = request.execute()
    return response["items"]

def show_recommendations(mood,cat):

    st.subheader("🎬 Recommendations for " + mood.title())

    query = get_query(mood,cat)
    videos = get_videos(query)

    for item in videos:

        title = item["snippet"]["title"]
        thumb = item["snippet"]["thumbnails"]["high"]["url"]
        vid = item["id"]["videoId"]

        url = "https://www.youtube.com/watch?v=" + vid

        st.image(thumb,width=300)
        st.write("**"+title+"**")
        st.write(url)
        st.write("---")

# ==========================================================
# LOGIN PAGE
# ==========================================================

if not st.session_state.login:

    st.markdown("<div class='main-title'>Your Personalised Recommendation Engine</div>", unsafe_allow_html=True)

    st.title("🔐 Login System")

    menu = st.selectbox(
        "Choose Option",
        ["Login","Register","Forgot Password","Reset Password"]
    )

    user = st.text_input("Username")

    if menu=="Login":

        pwd = st.text_input("Password", type="password")

        if st.button("Login"):

            result = login_user(user,pwd)

            if result:
                st.session_state.login = True
                st.session_state.user = user
                st.rerun()
            else:
                st.error("Wrong Credentials")

    elif menu=="Register":

        pwd = st.text_input("Create Password", type="password")

        if st.button("Register"):
            register_user(user,pwd)
            st.success("Registered Successfully")

    elif menu=="Forgot Password":

        if st.button("Check Account"):

            if user_exists(user):
                st.success("Account Found. Use Reset Password")
            else:
                st.error("Username Not Found")

    elif menu=="Reset Password":

        newp = st.text_input("New Password", type="password")

        if st.button("Reset"):

            if user_exists(user):
                reset_password(user,newp)
                st.success("Password Changed")
            else:
                st.error("Username Not Found")

    st.markdown("<div class='footer'>Made by Tanisha, Vishal</div>", unsafe_allow_html=True)

# ==========================================================
# MAIN APP
# ==========================================================

else:

    st.sidebar.title("🔥 Emotion AI PRO")

    page = st.sidebar.radio(
        "Menu",
        ["Home","Detect Mood","Recommendations","Dashboard","Logout"]
    )

    # HOME
    if page=="Home":

        st.title("Emotion Based YouTube Recommendation System")

        st.success("Welcome " + st.session_state.user)

        st.info("✔ Face Emotion Detection")
        st.info("✔ Manual Mood Recommendation")
        st.info("✔ Dashboard Analytics")
        st.info("✔ Secure Login")

    # ======================================================
    # DETECT MOOD
    # ======================================================

    elif page=="Detect Mood":

        st.title("📷 Mood Detection")

        col1,col2 = st.columns(2)

        with col1:
            start = st.button("Start Camera")

        with col2:
            getrec = st.button("Get Recommendations")

        cat = st.selectbox(
            "Category",
            ["Songs","Comedy","Study","Motivation"]
        )

        if start:

            cap = cv2.VideoCapture(0)

            mood_buffer = deque(maxlen=15)
            stable_mood = "neutral"

            frame_window = st.empty()
            stop_btn = st.button("Stop Camera & Save Mood")

            while cap.isOpened():

                ret, frame = cap.read()

                if not ret:
                    break

                result = detector.detect_emotions(frame)

                if result:

                    emotions = result[0]["emotions"]
                    current = max(emotions, key=emotions.get)

                    mood_buffer.append(current)

                    stable_mood = Counter(mood_buffer).most_common(1)[0][0]

                cv2.putText(
                    frame,
                    "Mood: " + stable_mood,
                    (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0,255,0),
                    2
                )

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame_window.image(rgb)

                if stop_btn:
                    break

            cap.release()

            st.session_state.detected_mood = stable_mood
            save_history(st.session_state.user, stable_mood)

            st.success("Mood Saved: " + stable_mood)

        if getrec:

            show_recommendations(
                st.session_state.detected_mood,
                cat
            )

    # ======================================================
    # MANUAL RECOMMENDATION
    # ======================================================

    elif page=="Recommendations":

        st.title("🎬 Manual Recommendations")

        mood = st.selectbox(
            "Select Mood",
            ["happy","sad","angry","neutral","surprise"]
        )

        cat = st.selectbox(
            "Category",
            ["Songs","Comedy","Study","Motivation"]
        )

        if st.button("Get Recommendations Now"):

            show_recommendations(mood,cat)

    # ======================================================
    # DASHBOARD
    # ======================================================

    elif page=="Dashboard":

        st.title("📊 Mood History Dashboard")

        data = get_history(st.session_state.user)

        if data:

            df = pd.DataFrame(data, columns=["Mood","Date"])

            st.dataframe(df)

            st.subheader("Mood Frequency")

            st.bar_chart(df["Mood"].value_counts())

        else:
            st.warning("No History Found")

    # ======================================================
    # LOGOUT
    # ======================================================

    elif page=="Logout":

        st.session_state.login = False
        st.session_state.user = ""
        st.rerun()