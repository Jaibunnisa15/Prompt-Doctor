import subprocess
import time
import urllib.request
import sys

def probe():
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "Fine-Grained-Emotion-Detection/app.py", "--server.headless", "true", "--server.port", "8502"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    time.sleep(5)
    try:
        response = urllib.request.urlopen("http://localhost:8502", timeout=5)
        print("Server status code:", response.status)
        assert response.status == 200, "Expected status code 200"
        print("Streamlit app successfully responded!")
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    probe()
