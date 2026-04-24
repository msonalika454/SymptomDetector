# SymptomsDetector

Console-based symptom → disease **demo**.

## How to run (Windows / PowerShell)

From the project folder:

```powershell
cd "C:\Users\disha\OneDrive\Desktop\SymptomsDetector"

# create venv (first time only)
py -m venv .venv

# activate venv
.\.venv\Scripts\Activate.ps1

# install deps
python -m pip install -r requirements.txt

# run the interactive demo
python .\demo.py
```

## Web app (Flask UI)

This repo also includes a lightweight Flask site with a modern UI (vanilla JS, no build step).

```powershell
cd "C:\Users\disha\OneDrive\Desktop\SymptomsDetector"

.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python .\app.py
```

Then open `http://127.0.0.1:5000` in your browser.

## Notes

- The entrypoint is `demo.py` (interactive terminal menu).
- The web app entrypoint is `app.py`.

