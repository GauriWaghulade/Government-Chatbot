import pandas as pd
from datasets import Dataset
from transformers import BertTokenizer, BertForSequenceClassification, Trainer, TrainingArguments

# Load your dataset
data = pd.read_csv('data/government_schemes.csv')

# Check for the necessary columns
if not all(col in data.columns for col in ['scheme_name', 'category']):
    raise ValueError("The dataset must contain 'scheme_name' and 'category' columns.")

# Map your labels (assuming 'category' is your target variable)
data['label'] = data['category'].astype('category').cat.codes  # Convert to categorical codes

# Prepare the dataset for fine-tuning (using 'scheme_name' for text, and 'label' for target variable)
dataset = Dataset.from_pandas(data[['scheme_name', 'label']])  # Use 'scheme_name' as text input and 'label' as the label

# Load the tokenizer and model
tokenizer = BertTokenizer.from_pretrained('bert-base-uncased')
model = BertForSequenceClassification.from_pretrained('bert-base-uncased', num_labels=len(data['label'].unique()))

# Tokenize the dataset
def tokenize_function(examples):
    return tokenizer(examples['scheme_name'], padding='max_length', truncation=True)

tokenized_datasets = dataset.map(tokenize_function, batched=True)

# Define training arguments
training_args = TrainingArguments(
    output_dir='./fine_tuned_model',  # Where to save the model
    eval_strategy='epoch',  # Evaluate at the end of each epoch
    learning_rate=2e-5,
    per_device_train_batch_size=8,  # Reduce if you're facing memory issues
    per_device_eval_batch_size=8,
    num_train_epochs=3,
    weight_decay=0.01,
    logging_dir='./logs',  # Directory for storing logs
    save_total_limit=2,  # Keep only the last 2 models
    save_steps=500,  # Save checkpoint every 500 steps
)

# Initialize Trainer
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_datasets,
)

# Start training
trainer.train()
