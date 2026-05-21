import os
import sys
import argparse
from dotenv import load_dotenv
from colorama import Fore, Style

from bot.client import BinanceFuturesClient
from bot.orders import place_order
from bot.logging_config import logger
import bot.validators as val

# Load environment variables
load_dotenv()

def print_banner():
    """Prints a beautiful CLI banner."""
    print(f"{Fore.CYAN}{Style.BRIGHT}" + "="*50)
    print(f"{Fore.CYAN}{Style.BRIGHT}    Binance Futures USDT-M Trading Bot CLI")
    print(f"{Fore.CYAN}{Style.BRIGHT}" + "="*50)

def print_order_receipt(order_summary: dict):
    """Prints a structured summary of the order placement."""
    req = order_summary["request"]
    resp = order_summary["response"]
    
    print("\n" + f"{Fore.GREEN}{Style.BRIGHT}" + "="*50)
    print(f"{Fore.GREEN}{Style.BRIGHT}             ORDER PLACED SUCCESSFULLY")
    print(f"{Fore.GREEN}{Style.BRIGHT}" + "="*50)
    print(f"{Fore.WHITE}{Style.BRIGHT}Request Summary:")
    print(f"  • Symbol:      {req['symbol']}")
    print(f"  • Side:        {req['side']}")
    print(f"  • Type:        {req['type']}")
    print(f"  • Quantity:    {req['quantity']}")
    if "price" in req:
        print(f"  • Price:       {req['price']}")
    if "stopPrice" in req:
        print(f"  • Stop Price:  {req['stopPrice']}")
        
    print(f"\n{Fore.WHITE}{Style.BRIGHT}Response Details:")
    print(f"  • Order ID:    {resp['orderId']}")
    print(f"  • Status:      {resp['status']}")
    print(f"  • Executed Qty:{resp['executedQty']}")
    print(f"  • Avg Price:   {resp['avgPrice']}")
    print(f"{Fore.GREEN}" + "="*50 + "\n")

def run_interactive_cli() -> dict:
    """Runs a step-by-step interactive CLI mode with parameter validation."""
    print_banner()
    print(f"{Fore.YELLOW}Entering Interactive Mode. Follow the prompts below.\n")
    
    # 1. Symbol
    while True:
        try:
            val_input = input(f"{Fore.WHITE}Enter Symbol (e.g. BTCUSDT) [BTCUSDT]: ").strip()
            if not val_input:
                val_input = "BTCUSDT"
            symbol = val.validate_symbol(val_input)
            break
        except ValueError as e:
            print(f"{Fore.RED}❌ Input Error: {e}\n")
            
    # 2. Side
    while True:
        try:
            val_input = input(f"{Fore.WHITE}Enter Side (BUY/SELL): ").strip()
            side = val.validate_side(val_input)
            break
        except ValueError as e:
            print(f"{Fore.RED}❌ Input Error: {e}\n")

    # 3. Type
    while True:
        try:
            val_input = input(f"{Fore.WHITE}Enter Order Type (MARKET/LIMIT/STOP_LIMIT): ").strip()
            order_type = val.validate_order_type(val_input)
            break
        except ValueError as e:
            print(f"{Fore.RED}❌ Input Error: {e}\n")

    # 4. Quantity
    while True:
        try:
            val_input = input(f"{Fore.WHITE}Enter Quantity: ").strip()
            quantity = val.validate_quantity(val_input)
            break
        except ValueError as e:
            print(f"{Fore.RED}❌ Input Error: {e}\n")

    # 5. Price (if LIMIT or STOP_LIMIT)
    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        while True:
            try:
                val_input = input(f"{Fore.WHITE}Enter Price: ").strip()
                price = val.validate_price(val_input, "Price")
                break
            except ValueError as e:
                print(f"{Fore.RED}❌ Input Error: {e}\n")

    # 6. Stop Price (if STOP_LIMIT)
    stop_price = None
    if order_type == "STOP_LIMIT":
        while True:
            try:
                val_input = input(f"{Fore.WHITE}Enter Stop Price: ").strip()
                stop_price = val.validate_price(val_input, "Stop Price")
                break
            except ValueError as e:
                print(f"{Fore.RED}❌ Input Error: {e}\n")

    # 7. Confirmation Screen
    print("\n" + f"{Fore.CYAN}" + "-"*40)
    print(f"{Fore.CYAN}{Style.BRIGHT}Confirm Order Details:")
    print(f"  Symbol:     {symbol}")
    print(f"  Side:       {side}")
    print(f"  Type:       {order_type}")
    print(f"  Quantity:   {quantity}")
    if price is not None:
        print(f"  Price:      {price}")
    if stop_price is not None:
        print(f"  Stop Price: {stop_price}")
    print(f"{Fore.CYAN}" + "-"*40)
    
    confirm = input(f"{Fore.YELLOW}{Style.BRIGHT}Place this order? (y/n) [y]: ").strip().lower()
    if confirm and confirm not in ("y", "yes"):
        print(f"\n{Fore.RED}Order Cancelled by user.")
        sys.exit(0)
        
    return {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price
    }

