from flask import Flask ,render_template ,request ,jsonify
import os
from dotenv import load_dotenv
from openai import OpenAI
from flask_sqlalchemy import SQLAlchemy


app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///assistant.db'
db = SQLAlchemy(app)

class ChatHistory(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    question = db.Column(db.Text,nullable=False)
    answer = db.Column(db.Text,nullable=False)
    create_at = db.Column(db.DateTime, server_default=db.func.now())

class EmailSummary(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    original_email = db.Column(db.Text,nullable=False)
    summary = db.Column(db.Text,nullable=False)
    create_at = db.Column(db.DateTime, server_default=db.func.now())    

load_dotenv()
api_key = os.getenv("Grok_API_KEY")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1",
    )

@app.route("/")
def hello_world():
    return render_template("index.html")

@app.route("/ask", methods=["POST"] )
def ask():
    question =request.form.get("question")

    response = client.responses.create(
        input=[
                {"role": "system", "content": "Act like a helpfull personal assistant"},
                {"role":"user", "content":question}
            ],
            model="openai/gpt-oss-20b",
            temperature = 0.2,
            max_output_tokens = 1028
        )
    answer = response.output_text.strip()

    #Database me save karo 
    entry= ChatHistory(question=question,answer=answer)
    db.session.add(entry)
    db.session.commit()

    return jsonify({"response":answer}),200

@app.route("/summarize", methods=["POST"])
def summarize():
    email_text =request.form.get("email")
    prompt = f"summarize the following email in 2-3 sentences : {email_text}"
    response = client.responses.create(
        input=[
                {"role": "system", "content": "Act like an expert email assistant"},
                {"role":"user", "content":prompt}
        ],
        model="openai/gpt-oss-20b",
        temperature = 0.3,
        max_output_tokens = 512
    )
    summary =response.output_text.strip()

    entry= ChatHistory(original_email=email_text ,summary=summary)
    db.session.add(entry)
    db.session.commit()

    return jsonify({"response":summary}),200

@app.route("/history",methods=["GET"])
def save_history():
    chats = ChatHistory.query.order_by(ChatHistory.create_at.desc()).limit(25).all()
    return jsonify([{"question":c.question,"answer":c.answer} for c in chats])

with app.app_context():
    db.create_all()

if __name__ == "__main__":
   app.run(debug=True) 