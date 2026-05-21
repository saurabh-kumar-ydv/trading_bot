from bot.client import BinanceFuturesClient
from bot.validators import validate_order_params
from bot.logging_config import logger

def place_order(client: BinanceFuturesClient, symbol: str, side: str, order_type: str, quantity, price=None, stop_price=None) -> dict:
    """
    Validates parameters, logs the request, places the order via client,
    and returns a clean, structured summary of request and response.
    """
    # 1. Validate inputs
    try:
        validated_params = validate_order_params(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price
        )
    except ValueError as val_err:
        logger.error(f"Validation error: {val_err}")
        raise
        
    # 2. Log request summary
    req_summary = f"{validated_params['side']} {validated_params['type']} {validated_params['quantity']} {validated_params['symbol']}"
    if "price" in validated_params:
        req_summary += f" @ {validated_params['price']}"
    if "stopPrice" in validated_params:
        req_summary += f" (Stop: {validated_params['stopPrice']})"
        
    logger.info(f"⚡ [Order Request] Placing {req_summary}...")

    # 3. Place order via client
    try:
        response = client.place_order(validated_params)
    except Exception as api_err:
        logger.error(f"API/Network error placing order: {api_err}", exc_info=True)
        raise
        
    # 4. Extract fields from response
    order_id = response.get("orderId")
    status = response.get("status")
    executed_qty = response.get("executedQty", "0.0")
    
    # avgPrice is computed in some cases or comes in response fields
    avg_price = response.get("avgPrice")
    # Some endpoints return price if avgPrice is not directly present/calculated
    if (not avg_price or float(avg_price) == 0.0) and response.get("price"):
        avg_price = response.get("price")
        
    logger.info(f"✅ [Order Response] Success! ID: {order_id} | Status: {status} | Executed Qty: {executed_qty} | Avg Price: {avg_price}")

    return {
        "success": True,
        "request": validated_params,
        "response": {
            "orderId": order_id,
            "status": status,
            "executedQty": executed_qty,
            "avgPrice": avg_price
        },
        "raw_response": response
    }
