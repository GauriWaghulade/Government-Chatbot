from flask import Flask, request, jsonify
import pandas as pd
import re
import os
import csv
import wandb
from transformers import pipeline

app = Flask(__name__)

# Initialize Weights & Biases
wandb.init(project="government_schemes_chatbot", entity="your_entity_name")

# Load CSV data once during app initialization
data = pd.read_csv('data/education_schemes.csv')

# Clean column names
data.columns = data.columns.str.strip().str.lower().str.replace(' ', '_')

# Normalize text
data['scheme_name'] = data['scheme_name'].str.lower()
data['eligibility'] = data['eligibility'].str.lower()

# Feedback file path
feedback_file_path = 'data/feedback.csv'

# Ensure feedback file exists
if not os.path.exists(feedback_file_path):
    with open(feedback_file_path, 'w', newline='') as feedback_file:
        writer = csv.writer(feedback_file)
        writer.writerow(['Question', 'Answer', 'Feedback'])  # Create header
        
# Function to store feedback
def store_feedback(question, answer, feedback):
    with open(feedback_file_path, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([question, answer, feedback])

# Load Hugging Face model for dynamic answering
generator = pipeline('text-generation', model='gpt-2')  # Use a model suitable for your needs

def find_scheme_info(query):
    query_lower = query.lower()
    
    # Check if the user explicitly asks for a link
    want_link = 'link' in query_lower or 'website' in query_lower or 'url' in query_lower

    # Search for matching scheme
    for index, row in data.iterrows():
        if row['scheme_name'] in query_lower or row['eligibility'] in query_lower:
            response = f"Scheme: {row['scheme_name'].capitalize()}, Eligibility: {row['eligibility']}"
            if want_link:
                response += f", Link: {row['website_url']}"
            return response
    
    return "No matching scheme found."

# Route to handle user queries
@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()

    if not data or 'user_input' not in data:
        return jsonify({"error": "No input provided"}), 400

    user_input = data['user_input'].lower()
    print(f"Data received: {user_input}")

    # Replace "to" with "-" to handle age ranges
    user_input = user_input.replace("to", "-")

    # 1. Greeting detection
    if re.search(r'hello|hi|hey', user_input):
        response = "Hello! How can I assist you with government schemes today?"
        wandb.log({"user_input": user_input, "response": response})
        return jsonify({"response": response})

    # 2. Help functionality
    if re.search(r'what can you do|what are you able to do|what are you for|what information|info you have', user_input):
        response = ("You can ask me about various government schemes. Example queries:\n"
                    "1. List schemes for both boys and girls\n"
                    "2. Tell me about the midday meal scheme\n"
                    "3. List scholarship schemes\n"
                    "4. List schemes for farmers")
        wandb.log({"user_input": user_input, "response": response})
        return jsonify({"response": response})

    # 3. Specific scheme requests
    response = find_scheme_info(user_input)

    # 4. Use dynamic answering for unrecognized input
    if response == "No matching scheme found.":
        response = generator(f"Generate a detailed response based on: {user_input}", max_length=150)[0]['generated_text']
    
    wandb.log({"user_input": user_input, "response": response})
    return jsonify({"response": response})

# Route to handle feedback submission
@app.route('/feedback', methods=['POST'])
def feedback():
    feedback_data = request.get_json()

    if not feedback_data or 'question' not in feedback_data or 'answer' not in feedback_data or 'feedback' not in feedback_data:
        return jsonify({"error": "Invalid input. 'question', 'answer', and 'feedback' fields are required."}), 400

    # Append feedback to CSV
    store_feedback(feedback_data['question'], feedback_data['answer'], feedback_data['feedback'])

    return jsonify({"message": "Feedback submitted successfully."}), 200


if __name__ == '__main__':
    app.run(debug=True)
