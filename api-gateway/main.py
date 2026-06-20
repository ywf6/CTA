import os
from typing import Optional, Dict, Any

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://product-service:8002")
ORDER_SERVICE_URL = os.getenv("ORDER_SERVICE_URL", "http://order-service:8003")

app = FastAPI(title="API Gateway", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service_routes = {
    "/api/users": USER_SERVICE_URL,
    "/token": USER_SERVICE_URL,
    "/api/products": PRODUCT_SERVICE_URL,
    "/api/orders": ORDER_SERVICE_URL,
}


def get_service_url(path: str) -> Optional[str]:
    for prefix, url in service_routes.items():
        if path.startswith(prefix):
            return url
    return None


@app.middleware("http")
async def proxy_middleware(request: Request, call_next):
    path = request.url.path
    
    if path in ["/health", "/"] or path.startswith("/docs") or path.startswith("/redoc") or path.startswith("/openapi.json"):
        return await call_next(request)
    
    service_url = get_service_url(path)
    
    if not service_url:
        return JSONResponse(
            status_code=404,
            content={"detail": "Service not found"}
        )
    
    try:
        async with httpx.AsyncClient() as client:
            url = f"{service_url}{path}"
            
            headers = dict(request.headers)
            headers.pop("host", None)
            
            response = await client.request(
                method=request.method,
                url=url,
                headers=headers,
                content=await request.body(),
                params=request.query_params,
                timeout=30.0
            )
            
            return JSONResponse(
                status_code=response.status_code,
                content=response.json(),
                headers=dict(response.headers)
            )
    except httpx.HTTPError as e:
        return JSONResponse(
            status_code=503,
            content={"detail": f"Service unavailable: {str(e)}"}
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"detail": f"Internal server error: {str(e)}"}
        )


@app.get("/health")
def health_check():
    return {"status": "healthy", "services": {
        "user-service": "up",
        "product-service": "up",
        "order-service": "up"
    }}


@app.get("/")
def root():
    return {
        "message": "API Gateway for Cloud Native E-Commerce Platform",
        "version": "1.0.0",
        "services": {
            "users": "/api/users",
            "products": "/api/products",
            "orders": "/api/orders",
            "login": "/token"
        },
        "docs": "/docs"
    }


def fetch_service_openapi(service_url: str) -> Optional[Dict[str, Any]]:
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(f"{service_url}/openapi.json")
            if response.status_code == 200:
                return response.json()
    except Exception:
        pass
    return None


def custom_openapi() -> Dict[str, Any]:
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
    )
    
    service_configs = [
        ("/api/users", USER_SERVICE_URL, "User Service"),
        ("/token", USER_SERVICE_URL, "User Service"),
        ("/api/products", PRODUCT_SERVICE_URL, "Product Service"),
        ("/api/orders", ORDER_SERVICE_URL, "Order Service"),
    ]
    
    seen_paths = set()
    for path_prefix, service_url, service_name in service_configs:
        service_openapi = fetch_service_openapi(service_url)
        if not service_openapi:
            continue
            
        if "paths" in service_openapi:
            for path, methods in service_openapi["paths"].items():
                if path in seen_paths:
                    continue
                seen_paths.add(path)
                
                openapi_schema["paths"][path] = methods
                
                for method, config in methods.items():
                    if "tags" in config:
                        config["tags"] = [service_name]
                    else:
                        config["tags"] = [service_name]
    
    app.openapi_schema = openapi_schema
    return openapi_schema


app.openapi = custom_openapi


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
