$env:STORAGE='sqlite'
$env:PYTHONPATH="$PSScriptRoot\.deps"
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
