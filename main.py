import uvicorn
from config import CONFIG
from server import build_app

app = build_app()

if __name__ == "__main__":
    uvicorn.run(
        app,
        host=CONFIG["server"]["host"],
        port=CONFIG["server"]["port"],
    )
