"""Optional Flask server. Inference is entirely local in the browser."""
from pathlib import Path
from flask import Flask, send_from_directory
ROOT=Path(__file__).parent/'site'
app=Flask(__name__,static_folder=str(ROOT/'assets'),static_url_path='/assets')
@app.get('/')
def index():return send_from_directory(ROOT,'index.html')
if __name__=='__main__':app.run(host='127.0.0.1',port=8000,debug=False)
