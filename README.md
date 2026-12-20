# Blanket Run

A public hackathon demo for winter relief. Use fictional records only. Anyone with the URL can read and change records. No authentication or personal information belongs here.

## Windows quick start

Extract the project, open PowerShell in the folder containing package.json and install Python 3.11 or 3.12 and Node.js 22 or 24 with npm. Run once:

```powershell
python -m pip install --target .deps -r backend/requirements.txt uvicorn pyyaml
npm.cmd ci
```

Start the API in that window:

```powershell
powershell -ExecutionPolicy Bypass -File .\local.ps1
```

In another PowerShell window in the same folder:

```powershell
npm.cmd run dev
```

Open http://127.0.0.1:5173 after both servers start. In a third window run these optional checks:

```powershell
python seed.py
$env:PYTHONPATH=".deps"
python check.py
npm.cmd run build
```

Refresh the dashboard. On an empty database the fictional examples give 720 donated, 440 available, 160 allocated and 120 delivered. Repeat seeding reuses fixed IDs. Stop each server with Ctrl+C. Local records persist in blanket.db. Keep ports 8000 and 5173 free. Leave VITE_API_URL unset locally.

## Demo walkthrough

Record 20 blankets at a centre, add a shelter needing 12 and allocate 10 to a volunteer. Check that 2 are still required. Pick up the run and mark it delivered. Available stock stays unchanged during pickup and completion. Use Refresh after other coordinators make changes.

React, TypeScript, Vite, Tailwind and Lucide provide the interface. FastAPI exposes GET /api, POST /api/donations, /api/shelters and /api/deliveries and PATCH /api/deliveries/{id}. Local SQLite serializes writes. On Lambda, Mangum and boto3 use one on-demand DynamoDB table. Each operation reads the small demo dataset with consistent scans between inventory version checks. A conditional transaction replaces only affected records. All writers must use the API. Retry conflicts after refreshing. Reuse the same UUID when retrying a POST. The interface keeps it until success or an edit. This design targets small campaigns only.

See [deployment and cleanup](DEPLOY.md).
