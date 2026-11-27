"""Inicia apenas o sistema web. O notebook é independente."""
import uvicorn

if __name__ == "__main__":
    print("Rede Saber 60+ v0.7: http://127.0.0.1:8002")
    uvicorn.run("prototipo_cadastro.main:app", host="127.0.0.1", port=8002)
