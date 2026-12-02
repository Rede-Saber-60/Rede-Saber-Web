"""Ponto de entrada local e de produção; o notebook é independente."""
import os
import uvicorn
from prototipo_cadastro.main import app

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8002"))
    host = "0.0.0.0" if os.getenv("PORT") else "127.0.0.1"
    uvicorn.run(app, host=host, port=port)
