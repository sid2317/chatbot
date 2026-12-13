# Thumbline Practice Coach

## Run on your computer
1. Get a free API key at https://aistudio.google.com (Get API key).
2. Create `.streamlit/secrets.toml` with: GEMINI_API_KEY = "your key"
3. pip install -r requirements.txt
4. streamlit run app.py

## Share it (viewers need no account)
1. Put these files in a new GitHub repository. Never upload your key.
2. At https://share.streamlit.io, create an app from the repository, main file app.py.
3. Under Advanced settings, Secrets, paste the GEMINI_API_KEY line.
4. Deploy, make sure the app is public, and test the link in a private window.

If the app is asleep on grading day, opening it wakes it. Check it yourself first.
