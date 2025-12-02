import os
from flask import Flask, request

app = Flask(__name__)

# Récupération des tokens depuis les variables d'environnement (sécurité)
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN")

@app.route("/", methods=["GET"])
def home():
    return "Le bot WhatsApp est en ligne !", 200

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    # 1. Vérification du Webhook par WhatsApp (GET)
    if request.method == "GET":
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if token == VERIFY_TOKEN:
            return challenge
        return "Erreur de vérification", 403

    # 2. Réception des messages (POST)
    if request.method == "POST":
        data = request.json
        print("Message reçu :", data)
        # ICI : Ajoute ta logique pour traiter le message
        return "Reçu", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)