import re

def validate_symbol(symbol: str) -> str:
    """Validates and normalizes the trading pair symbol (e.g. BTCUSDT)."""
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string.")
    
    cleaned = symbol.strip().upper()
    # Simple regex for typical futures symbols (alphanumeric, 3-12 chars)
    if not re.match(r"^[A-Z0-9]{3,12}$", cleaned):
        raise ValueError(f"Invalid symbol format: '{symbol}'. Must be alphanumeric and 3-12 characters long (e.g., BTCUSDT).")
    
    return cleaned

def validate_side(side: str) -> str:
    """Validates and normalizes the order side (BUY or SELL)."""
    if not side or not isinstance(side, str):
        raise ValueError("Side must be a non-empty string.")
    
    cleaned = side.strip().upper()
    if cleaned not in ("BUY", "SELL"):
        raise ValueError(f"Invalid order side: '{side}'. Must be either 'BUY' or 'SELL'.")
    
    return cleaned

def validate_order_type(order_type: str) -> str:
    """Validates and normalizes the order type (MARKET, LIMIT, or STOP_LIMIT)."""
    if not order_type or not isinstance(order_type, str):
        raise ValueError("Order type must be a non-empty string.")
    
    cleaned = order_type.strip().upper()
    valid_types = ("MARKET", "LIMIT", "STOP_LIMIT")
    if cleaned not in valid_types:
        raise ValueError(f"Invalid order type: '{order_type}'. Must be one of: {', '.join(valid_types)}")
    
    return cleaned

def validate_quantity(quantity) -> float:
    """Validates that quantity is a float and greater than zero."""
    try:
        qty_float = float(quantity)
    except (ValueError, TypeError):
        raise ValueError(f"Quantity must be a valid number, got '{quantity}'.")
    
    if qty_float <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty_float}.")
    
    return qty_float

def validate_price(price, field_name="Price") -> float:
    """Validates that price is a float and greater than zero."""
    try:
        price_float = float(price)
    except (ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number, got '{price}'.")
    
    if price_float <= 0:
        raise ValueError(f"{field_name} must be greater than zero, got {price_float}.")
    
    return price_float

def validate_order_params(symbol: str, side: str, order_type: str, quantity, price=None, stop_price=None) -> dict:
    """
    Validates all parameters for order placement.
    Returns normalized dictionary of parameters.
    """
    norm_symbol = validate_symbol(symbol)
    norm_side = validate_side(side)
    norm_type = validate_order_type(order_type)
    norm_qty = validate_quantity(quantity)
    
    validated = {
        "symbol": norm_symbol,
        "side": norm_side,
        "type": norm_type,
        "quantity": norm_qty,
    }
    
    if norm_type in ("LIMIT", "STOP_LIMIT"):
        if price is None:
            raise ValueError(f"Price is required for {norm_type} orders.")
        validated["price"] = validate_price(price, "Price")
        
    if norm_type == "STOP_LIMIT":
        if stop_price is None:
            raise ValueError("Stop Price is required for STOP_LIMIT orders.")
        validated["stopPrice"] = validate_price(stop_price, "Stop Price")
        
    return validated
