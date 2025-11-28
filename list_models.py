from google.genai import Client
import os

client = Client(api_key="AIzaSyC-dC29_eyCOuym4MtXKsQKywwOIMtC4cA")

try:
    print("Listing models...")
    for model in client.models.list():
        print(model.name)
except Exception as e:
    print(f"Error: {e}")
