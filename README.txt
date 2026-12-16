EDUMIND AI - START HERE

1. Copy these files into your existing EduMindAI folder.
2. Rename .env.example to .env.
3. Open .env and replace put_your_api_key_here with your own API key.
4. Keep .env private. Never upload or share it.
5. In PowerShell, from the EduMindAI folder, run:

   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   .\venv\Scripts\python.exe -m streamlit run app.py

6. Open http://localhost:8501 in your browser.

If you do not have an API key, the website can open, but AI replies
will not work until a valid API key and API access are configured.
