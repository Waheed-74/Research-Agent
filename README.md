# Research Desk
A single CrewAI agent that writes reports from DuckDuckGo search results using Gemini.

## Run on your computer (Python 3.12)
    python -m venv venv
    venv\Scripts\activate        (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, add your key, then:

    streamlit run app.py

Never upload `secrets.toml` to GitHub.
