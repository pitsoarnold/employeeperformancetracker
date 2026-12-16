import os

import uvicorn
from app.main import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8101"))
    uvicorn.run(app, host="127.0.0.1", port=port)