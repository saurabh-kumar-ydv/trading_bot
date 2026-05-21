import hmac
import hashlib
import time
import requests
import urllib.parse
from bot.logging_config import logger

class BinanceFuturesClient:
    """Client wrapper for Binance Futures Testnet (USDT-M)."""
    
    BASE_URL = "https://testnet.binancefuture.com"

    def __init__(self, api_key: str = None, api_secret: str = None):
        self.api_key = api_key
        self.api_secret = api_secret
        
        # Determine if running in mock mode
        self.is_mock = not (self.api_key and self.api_secret) or self.api_key.upper() == "MOCK" or self.api_secret.upper() == "MOCK"
        
        self.session = requests.Session()
        if not self.is_mock:
            self.session.headers.update({
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded"
            })
            # Time offset for server synchronization
            self.time_offset = 0
            try:
                self.sync_timestamp()
            except Exception as e:
                logger.warning(f"Could not synchronize system time with Binance: {e}. Defaulting to local clock.")
        else:
            logger.info("Initializing client in MOCK MODE (no valid API keys provided). No real orders will be placed.")

    def sync_timestamp(self):
        """Fetches server time from Binance and calculates local clock offset."""
        url = f"{self.BASE_URL}/fapi/v1/time"
        logger.debug(f"Syncing time: GET {url}")
        
        local_before = int(time.time() * 1000)
        response = self.session.get(url, timeout=10)
        local_after = int(time.time() * 1000)
        
        # Round trip time estimation
        rtt = (local_after - local_before) // 2
        
        response.raise_for_status()
        server_time = response.json()["serverTime"]
        
        # Offset: server_time - local_time (approximating local_time as local_before + rtt)
        self.time_offset = server_time - (local_before + rtt)
        logger.debug(f"Time offset calculated: {self.time_offset} ms (RTT: {rtt} ms)")

    def get_server_timestamp(self) -> int:
        """Returns synchronized server timestamp in milliseconds."""
        if self.is_mock:
            return int(time.time() * 1000)
        return int(time.time() * 1000) + self.time_offset

    def _generate_signature(self, query_string: str) -> str:
        """Generates HMAC-SHA256 signature for a query string."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _send_request(self, method: str, endpoint: str, params: dict, signed: bool = True) -> dict:
        """Sends signed or unsigned requests to the Binance API."""
        url = f"{self.BASE_URL}{endpoint}"
        
        # Prepare parameters copy
        req_params = params.copy()
        
        if signed:
            # Set synchronized timestamp
            req_params["timestamp"] = self.get_server_timestamp()
            # Set standard recvWindow (5000ms is Binance's default but good to specify)
            req_params["recvWindow"] = 5000
            
            # Construct query string
            query_string = urllib.parse.urlencode(req_params)
            # Generate signature
            req_params["signature"] = self._generate_signature(query_string)

        logger.debug(f"Request: {method} {url} with params {req_params}")
        
        try:
            if method == "POST":
                # For Binance POST requests, parameters can be passed in query string or URL-encoded body
                response = self.session.post(url, data=req_params, timeout=15)
            else:
                response = self.session.get(url, params=req_params, timeout=15)
                
            # Log response details to file
            logger.debug(f"Response Status: {response.status_code}")
            logger.debug(f"Response Body: {response.text}")
            
            # Try parsing JSON
            try:
                resp_json = response.json()
            except ValueError:
                logger.error(f"Failed to parse JSON response: {response.text}")
                response.raise_for_status()
                raise ValueError("Response was not valid JSON")

            # Check if API returned an error code
            if response.status_code != 200:
                error_msg = resp_json.get("msg", "Unknown API error")
                error_code = resp_json.get("code", "No code")
                raise Exception(f"Binance API Error {error_code}: {error_msg}")
                
            return resp_json

        except requests.RequestException as e:
            logger.error(f"Network error during API request: {e}")
            raise ConnectionError(f"Network communication failed: {e}")

    def place_order(self, order_params: dict) -> dict:
        """Sends placing order request to Binance Futures or simulates if in Mock mode."""
        if self.is_mock:
            # Simulate placing order
            logger.info("PLACING ORDER (MOCKED)...")
            simulated_order_id = int(time.time() * 1000)
            avg_price = order_params.get("price", 100.0) if order_params.get("type") != "MARKET" else 99.5
            
            simulated_response = {
                "orderId": simulated_order_id,
                "symbol": order_params["symbol"],
                "status": "FILLED" if order_params["type"] == "MARKET" else "NEW",
                "clientOrderId": f"mock_{simulated_order_id}",
                "price": str(order_params.get("price", 0.0)),
                "avgPrice": str(avg_price),
                "origQty": str(order_params["quantity"]),
                "executedQty": str(order_params["quantity"]) if order_params["type"] == "MARKET" else "0.0",
                "cumQty": str(order_params["quantity"]) if order_params["type"] == "MARKET" else "0.0",
                "cumQuote": "0.0",
                "timeInForce": order_params.get("timeInForce", "GTC"),
                "type": order_params["type"],
                "side": order_params["side"],
                "stopPrice": str(order_params.get("stopPrice", 0.0))
            }
            logger.debug(f"Mock Response generated: {simulated_response}")
            return simulated_response
            
        # Real Binance Testnet Order Placement
        # Endpoint: POST /fapi/v1/order
        # Map parameters from validator structure to Binance API parameters
        # Binance expects quantity under 'quantity', side under 'side', symbol under 'symbol'
        # LIMIT and STOP_LIMIT orders require price and timeInForce
        api_params = {
            "symbol": order_params["symbol"],
            "side": order_params["side"],
            "type": order_params["type"],
            "quantity": order_params["quantity"],
        }
        
        # LIMIT and STOP_LIMIT require price
        if order_params["type"] in ("LIMIT", "STOP_LIMIT"):
            api_params["price"] = order_params["price"]
            api_params["timeInForce"] = "GTC" # Good 'Til Cancelled is standard
            
        # STOP_LIMIT requires stopPrice
        if order_params["type"] == "STOP_LIMIT":
            api_params["stopPrice"] = order_params["stopPrice"]
            
        return self._send_request("POST", "/fapi/v1/order", api_params, signed=True)
