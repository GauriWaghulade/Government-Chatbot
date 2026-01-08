import pandas as pd
from transformers import BertTokenizer, BertForSequenceClassification
import torch
import os

# Load the CSV file
df = pd.read_csv('data/education_schemes.csv')

# Load BERT model and tokenizer
tokenizer = BertTokenizer.from_pretrained('bert-base-uncased')
model = BertForSequenceClassification.from_pretrained('bert-base-uncased', num_labels=2)

# Temporary file for storing queries, answers, and feedback
feedback_file = 'feedback.csv'

# Check if feedback file exists, if not create it
if not os.path.exists(feedback_file):
    pd.DataFrame(columns=['User Query', 'Chatbot Answer', 'Feedback']).to_csv(feedback_file, index=False)

def get_bert_response(text):
    # Tokenize the input text
    inputs = tokenizer(text, return_tensors='pt', padding=True, truncation=True, max_length=512)

    # Get model predictions
    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits

    # Determine the predicted class (for now, this could just help drive the logic)
    predicted_class = torch.argmax(logits, dim=1).item()
    
    # Return a more human-like response based on the prediction
    if predicted_class == 0:
        return "I'm sorry, I couldn't find any relevant information right now. Could you clarify your question?"
    elif predicted_class == 1:
        return "Here's some information that might help you out!"

def store_query_answer_feedback(user_query, chatbot_answer, feedback=None):
    # Append the query-answer pair with optional feedback to the CSV file
    feedback_data = pd.read_csv(feedback_file)
    feedback_data = feedback_data.append({
        'User Query': user_query,
        'Chatbot Answer': chatbot_answer,
        'Feedback': feedback
    }, ignore_index=True)
    
    feedback_data.to_csv(feedback_file, index=False)

def get_response(user_input):
    # Use BERT for response generation
    bert_response = get_bert_response(user_input)

    # Store the question and response in the temporary feedback file
    store_query_answer_feedback(user_input, bert_response)

    return bert_response  # Return the generated response
