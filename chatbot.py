import pandas as pd
import re
from flask import Flask, request, jsonify
from transformers import pipeline
from transformers import GPT2LMHeadModel, GPT2Tokenizer
import torch
import wandb

model_name = "gpt2"
tokenizer = GPT2Tokenizer.from_pretrained(model_name)
gpt2_model = GPT2LMHeadModel.from_pretrained(model_name)

app = Flask(__name__)

# Initialize Weights & Biases
wandb.init(project="chatbot", entity="11juanandrades-fr-conceicao-rodrigues-college-of-engineering")

# Load data
data = pd.read_csv('data/government_schemes.csv')

# Load Hugging Face model for dynamic answering
generator = pipeline('text-generation', model='gpt2')  # Replace with a suitable model

def find_scheme_info(query):
    query_lower = query.lower()
    attributes = {
        "scheme_name": "Scheme Name",
        "category": "Category",
        "eligibility": "Eligibility",
        "age_group": "Age Group",
        "benefits": "Benefits",
        "website_url": "Website URL"
    }
    
    # Identify requested attributes
    requested_attributes = []
    for attr, attr_name in attributes.items():
        if attr in query_lower:
            requested_attributes.append(attr)

    # Search for matching scheme in the data
    for index, row in data.iterrows():
        if row['scheme_name'].lower() in query_lower:
            # Gather details to pass to GPT-2 for framing a response
            details = {}
            for attr in requested_attributes:
                details[attributes[attr]] = row[attr]

            # If no specific attribute is requested, provide a general description
            if not requested_attributes:
                general_description = f"{row['scheme_name'].capitalize()}: {row['benefits']}."
                return general_description
            
            # Generate a GPT-2 response based on retrieved details
            prompt = "Provide information about the following scheme in a natural language description:\n"
            for key, value in details.items():
                prompt += f"{key}: {value}\n"
            prompt += "Please provide a complete and informative response."

            # Generate response with GPT-2
            inputs = tokenizer.encode(prompt, return_tensors="pt")
            outputs = gpt2_model.generate(inputs, max_length=150, num_return_sequences=1, no_repeat_ngram_size=2, temperature=0.7)
            response = tokenizer.decode(outputs[0], skip_special_tokens=True)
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


# To run the app when this script is executed
app.run(debug=True)
