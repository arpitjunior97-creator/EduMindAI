import os, sqlite3
from datetime import date, datetime
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
DB = "edumind_data.db"
SUBJECTS = ["Applied Mathematics", "Accountancy", "Business Studies", "English", "Physical Education"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]

st.set_page_config(page_title="EduMind AI", page_icon="🎓", layout="wide")

def connect():
    return sqlite3.connect(DB, check_same_thread=False)

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS topics(
            id INTEGER PRIMARY KEY, subject TEXT, topic TEXT, done INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY, day TEXT, subject TEXT, task TEXT,
            minutes INTEGER, done INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS scores(
            id INTEGER PRIMARY KEY, subject TEXT, score INTEGER, total INTEGER, created TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS learning_profile(
            subject TEXT PRIMARY KEY, level TEXT NOT NULL, correct INTEGER DEFAULT 0,
            attempted INTEGER DEFAULT 0)""")

def read(query, args=()):
    with connect() as c:
        return c.execute(query, args).fetchall()

def write(query, args=()):
    with connect() as c:
        c.execute(query, args)

def get_level(subject):
    found = read("SELECT level FROM learning_profile WHERE subject=?", (subject,))
    return found[0][0] if found else "Beginner"

def record_answer(subject, correct):
    found = read("SELECT correct,attempted FROM learning_profile WHERE subject=?", (subject,))
    if found:
        good, tried = found[0]
        good += int(correct)
        tried += 1
    else:
        good, tried = int(correct), 1
    accuracy = good / tried
    # Move up after consistently strong results; step down when the learner is struggling.
    if tried >= 3 and accuracy >= .8:
        level = "Advanced"
    elif tried >= 2 and accuracy < .45:
        level = "Beginner"
    elif tried >= 2 and accuracy >= .6:
        level = "Intermediate"
    else:
        level = get_level(subject)
    write("""INSERT INTO learning_profile(subject,level,correct,attempted)
        VALUES(?,?,?,?) ON CONFLICT(subject) DO UPDATE SET
        level=excluded.level,correct=excluded.correct,attempted=excluded.attempted""",
        (subject, level, good, tried))
    return level, good, tried

init_db()
st.markdown("""
<style>
.stApp{background:#0b1020;color:#f4f6ff}
[data-testid="stSidebar"]{background:#121a30}
div[data-testid="stMetric"]{background:#17233b;padding:12px;border-radius:12px}
</style>""", unsafe_allow_html=True)

st.sidebar.title("🎓 EduMind AI")
st.sidebar.caption("Your Personal Learning Space")
student = st.sidebar.text_input("Student name (optional)", "Student")
grade = st.sidebar.selectbox("Class", ["Class 9","Class 10","Class 11","Class 12"], index=2)
page = st.sidebar.radio("Navigate", ["Dashboard","Study Planner","My Progress","Adaptive AI Tutor"])
st.sidebar.caption("Planner and progress are saved locally on this PC.")

st.title("EduMind AI 🎓")
st.caption("Learn smarter. Understand better. Grow at your own pace.")

if page == "Dashboard":
    topics = read("SELECT subject,topic,done FROM topics")
    tasks = read("SELECT subject,task,minutes,done FROM tasks WHERE day=?", (date.today().isoformat(),))
    scores = read("SELECT score,total FROM scores")
    completed = sum(t[2] for t in topics)
    progress = round(completed / len(topics) * 100) if topics else 0
    average = round(sum(s/t for s,t in scores)/len(scores)*100) if scores else 0
    a,b,c,d = st.columns(4)
    a.metric("Topics completed", f"{completed}/{len(topics)}")
    b.metric("Topic progress", f"{progress}%")
    c.metric("Today's tasks", f"{sum(t[3] for t in tasks)}/{len(tasks)}")
    d.metric("Quiz average", f"{average}%" if scores else "No scores yet")
    st.progress(progress / 100 if topics else 0)
    st.subheader(f"Welcome, {student or 'Student'}!")
    st.write(f"Learning dashboard for **{grade}**.")
    st.subheader("Today's study plan")
    if tasks:
        for subject, task, mins, done in tasks:
            st.write(f"{'✅' if done else '◻️'} **{subject}** — {task} ({mins} min)")
    else:
        st.info("No tasks planned for today. Add some in Study Planner.")
    st.subheader("Subject overview")
    cols = st.columns(5)
    for col, subject in zip(cols, SUBJECTS):
        subset = [t for t in topics if t[0] == subject]
        col.metric(subject, f"{sum(t[2] for t in subset)}/{len(subset)} topics")

elif page == "Study Planner":
    st.subheader("📅 Study Planner")
    chosen_day = st.date_input("Study date", date.today()).isoformat()
    with st.form("new_task", clear_on_submit=True):
        subject = st.selectbox("Subject", SUBJECTS)
        task = st.text_input("What will you study?", placeholder="Example: Journal entries")
        minutes = st.number_input("Minutes", 5, 240, 30, 5)
        add = st.form_submit_button("Add task")
    if add:
        if task.strip():
            write("INSERT INTO tasks(day,subject,task,minutes,done) VALUES(?,?,?,?,0)",
                  (chosen_day, subject, task.strip(), int(minutes)))
            st.rerun()
        st.warning("Enter a task name.")
    st.divider()
    for tid, subject, task, mins, done in read(
        "SELECT id,subject,task,minutes,done FROM tasks WHERE day=? ORDER BY id", (chosen_day,)):
        x,y,z = st.columns([.1,.72,.18])
        checked = x.checkbox("Done", bool(done), key=f"task{tid}", label_visibility="collapsed")
        if checked != bool(done):
            write("UPDATE tasks SET done=? WHERE id=?", (int(checked), tid)); st.rerun()
        y.write(f"**{subject}** — {task} · {mins} min")
        if z.button("Delete", key=f"del_task{tid}"):
            write("DELETE FROM tasks WHERE id=?", (tid,)); st.rerun()

elif page == "My Progress":
    st.subheader("📈 My Learning Progress")
    with st.form("new_topic", clear_on_submit=True):
        subject = st.selectbox("Subject", SUBJECTS)
        topic = st.text_input("Topic name", placeholder="Example: Functions")
        add = st.form_submit_button("Add topic")
    if add:
        if topic.strip():
            write("INSERT INTO topics(subject,topic,done) VALUES(?,?,0)", (subject, topic.strip()))
            st.rerun()
        st.warning("Enter a topic name.")
    st.divider()
    for tid, subject, topic, done in read("SELECT id,subject,topic,done FROM topics ORDER BY id DESC"):
        x,y,z = st.columns([.1,.72,.18])
        checked = x.checkbox("Complete", bool(done), key=f"topic{tid}", label_visibility="collapsed")
        if checked != bool(done):
            write("UPDATE topics SET done=? WHERE id=?", (int(checked), tid)); st.rerun()
        y.write(f"**{subject}** — {topic}" + (" ✅" if done else ""))
        if z.button("Delete", key=f"del_topic{tid}"):
            write("DELETE FROM topics WHERE id=?", (tid,)); st.rerun()
    st.divider()
    st.subheader("Record a quiz score")
    with st.form("score_form", clear_on_submit=True):
        sub = st.selectbox("Quiz subject", SUBJECTS)
        total = st.number_input("Total marks/questions", 1, 200, 10)
        score = st.number_input("Your score", 0, 200, 0)
        save = st.form_submit_button("Save score")
    if save:
        if score <= total:
            write("INSERT INTO scores(subject,score,total,created) VALUES(?,?,?,?)",
                  (sub, int(score), int(total), datetime.now().isoformat(timespec="minutes")))
            st.success("Score saved."); st.rerun()
        else:
            st.error("Score cannot exceed total.")
    st.subheader("Recent quiz scores")
    for sub, score, total, created in read(
        "SELECT subject,score,total,created FROM scores ORDER BY id DESC LIMIT 10"):
        st.write(f"**{sub}** — {score}/{total} ({round(score/total*100)}%) · {created}")

elif page == "Adaptive AI Tutor":
    st.subheader("🧠 Adaptive AI Tutor")
    st.write("The tutor starts at your current level and adjusts it as you answer quick understanding checks.")
    subject = st.selectbox("Choose subject", SUBJECTS)
    topic = st.text_input("What topic do you want to learn?", placeholder="Example: Meaning and objectives of accounting")
    language = st.selectbox("Explanation language", ["Simple English", "English", "Hindi"])
    level = get_level(subject)
    profile = read("SELECT correct,attempted FROM learning_profile WHERE subject=?", (subject,))
    correct, attempted = profile[0] if profile else (0,0)
    p,q,r = st.columns(3)
    p.metric("Current level", level)
    q.metric("Checks completed", attempted)
    r.metric("Correct answers", f"{correct}/{attempted}" if attempted else "Not started")
    if "tutor_messages" not in st.session_state:
        st.session_state.tutor_messages = []
    if "tutor_subject" not in st.session_state:
        st.session_state.tutor_subject = subject
    if st.session_state.tutor_subject != subject:
        st.session_state.tutor_messages = []
        st.session_state.tutor_subject = subject
    if st.button("Start / reset this lesson"):
        st.session_state.tutor_messages = []
        st.rerun()
    for item in st.session_state.tutor_messages:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    prompt = st.chat_input("Ask a question about your topic...")
    if prompt:
        st.session_state.tutor_messages.append({"role":"user","content":prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        if not API_KEY:
            with st.chat_message("assistant"):
                st.error("API key is not configured. Add OPENAI_API_KEY to your private .env file.")
        else:
            instructions = f"""You are EduMind AI, a safe, encouraging school tutor.
Student class: {grade}. Subject: {subject}. Topic: {topic or 'student-selected topic'}.
Current level: {level}. Language: {language}.
Teach at this level: beginner means simple words and familiar examples; intermediate means fuller explanations and worked examples; advanced means deeper reasoning and exam-style application.
Answer the student's question clearly. After explaining, give ONE short understanding-check question, but do not reveal its answer until the student tries.
If the student asks for a quiz, ask one question at a time. Be accurate and do not invent syllabus facts."""
            try:
                client = OpenAI(api_key=API_KEY)
                with st.spinner("Your tutor is preparing an explanation..."):
                    response = client.responses.create(
                        model=MODEL, instructions=instructions,
                        input=st.session_state.tutor_messages[-10:])
                answer = response.output_text
                st.session_state.tutor_messages.append({"role":"assistant","content":answer})
                with st.chat_message("assistant"):
                    st.markdown(answer)
            except Exception as error:
                with st.chat_message("assistant"):
                    st.error("The AI request could not be completed. Check API billing, key and model access.")
                    st.caption(str(error))
    st.divider()
    st.subheader("Understanding check")
    st.caption("After studying, enter your answer to a question your tutor asked. This updates your subject level.")
    with st.form("understanding_check", clear_on_submit=True):
        was_correct = st.radio("How did you do?", ["I answered correctly", "I needed help", "I could not answer"])
        submit_check = st.form_submit_button("Update my learning level")
    if submit_check:
        new_level, good, tried = record_answer(subject, was_correct == "I answered correctly")
        st.success(f"Progress saved. Your current {subject} level is **{new_level}** ({good} correct out of {tried} checks).")
        st.info("The level changes gradually as you complete more checks. This is an early prototype, so choose honestly.")
        st.rerun()

st.sidebar.divider()
st.sidebar.caption("EduMind AI V3 · Adaptive learning prototype")
