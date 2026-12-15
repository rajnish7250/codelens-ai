from fastapi import FastAPI, HTTPException

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    """Return an order or raise a 404 error for missing orders."""
    orders = {1: "shipped"}
    if order_id not in orders:
        raise HTTPException(404, "Order not found")
    return {"status": orders[order_id]}
