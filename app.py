import os
import json
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq Free Tier (`llama-3.1-8b-instant`)")

# Sidebar for API Key and Quiz Settings
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Get a free API key at console.groq.com",
    )
    model_choice = st.selectbox(
        "Free Model",
        options=[
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
            "openai/gpt-oss-20b",
        ],
        index=0,
        help="llama-3.1-8b-instant offers the highest free daily request limit.",
    )
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

# Initialize session state
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(client: Groq, topic: str, count: int, level: str, model: str):
    prompt = f"""
    Generate a {level.lower()}-level multiple-choice quiz about "{topic}" with {count} questions.
    Return ONLY valid JSON matching this exact schema:
    {{
      "questions": [
        {{
          "question": "Question text here?",
          "options": ["Option A", "Option B", "Option C", "Option D"],
          "answer": "Exact text of the correct option",
          "explanation": "Brief explanation of why this answer is correct."
        }}
      ]
    }}
    Ensure the "answer" field matches one of the strings in "options" character-for-character.
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are an expert educator that outputs strictly valid JSON quizzes.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
        response_format={"type": "json_object"},
    )

    return json.loads(response.choices[0].message.content)


# Main Topic Input
topic = st.text_input(
    "Enter a quiz topic:",
    placeholder="e.g., Data Structures in Java, World History, Python Basics...",
)

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                client = Groq(api_key=api_key)
                st.session_state.quiz_data = generate_quiz(
                    client, topic, num_questions, difficulty, model_choice
                )
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Render the Quiz Form
if st.session_state.quiz_data:
    questions = st.session_state.quiz_data.get("questions", [])
    st.divider()

    with st.form("quiz_form"):
        user_answers = {}
        for i, q in enumerate(questions):
            st.subheader(f"Q{i + 1}. {q['question']}")
            user_answers[i] = st.radio(
                "Choose an answer:",
                options=q["options"],
                key=f"q_{i}",
                index=None,
                label_visibility="collapsed",
            )
            st.write("")

        submit_btn = st.form_submit_button("Submit Answers")
        if submit_btn:
            st.session_state.submitted = True

    # Score and Feedback Display
    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")

        for i, q in enumerate(questions):
            selected = user_answers.get(i)
            correct = q["answer"]
            if selected == correct:
                score += 1
                st.success(f"**Q{i + 1}: Correct!** ({selected})")
            else:
                st.error(
                    f"**Q{i + 1}: Incorrect.** You chose: `{selected or 'No answer'}` | Correct: `{correct}`"
                )
            st.info(f"💡 {q.get('explanation', '')}")

        st.metric("Final Score", f"{score} / {len(questions)}")