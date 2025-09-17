
P2P Solar Demo - Step 1 (Run locally)

Files created:
- /mnt/data/p2p_streamlit_demo/app.py  (Streamlit demo app)
- When run, the app creates ./p2p_data/ with data.json, tokens.json, ledger.json, wallets.json

How to run (Linux / macOS):
1. Open terminal
2. python3 -m venv venv
3. source venv/bin/activate
4. pip install streamlit pandas
5. cd /mnt/data/p2p_streamlit_demo
6. streamlit run app.py

How to run (Windows PowerShell):
1. python -m venv venv
2. .\\venv\\Scripts\\Activate.ps1
3. pip install streamlit pandas
4. cd \\mnt\\data\\p2p_streamlit_demo
5. streamlit run app.py

What you'll see:
- Browser UI showing simulated meter data, tokens, wallets, ledger.
- Use sidebar to act as buyer and click Buy buttons to execute trades.
- JSON files saved in ./p2p_data/ for inspection / export.
