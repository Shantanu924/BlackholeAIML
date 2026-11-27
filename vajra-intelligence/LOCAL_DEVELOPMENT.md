# Local Development

From `C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --host 127.0.0.1 --port 8100
```

In a second terminal, from `...\vajra-intelligence\dashboard`:

```powershell
npm ci
npm run dev
```

The backend is `http://127.0.0.1:8100`; the Vite dashboard is normally `http://127.0.0.1:5173/dashboard/`. Native intelligence execution does not require Docker and never starts protected services.
To check the new truth board use `Invoke-WebRequest http://127.0.0.1:8100/intelligence/readiness`.
The assessment response distinguishes `ADVISORY_COMPLETE` from `INCOMPLETE` and always
sets `protected_workflow_complete` to false.
