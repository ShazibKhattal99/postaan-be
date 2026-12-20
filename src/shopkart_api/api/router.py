from fastapi import APIRouter

from shopkart_api.api.routes.health import router as health_router
from shopkart_api.api.routes import account, admin, auth, cart, catalog, notifications, orders, reviews, support

api_router = APIRouter()
api_router.include_router(health_router, tags=["system"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(account.router, tags=["account"])
api_router.include_router(catalog.router, tags=["catalog"])
api_router.include_router(cart.router, tags=["cart"])
api_router.include_router(orders.router, tags=["orders"])
api_router.include_router(reviews.router, tags=["reviews"])
api_router.include_router(notifications.router, tags=["notifications"])
api_router.include_router(support.router, tags=["support"])
api_router.include_router(admin.router, tags=["admin"])
