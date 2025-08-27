from dotenv import load_dotenv
import os

load_dotenv() # load the data from .env file with key

openai_api_key = os.getenv("OPENAI_API_KEY") # save in variable the key from openai



