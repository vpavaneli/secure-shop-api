from fastapi import FastAPI
from app.routes.auth import router as auth_router
from app.routes.cart import router as cart_router
from app.routes.categories import router as categories_router
from app.routes.products import router as products_router
from app.routes.users import router as users_router

app = FastAPI(
    title="SecureShop API",
    version="0.1.0",
    description="API de e-commerce construída com segurança desde o início.",
)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(cart_router)


@app.get("/v1/health")
def health_check():
    return {"status": "ok"}