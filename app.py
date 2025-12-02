import os
import json
import requests
from flask import Flask, request

app = Flask(__name__)

# --- CONFIGURATION ---
# On récupère les identifiants depuis Render
ID_INSTANCE = os.environ.get("ID_INSTANCE")
API_TOKEN_INSTANCE = os.environ.get("API_TOKEN_INSTANCE")

# L'URL de base de Green API
API_URL = f"https://api.green-api.com/waInstance{ID_INSTANCE}"

def envoyer_message(chat_id, texte):
    """Envoie un message via Green API"""
    url = f"{API_URL}/sendMessage/{API_TOKEN_INSTANCE}"
    payload = {
        "chatId": chat_id,
        "message": texte
    }
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        print(f"Réponse envoi : {response.status_code}")
    except Exception as e:
        print(f"Erreur d'envoi : {e}")

@app.route("/", methods=["GET"])
def home():
    return "Le bot Green API est en ligne !", 200

@app.route("/webhook", methods=["POST"])
def webhook():
    # Green API envoie les données en JSON via POST
    data = request.json
    
    # Afficher les données reçues dans les logs Render (pour déboguer)
    # print("Reçu :", json.dumps(data, indent=2))

    try:
        # On vérifie si c'est un message entrant (incomingMessageReceived)
        # Et on s'assure que ce n'est pas un message envoyé par nous-mêmes (outgoing)
        if data.get("typeWebhook") == "incomingMessageReceived":
            
            sender_data = data.get("senderData", {})
            message_data = data.get("messageData", {})
            
            # Récupérer l'ID du chat (c'est le numéro de téléphone + @c.us)
            chat_id = sender_data.get("chatId")
            
            # Récupérer le texte du message
            text_message = message_data.get("textMessageData", {}).get("textMessage")

            if text_message:
                print(f"Message de {chat_id}: {text_message}")
                
                # --- TA LOGIQUE DE RÉPONSE ICI ---
                reponse = f"Bien reçu via Green API : {text_message}"
                
                envoyer_message(chat_id, reponse)

    except Exception as e:
        print(f"Erreur dans le traitement : {e}")

    # Toujours répondre 200 OK pour dire à Green API qu'on a bien reçu
    return "OK", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)