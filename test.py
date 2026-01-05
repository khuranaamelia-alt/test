from flask import Flask, request, render_template_string
import random

app = Flask(__name__)

colors = ["Red", "Orange", "Yellow", "Green", "Blue", "Indigo", "Violet"]
secret_color = random.choice(colors)

HTML = """
<!DOCTYPE html>
<html>
<head>
  <title>Rainbow Game</title>
  <style>
    body {
      background: linear-gradient(135deg, #c77dff, #9d4edd);
      font-family: Arial, sans-serif;
      color: white;
      text-align: center;
      height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
    }
    .card {
      background: rgba(0,0,0,0.25);
      padding: 30px;
      border-radius: 16px;
      width: 300px;
    }
    input {
      padding: 10px;
      border-radius: 8px;
      border: none;
      width: 90%;
      margin-bottom: 10px;
    }
    button {
      padding: 10px 20px;
      border-radius: 8px;
      border: none;
      background: white;
      color: #6a00f4;
      font-weight: bold;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="card">
    <h1>🌈 Rainbow Guess</h1>
    <p>Guess the hidden color</p>

    <form method="POST">
      <input name="guess" placeholder="Type a color" required>
      <button type="submit">Guess</button>
    </form>

    <p>{{ message }}</p>
  </div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    global secret_color
    message = ""

    if request.method == "POST":
        guess = request.form["guess"].capitalize()
        if guess == secret_color:
            message = f"🎉 Correct it was {secret_color}"
            secret_color = random.choice(colors)
        else:
            message = "❌ Wrong try again"

    return render_template_string(HTML, message=message)

if __name__ == "__main__":
    app.run(debug=True)


