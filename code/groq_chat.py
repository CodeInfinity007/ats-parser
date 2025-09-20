from groq import Groq
from dotenv import load_dotenv
import os
import json

# --- Setup ---
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key=groq_api_key)

def read_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            text = file.read()
        return text
    except FileNotFoundError:
        print(f"The file at {file_path} was not found.")
    except IOError as e:
        print(f"An error occurred: {e}")


def extract_jd_info(jd_text):
    prompt_txt = read_file('code\prompt.txt')

    prompt = f"""
    {prompt_txt}
    \"\"\"{jd_text}\"\"\"
    """

    # Call Groq API
    completion = client.chat.completions.create(
        model="gemma2-9b-it",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_completion_tokens=1024,
        top_p=1,
        stream=False
    )

    # Extract response
    response_text = completion.choices[0].message.content

    # Parse JSON safely
    try:
        jd_data = json.loads(response_text)
        if not isinstance(jd_data, list):
            jd_data = [jd_data]
    except:
        jd_data = []

    return jd_data
