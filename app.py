import os
import json
import requests
import google.generativeai as genai
from flask import Flask, request, jsonify

app = Flask(__name__)

# --- CONFIGURATION DE LA PLATEFORME ---
# Ta clé Gemini à toi (ou tu peux demander celle du client plus tard)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

# Base de données des BOTS (clients)
# Structure : { "110110110": { "token": "abc...", "context": "Tu es..." } }
BOTS_DB_FILE = "bots_db.json"

def load_bots():
    if os.path.exists(BOTS_DB_FILE):
        with open(BOTS_DB_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_bot(id_instance, data):
    bots = load_bots()
    bots[id_instance] = data
    with open(BOTS_DB_FILE, 'w') as f:
        json.dump(bots, f, indent=4)

# --- ROUTE 1 : API POUR TON FRONTEND REACT (Création de bot) ---
@app.route("/api/create-bot", methods=["POST"])
def create_bot():
    """
    C'est ici que ton site React enverra les infos quand
    un utilisateur crée son bot.
    """
    data = request.json
    
    id_instance = data.get("idInstance")
    api_token = data.get("apiToken")
    context = data.get("context") # Le "rôle" du bot
    
    if not id_instance or not api_token or not context:
        return jsonify({"error": "Il manque des informations"}), 400
    
    # 1. On enregistre le bot dans notre base
    bot_info = {
        "api_token": api_token,
        "context": context
    }
    save_bot(id_instance, bot_info)
    
    # 2. AUTOMATISATION (Optionnel mais classe) :
    # On configure automatiquement le Webhook chez Green API pour le client
    # pour qu'il n'ait pas à le faire lui-même.
    try:
        set_webhook_url(id_instance, api_token)
    except Exception as e:
        print(f"Attention, impossible de configurer le webhook auto : {e}")

    return jsonify({"status": "Bot créé avec succès !", "bot_id": id_instance}), 200

def set_webhook_url(id_instance, api_token):
    """Dit à Green API d'envoyer les messages vers NOTRE serveur"""
    # L'URL de ton serveur Render actuel
    MY_SERVER_URL = "https://gost-lz4y.onrender.com/webhook" 
    
    url = f"https://api.green-api.com/waInstance{id_instance}/setSettings/{api_token}"
    payload = {
        "webhookUrl": MY_SERVER_URL,
        "incomingWebhook": "yes",
        "outgoingWebhook": "yes"
    }
    requests.post(url, json=payload)

# --- ROUTE 2 : LE WEBHOOK CENTRAL (Gestion des messages) ---
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    
    # 1. Identifier quel bot est concerné
    # Green API envoie toujours "instanceData" avec l'ID
    try:
        instance_data = data.get("instanceData", {})
        id_instance = str(instance_data.get("idInstance"))
        
        if not id_instance:
            return "Ignored", 200

        # 2. Chercher ce bot dans notre base de données
        bots = load_bots()
        bot_config = bots.get(id_instance)
        
        if not bot_config:
            print(f"Message reçu pour l'instance {id_instance} mais bot inconnu.")
            return "Bot not found", 200

        # Si c'est un message entrant d'un utilisateur
        if data.get("typeWebhook") == "incomingMessageReceived":
            traiter_message(data, bot_config, id_instance)

    except Exception as e:
        print(f"Erreur Webhook : {e}")

    return "OK", 200

def traiter_message(data, bot_config, id_instance):
    """Logique IA"""
    sender_data = data.get("senderData", {})
    message_data = data.get("messageData", {})
    chat_id = sender_data.get("chatId")
    user_msg = message_data.get("textMessageData", {}).get("textMessage")
    
    if not user_msg:
        return

    # 1. Interroger Gemini avec le contexte du client
    try:
        prompt = f"Rôle : {bot_config['context']}\n\nUtilisateur : {user_msg}"
        response_ia = model.generate_content(prompt).text
    except:
        response_ia = "Désolé, je suis en maintenance."

    # 2. Répondre via Green API avec le TOKEN DU CLIENT
    url = f"https://api.green-api.com/waInstance{id_instance}/sendMessage/{bot_config['api_token']}"
    payload = {
        "chatId": chat_id,
        "message": response_ia
    }
    requests.post(url, json=payload)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)