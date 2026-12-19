import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from werkzeug.utils import secure_filename

APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

MODEL_NAME = "gemini-3.5-flash-lite"
ALLOWED_EXTENSIONS = {".pdf"}
MAX_UPLOAD_MB = 20

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

# One-user-at-a-time project state, as requested in the assignment.
chat = None
current_pdf_path = None
summary_text = ""


class QuizQuestion(BaseModel):
    question: str = Field(description="A clear question based on the uploaded document.")
    choices: list[str] = Field(
        description="Exactly four answer choices. Keep each choice concise.",
        min_length=4,
        max_length=4,
    )
    correct_answer: str = Field(
        description="The exact text of the correct choice; it must match one choice."
    )
    explanation: str = Field(description="A brief explanation grounded in the document.")


class Quiz(BaseModel):
    questions: list[QuizQuestion] = Field(
        description="Exactly five multiple-choice questions based on the document.",
        min_length=5,
        max_length=5,
    )


def get_client():
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not set. Add it to your environment before starting the app."
        )
    return genai.Client(api_key=api_key)


def allowed_pdf(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/upload", methods=["POST"])
def upload_pdf():
    global chat, current_pdf_path, summary_text

    uploaded_file = request.files.get("pdf")
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({"error": "Choose a PDF file first."}), 400

    if not allowed_pdf(uploaded_file.filename):
        return jsonify({"error": "Please upload a file with a .pdf extension."}), 400

    safe_name = secure_filename(uploaded_file.filename) or "document.pdf"
    pdf_path = UPLOAD_DIR / "document.pdf"
    uploaded_file.save(pdf_path)

    try:
        client = get_client()
        pdf_part = types.Part.from_bytes(
            data=pdf_path.read_bytes(),
            mime_type="application/pdf",
        )
        rules = (
            "You are Digital Agora, a friendly and accurate study tutor. "
            "Use only information contained in the uploaded PDF. "
            "Do not use outside knowledge to fill gaps. If something is not stated "
            "or cannot be determined from the PDF, clearly say that it is not in "
            "the document. Keep explanations clear and student-friendly."
        )
        new_chat = client.chats.create(
            model=MODEL_NAME,
            config=types.GenerateContentConfig(system_instruction=rules),
        )
        prompt = (
            "Read the uploaded PDF. Give a short, useful summary in a few sentences, "
            "then list exactly five key points. Use this format:\n"
            "SUMMARY:\n...\n\nKEY POINTS:\n1. ...\n2. ...\n3. ...\n4. ...\n5. ..."
        )
        response = new_chat.send_message([pdf_part, prompt])
        summary_text = response.text or "Gemini did not return a summary."
        chat = new_chat
        current_pdf_path = str(pdf_path)

        return jsonify({
            "message": f"Successfully uploaded {safe_name}.",
            "summary": summary_text,
        })
    except Exception as exc:
        chat = None
        current_pdf_path = None
        summary_text = ""
        return jsonify({"error": f"Could not process the PDF: {exc}"}), 500


@app.route("/api/ask", methods=["POST"])
def ask_question():
    if chat is None:
        return jsonify({"error": "Upload a PDF before asking a question."}), 400

    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Enter a question first."}), 400

    try:
        response = chat.send_message(question)
        return jsonify({"answer": response.text or "I couldn't generate an answer."})
    except Exception as exc:
        return jsonify({"error": f"Gemini could not answer: {exc}"}), 500


@app.route("/api/quiz", methods=["POST"])
def create_quiz():
    if current_pdf_path is None:
        return jsonify({"error": "Upload a PDF before creating a quiz."}), 400

    try:
        client = get_client()
        pdf_part = types.Part.from_bytes(
            data=Path(current_pdf_path).read_bytes(),
            mime_type="application/pdf",
        )
        prompt = (
            "Create exactly five useful multiple-choice study questions using only "
            "the uploaded PDF. Each question must have exactly four distinct choices. "
            "Set correct_answer to the exact text of one of its choices. Include a "
            "short explanation supported by the PDF. Vary the topics and avoid "
            "questions that require outside knowledge."
        )
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[pdf_part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=Quiz,
            ),
        )
        quiz = Quiz.model_validate_json(response.text)
        return jsonify({"questions": [q.model_dump() for q in quiz.questions]})
    except Exception as exc:
        return jsonify({"error": f"Could not create the quiz: {exc}"}), 500


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": f"That file is too large. The limit is {MAX_UPLOAD_MB} MB."}), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
