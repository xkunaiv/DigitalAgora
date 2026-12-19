# Digital Agora

A one-document AI study helper built with Flask and the Google Gen AI SDK.

## Features
- Upload one PDF and receive a short summary plus five key points.
- Ask questions and follow-ups using a Gemini chat that retains the PDF context.
- Generate five multiple-choice questions using Pydantic structured output; reveal each answer individually.

## Requirements
- Python 3.10+
- A Google Gemini API key
- Packages listed in `requirements.txt`

## Run locally
1. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
2. Set your API key in the terminal. Do not put the key in source code or commit it:
   - macOS/Linux: `export GOOGLE_API_KEY="your-key"`
   - Windows PowerShell: `$env:GOOGLE_API_KEY="your-key"`
3. Start the server:
   ```bash
   python app.py
   ```
4. Open the local address printed by Flask (normally http://127.0.0.1:5000).

## Run in Google Colab
1. Upload/extract this project folder in Colab, or upload the ZIP and extract it.
2. Add a Colab Secret named `GOOGLE_API_KEY` containing your API key. Enable notebook access to the secret.
3. In a notebook cell, run:
   ```python
   from google.colab import userdata
   import os
   os.environ["GOOGLE_API_KEY"] = userdata.get("GOOGLE_API_KEY")

   %cd /content/DigitalAgora
   !pip install -r requirements.txt

   import subprocess
   server = subprocess.Popen(["python", "app.py"])
   from google.colab.output import eval_js
   print(eval_js("google.colab.kernel.proxyPort(5000)"))
   ```
4. Open the URL printed by the final line.

## Notes
- The app is intentionally a simple single-user demonstration. The current chat and uploaded document are held in global process state.
- Uploaded PDFs are saved as `uploads/document.pdf`.
- Use a short PDF (about 20 pages or fewer), as recommended in the assignment.
- The app expects the model name `gemini-3.5-flash-lite`, as specified in the course project instructions.
- Never upload your API key to GitHub or include it in this project.
