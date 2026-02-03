from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import os
import requests
import mysql.connector
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# ---------------- LOAD ENV ----------------
load_dotenv()

app = Flask(__name__)
app.secret_key = "chatbot-secret-key"

# ---------------- CONFIG ----------------
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# ---------------- DATABASE ----------------
def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

# ---------------- SIGNUP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = generate_password_hash(request.form.get("password"))

        if not username or not email:
            return render_template("signup.html", error="All fields required")

        db = get_db()
        cur = db.cursor()

        try:
            cur.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, password)
            )
            db.commit()
            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:
            return render_template(
                "signup.html",
                error="Username or Email already exists"
            )

        finally:
            cur.close()
            db.close()

    return render_template("signup.html")


# ---------------- LOGIN (USERNAME OR EMAIL) ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identifier = request.form.get("username")  # username OR email
        password = request.form.get("password")

        db = get_db()
        cur = db.cursor(dictionary=True)

        if "@" in identifier:
            cur.execute("SELECT * FROM users WHERE email=%s", (identifier,))
        else:
            cur.execute("SELECT * FROM users WHERE username=%s", (identifier,))

        user = cur.fetchone()
        cur.close()
        db.close()

        if user and check_password_hash(user["password"], password):
            session["user"] = user["username"]
            return redirect(url_for("home"))

        return render_template(
            "login.html",
            error="Invalid username/email or password"
        )

    return render_template("login.html")


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- HOME ----------------
@app.route("/")
def home():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("index.html")


# ---------------- CHATBOT ----------------
@app.route("/chat", methods=["POST"])
def chat():
    if "user" not in session:
        return jsonify({"reply": "Please login first."})

    message = request.form.get("message", "").strip()
    uploaded_file = request.files.get("file")

    file_note = ""
    if uploaded_file and uploaded_file.filename:
        filename = secure_filename(uploaded_file.filename)
        uploaded_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        file_note = f"\nUser uploaded file: {filename}"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "meta-llama/llama-3.1-8b-instruct",
        "temperature": 0.6,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a friendly AI assistant. "
                    "Reply in short, clear, and helpful sentences. "
                    "Keep answers concise and easy to understand."
                )
            },
            {
                "role": "user",
                "content": message + file_note
            }
        ]
    }

    try:
        res = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        reply = res.json()["choices"][0]["message"]["content"]
    except Exception:
        reply = "Sorry, something went wrong. Please try again."

    return jsonify({"reply": reply})


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
