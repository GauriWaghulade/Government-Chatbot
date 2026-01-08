from flask import Flask, request, jsonify
import pandas as pd
import re
import os
import csv

app = Flask(__name__)

# Load CSV data once during app initialization
data = pd.read_csv('data/education_schemes.csv')

# Clean column names
data.columns = data.columns.str.strip().str.lower().str.replace(' ', '_')

# Normalize text
data['scheme_name'] = data['scheme_name'].str.lower()
data['eligibility'] = data['eligibility'].str.lower()
data['gender'] = data['gender'].str.lower()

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

def find_scheme_info(query):
    query_lower = query.lower()
    
    # Check if the user explicitly asks for a link
    want_link = 'link' in query_lower or 'website' in query_lower or 'url' in query_lower

    # Search for matching scheme
    for index, row in data.iterrows():
        if row['scheme_name'] in query_lower or row['eligibility'] in query_lower or row['gender'] in query_lower:
            if want_link:
                return f"Scheme: {row['scheme_name'].capitalize()}, Eligibility: {row['eligibility']}, Gender: {row['gender']}, Link: {row['website_url']}"
            else:
                return f"Scheme: {row['scheme_name'].capitalize()}, Eligibility: {row['eligibility']}, Gender: {row['gender']}"
    
    return "No matching scheme found."


# Function to list schemes by criteria (sector, gender, etc.)
def list_schemes_by_criteria(criteria):
    filtered_schemes = data[
        (data['sector'].str.contains(criteria, case=False)) |
        (data['scheme_name'].str.contains(criteria, case=False)) |
        (data['gender'].str.contains(criteria, case=False))
    ]
    
    return filtered_schemes

# Function to filter schemes by age
def filter_by_age(schemes, age_limit):
    eligible_schemes = []
    
    if '-' in age_limit:
        min_age, max_age = map(int, age_limit.split('-'))
    else:
        min_age = max_age = int(age_limit)

    for index, row in schemes.iterrows():
        age_range = row['age'].split('-')

        if len(age_range) > 0:
            try:
                row_min_age = int(age_range[0]) if age_range[0] else 0
                row_max_age = int(age_range[1]) if len(age_range) > 1 and age_range[1] else row_min_age
            except ValueError:
                continue

            if (row_min_age <= max_age) and (row_max_age >= min_age):
                eligible_schemes.append(row['scheme_name'])

    return eligible_schemes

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
        return jsonify({"response": response})

    # 2. Help functionality
    if re.search(r'what can you do|what are you able to do|what are you for|what information|info you have', user_input):
        response = ("You can ask me about various government schemes. Example queries:\n"
                    "1. List schemes for both boys and girls\n"
                    "2. Tell me about the midday meal scheme\n"
                    "3. List scholarship schemes\n"
                    "4. List schemes for farmers")
        return jsonify({"response": response})

    # 3. List all schemes
    if "list all the schemes" in user_input:
        schemes = list_schemes_by_criteria('')['scheme_name'].tolist()
        return jsonify({"response": schemes})

    # 4. Age-based schemes
    if "age" in user_input:
        criteria = re.findall(r'(\d+)(?:-|\s+to\s+)(\d+)|(\d+)', user_input)
        age_limit = None
        for match in criteria:
            if match[0] and match[1]:
                age_limit = f"{match[0]}-{match[1]}"
                break
            elif match[2]:
                age_limit = match[2]
                break

        if age_limit:
            schemes = list_schemes_by_criteria('education')
            eligible_schemes = filter_by_age(schemes, age_limit)
            if eligible_schemes:
                return jsonify({"response": f"Schemes applicable for age {age_limit}: {', '.join(eligible_schemes)}"})
            else:
                return jsonify({"response": f"No schemes found for age {age_limit}."})

    # 5. Gender-based schemes (for boys, girls, or both)
    if "for girls" in user_input or "for boys" in user_input or "for both" in user_input:
        schemes = list_schemes_by_criteria('education')
        if "for girls" in user_input:
            eligible_schemes = schemes[(schemes['gender'] == 'girls') | (schemes['gender'] == 'both')]
        elif "for boys" in user_input:
            eligible_schemes = schemes[(schemes['gender'] == 'boys') | (schemes['gender'] == 'both')]
        else:  # for both
            eligible_schemes = schemes[schemes['gender'] == 'both']

        if not eligible_schemes.empty:
            return jsonify({"response": f"Schemes available: {', '.join(eligible_schemes['scheme_name'].tolist())}"})
        else:
            return jsonify({"response": "No schemes found for the specified gender."})

    # 6. Specific scheme requests (e.g., midday meal scheme)
    if re.search(r'midday meal', user_input):
        response = "The Midday Meal Scheme provides children with nutritious meals to improve school attendance and health."
        return jsonify({"response": response})

    # 7. Fallback response
    response = find_scheme_info(user_input)
    
    # 8. Default fallback for unrecognized input
    if response == "Scheme information not found.":
        response = "I'm not sure I understand. Could you rephrase your question or ask something else?"

    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)

# Route to handle feedback submission
@app.route('/feedback', methods=['POST'])
def feedback():
    feedback_data = request.get_json()

    if not feedback_data or 'question' not in feedback_data or 'answer' not in feedback_data or 'feedback' not in feedback_data:
        return jsonify({"error": "Invalid input. 'question', 'answer', and 'feedback' fields are required."}), 400

    # Append feedback to CSV
    with open(feedback_file_path, 'a', newline='') as feedback_file:
        writer = csv.writer(feedback_file)
        writer.writerow([feedback_data['question'], feedback_data['answer'], feedback_data['feedback']])

    return jsonify({"message": "Feedback submitted successfully."}), 200


if __name__ == '__main__':
    app.run(debug=True)
