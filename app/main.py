from fastapi import FastAPI

app = FastAPI(
    title="SecureShop API",
    version="0.1.0",
    description="API de e-commerce construída com segurança desde o início.",
)


@app.get("/v1/health")
def health_check():
    return {"status": "ok"}