import requests

key = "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"
url = "https://openrouter.ai/api/v1/embeddings"
headers = {
    "Authorization": f"Bearer {key}",
    "HTTP-Referer": "https://studybuddyai.app",
    "X-Title": "StudyBuddyAI",
    "Content-Type": "application/json"
}
data = {
    "model": "openai/text-embedding-3-small",
    "input": "test"
}

try:
    print(f"Testing Key: {key[:10]}...")
    r = requests.post(url, json=data, headers=headers)
    print(f"Status Code: {r.status_code}")
    if r.status_code == 200:
        print("Success! Embedding generated.")
    else:
        print(f"Response: {r.text}")
except Exception as e:
    print(f"Error: {e}")
