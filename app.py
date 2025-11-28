import streamlit as st
from google.genai import Client
from google.genai.types import Content
import os
from datetime import datetime
import json
import pandas as pd
import io
import glob

# -------------------------------
# Gemini Client (NEW SDK)
# -------------------------------
client = Client(api_key="AIzaSyC-dC29_eyCOuym4MtXKsQKywwOIMtC4cA")

# -------------------------------
# Helper Functions
# -------------------------------

def generate_quiz(categories: str):
    prompt = f"""
    You are an expert cybersecurity instructor. Create a cybersecurity quiz with EXACTLY 10 MCQs.

    STRICT FORMAT:
    Return ONLY JSON in this structure:

    {{
        "quiz": [
            {{
                "question": "...",
                "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
                "correct": "A",
                "explanation": "..."
            }}
        ]
    }}

    No extra text. No notes. No paragraphs.

    Topics:
    {categories}
    """

    # NEW Gemini syntax (correct)
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            Content(role="user", parts=[{"text": prompt}])
        ]
    )

    text = response.text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def parse_quiz(quiz_text: str):
    data = json.loads(quiz_text)
    parsed = []
    for item in data["quiz"]:
        parsed.append({
            "question": item["question"],
            "options": item["options"],
            "correct": item["correct"],
            "explanation": item["explanation"]
        })
    return parsed


def save_quiz_file(quiz_text):
    with open("latest_quiz.json", "w") as f:
        json.dump({"quiz_text": quiz_text}, f, indent=4)


def load_quiz_file():
    try:
        with open("latest_quiz.json", "r") as f:
            data = json.load(f)
        return data["quiz_text"]
    except FileNotFoundError:
        return None


def save_student_results(student_name, score, parsed_questions, user_answers):
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    results = []
    for i, q in enumerate(parsed_questions):
        results.append({
            "question": q["question"],
            "student_answer": user_answers[i],
            "correct_answer": q["correct"],
            "explanation": q["explanation"]
        })
    filename = f"results_{student_name}_{timestamp}.json"
    with open(filename, "w") as f:
        json.dump({"student_name": student_name, "score": score, "answers": results}, f, indent=4)
    return filename


def load_all_results():
    all_results = []
    for file in glob.glob("results_*.json"):
        with open(file, "r") as f:
            all_results.append(json.load(f))
    return all_results


# -------------------------------
# Streamlit App UI
# -------------------------------
st.title("🔐 Cybersecurity Quiz Platform")
mode = st.sidebar.selectbox("Select Mode:", ["Teacher", "Student"])


# -------------------------------
# Teacher Mode
# -------------------------------
if mode == "Teacher":
    st.header("📌 Teacher Dashboard - Generate Quiz")

    password = st.text_input("Enter Teacher Password:", type="password")
    if password != "admin123":
        st.warning("Please enter the correct password to access the dashboard.")
        st.stop()

    categories_input = st.text_area("Enter Training Categories / Topics:", "Introduction to Cybersecurity")

    if st.button("Generate Quiz"):
        if not categories_input.strip():
            st.error("Please enter at least one category.")
        else:
            with st.spinner("Generating quiz via Gemini..."):
                try:
                    quiz_text = generate_quiz(categories_input)
                    save_quiz_file(quiz_text)
                    st.success("✅ Quiz generated and saved successfully!")
                    st.subheader("Sample Questions Preview:")
                    parsed = parse_quiz(quiz_text)
                    for q in parsed[:3]:
                        st.write(q["question"])
                        st.write(q["options"])
                except Exception as e:
                    st.error(f"Error generating quiz: {e}")

    st.subheader("All Student Results")
    all_results = load_all_results()
    if all_results:
        df = pd.DataFrame([{"Student": r["student_name"], "Score": r["score"]} for r in all_results])
        st.table(df)

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Sheet1')

        st.download_button(
            label="📥 Download Results as Excel",
            data=buffer.getvalue(),
            file_name="student_results.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.info("No student results yet.")


# -------------------------------
# Student Mode
# -------------------------------
elif mode == "Student":
    st.header("📝 Take Quiz")
    student_name = st.text_input("Enter your name:").strip().replace(" ", "_") or "Unknown"

    quiz_text = load_quiz_file()
    if not quiz_text:
        st.warning("Quiz not yet generated by teacher. Please contact your teacher.")
    else:
        parsed_questions = parse_quiz(quiz_text)
        user_answers = []
        for i, q in enumerate(parsed_questions):
            st.subheader(f"Q{i+1}: {q['question']}")
            answer = st.radio("Choose your answer:", q["options"], key=f"q{i}")
            user_answers.append(answer)

        if st.button("Submit Answers"):
            score = 0
            for i, q in enumerate(parsed_questions):
                selected_letter = user_answers[i][0]
                if selected_letter == q["correct"]:
                    score += 1
            st.success(f"🎉 {student_name}, you scored {score} / {len(parsed_questions)}")
            filename = save_student_results(student_name, score, parsed_questions, user_answers)
            st.info(f"Results saved as **{filename}**")
