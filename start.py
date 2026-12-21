import threading, webbrowser, urllib.request, time
import uvicorn


def browse():
    for _ in range(90):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1) as r:
                if r.status == 200:
                    webbrowser.open("http://127.0.0.1:8000")
                    return
        except OSError:
            time.sleep(1)


if __name__ == "__main__":
    threading.Thread(target=browse, daemon=True).start()
    uvicorn.run("app:app", host="127.0.0.1", port=8000)