def main():
    parser = argparse.ArgumentParser(
        description="Place Market and Limit orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", type=str, help="Trading symbol (e.g. BTCUSDT)")
    parser.add_argument("--side", type=str, choices=["BUY", "SELL", "buy", "sell"], help="Order side (BUY/SELL)")
    parser.add_argument("--type", type=str, choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"], help="Order type")
    parser.add_argument("--quantity", type=float, help="Order quantity")
    parser.add_argument("--price", type=float, help="Price (required for LIMIT & STOP_LIMIT)")
    parser.add_argument("--stop-price", type=float, help="Stop price (required for STOP_LIMIT)")
    parser.add_argument("--interactive", action="store_true", help="Force step-by-step interactive CLI mode")

    args = parser.parse_args()

    # Determine if we run in interactive mode
    # Run interactive if --interactive flag is passed, or if no arguments are provided at all
    has_args = any(getattr(args, arg) is not None for arg in ["symbol", "side", "type", "quantity", "price", "stop_price"])
    is_interactive = args.interactive or not has_args

    # Initialize Client wrapper
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    except Exception as e:
        logger.error(f"Failed to initialize Binance Client: {e}")
        print(f"\n{Fore.RED}❌ Initialization Error: {e}")
        sys.exit(1)

    if is_interactive:
        order_inputs = run_interactive_cli()
    else:
        # Standard argument parsed mode
        # Make sure that we validate these arguments are not None for required items
        missing = []
        if not args.symbol: missing.append("--symbol")
        if not args.side: missing.append("--side")
        if not args.type: missing.append("--type")
        if args.quantity is None: missing.append("--quantity")
        
        if missing:
            parser.print_usage()
            print(f"\n{Fore.RED}❌ Missing required arguments: {', '.join(missing)}")
            print(f"{Fore.YELLOW}Tip: Run without arguments to enter step-by-step Interactive Mode.")
            sys.exit(1)
            
        order_inputs = {
            "symbol": args.symbol,
            "side": args.side,
            "type": args.type,
            "quantity": args.quantity,
            "price": args.price,
            "stop_price": args.stop_price
        }

    # Execute Order
    try:
        receipt = place_order(
            client=client,
            symbol=order_inputs["symbol"],
            side=order_inputs["side"],
            order_type=order_inputs["type"],
            quantity=order_inputs["quantity"],
            price=order_inputs["price"],
            stop_price=order_inputs["stop_price"]
        )
        print_order_receipt(receipt)
        
    except ValueError as val_err:
        print(f"\n{Fore.RED}❌ Validation Error: {val_err}")
        sys.exit(1)
    except ConnectionError as conn_err:
        print(f"\n{Fore.RED}❌ Connection Error: {conn_err}")
        print(f"{Fore.YELLOW}Check your internet connection and verify that Binance Testnet is reachable.")
        sys.exit(1)
    except Exception as err:
        print(f"\n{Fore.RED}❌ Execution Failed: {err}")
        print(f"{Fore.YELLOW}Check the details in 'trading_bot.log' for more information.")
        sys.exit(1)

if __name__ == "__main__":
    main()
