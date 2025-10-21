"""
Financial Dashboard Backend - Beefy Vault Balance Fetcher
A production-ready Flask application that fetches DeFi balances from Zapper.fi API
"""

import os
import logging
from typing import Dict, Any, Optional
from flask import Flask, jsonify, request
from dotenv import load_dotenv
import requests

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Configuration
ZAPPER_API_KEY = os.getenv('ZAPPER_API_KEY')
ZAPPER_API_BASE_URL = 'https://api.zapper.xyz/v2'
DEFAULT_WALLET_ADDRESS = os.getenv('DEFAULT_WALLET_ADDRESS')


class ZapperAPIError(Exception):
    """Custom exception for Zapper API errors"""
    pass


def validate_wallet_address(address: str) -> bool:
    """
    Validate Ethereum wallet address format

    Args:
        address: Ethereum wallet address to validate

    Returns:
        bool: True if valid, False otherwise
    """
    if not address:
        return False
    # Basic validation: starts with 0x and is 42 characters long
    return address.startswith('0x') and len(address) == 42


def fetch_zapper_app_balances(wallet_address: str) -> Dict[str, Any]:
    """
    Fetch app balances from Zapper.fi API

    Args:
        wallet_address: Ethereum wallet address to query

    Returns:
        Dict containing the API response

    Raises:
        ZapperAPIError: If API request fails or returns error
    """
    if not ZAPPER_API_KEY:
        raise ZapperAPIError("Zapper API key not configured. Please set ZAPPER_API_KEY in .env file")

    if not validate_wallet_address(wallet_address):
        raise ZapperAPIError(f"Invalid wallet address format: {wallet_address}")

    url = f"{ZAPPER_API_BASE_URL}/apps/tokens/balances"

    headers = {
        'Authorization': f'Basic {ZAPPER_API_KEY}',
        'accept': 'application/json'
    }

    params = {
        'addresses[]': wallet_address
    }

    try:
        logger.info(f"Fetching Zapper balances for wallet: {wallet_address}")
        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=30  # 30 second timeout
        )

        # Log response status
        logger.info(f"Zapper API response status: {response.status_code}")

        # Raise exception for bad status codes
        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout:
        logger.error("Zapper API request timed out")
        raise ZapperAPIError("Request to Zapper API timed out")
    except requests.exceptions.ConnectionError:
        logger.error("Failed to connect to Zapper API")
        raise ZapperAPIError("Failed to connect to Zapper API")
    except requests.exceptions.HTTPError as e:
        logger.error(f"Zapper API returned HTTP error: {e}")
        raise ZapperAPIError(f"Zapper API error: {response.status_code} - {response.text}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Request to Zapper API failed: {e}")
        raise ZapperAPIError(f"Failed to fetch data from Zapper API: {str(e)}")


def parse_beefy_balance(api_response: Dict[str, Any]) -> float:
    """
    Parse Zapper API response to extract total USD balance in Beefy vaults

    Args:
        api_response: Raw API response from Zapper

    Returns:
        float: Total USD balance in Beefy vaults

    Raises:
        ZapperAPIError: If response format is unexpected
    """
    try:
        total_beefy_balance = 0.0
        beefy_positions_found = 0

        # Navigate through the response structure
        # Zapper API structure: response is a dict with wallet addresses as keys
        if not isinstance(api_response, dict):
            raise ZapperAPIError("Unexpected API response format: expected dictionary")

        # Iterate through wallet addresses in response
        for wallet_address, wallet_data in api_response.items():
            if not isinstance(wallet_data, dict):
                continue

            # Look for apps/protocols data
            apps = wallet_data.get('apps', [])
            if not isinstance(apps, list):
                apps = []

            # Find Beefy app
            for app in apps:
                if not isinstance(app, dict):
                    continue

                app_id = app.get('appId', '').lower()
                app_name = app.get('appName', '').lower()

                # Check if this is a Beefy app (case-insensitive)
                if 'beefy' in app_id or 'beefy' in app_name:
                    logger.info(f"Found Beefy app: {app.get('appName', 'Unknown')}")

                    # Extract balance from different possible locations
                    # Method 1: Direct balanceUSD field
                    if 'balanceUSD' in app:
                        balance = float(app['balanceUSD'])
                        total_beefy_balance += balance
                        beefy_positions_found += 1
                        logger.info(f"Added balance from balanceUSD: ${balance:.2f}")

                    # Method 2: Sum up products
                    products = app.get('products', [])
                    for product in products:
                        if not isinstance(product, dict):
                            continue

                        product_balance = product.get('balanceUSD', 0)
                        if product_balance:
                            total_beefy_balance += float(product_balance)
                            beefy_positions_found += 1
                            logger.info(f"Added balance from product: ${float(product_balance):.2f}")

                        # Method 3: Check tokens within products
                        tokens = product.get('tokens', [])
                        for token in tokens:
                            if not isinstance(token, dict):
                                continue
                            token_balance = token.get('balanceUSD', 0)
                            if token_balance:
                                total_beefy_balance += float(token_balance)
                                logger.info(f"Added balance from token: ${float(token_balance):.2f}")

        if beefy_positions_found == 0:
            logger.info("No Beefy positions found for this wallet")
        else:
            logger.info(f"Total Beefy balance: ${total_beefy_balance:.2f} from {beefy_positions_found} positions")

        return round(total_beefy_balance, 2)

    except (KeyError, ValueError, TypeError) as e:
        logger.error(f"Error parsing Beefy balance: {e}")
        raise ZapperAPIError(f"Failed to parse Beefy balance from API response: {str(e)}")


@app.route('/api/defi-balance', methods=['GET'])
def get_defi_balance():
    """
    Flask route to fetch and return Beefy vault balance

    Query Parameters:
        wallet_address (optional): Ethereum wallet address to query

    Returns:
        JSON response with balance information
    """
    try:
        # Get wallet address from query parameter or use default
        wallet_address = request.args.get('wallet_address', DEFAULT_WALLET_ADDRESS)

        if not wallet_address:
            return jsonify({
                'success': False,
                'error': 'No wallet address provided. Set DEFAULT_WALLET_ADDRESS in .env or pass wallet_address parameter'
            }), 400

        # Fetch data from Zapper API
        logger.info(f"Processing request for wallet: {wallet_address}")
        api_response = fetch_zapper_app_balances(wallet_address)

        # Parse Beefy balance
        beefy_balance = parse_beefy_balance(api_response)

        # Return successful response
        return jsonify({
            'success': True,
            'wallet_address': wallet_address,
            'beefy_balance_usd': beefy_balance,
            'message': 'No Beefy positions found' if beefy_balance == 0 else 'Balance retrieved successfully'
        }), 200

    except ZapperAPIError as e:
        logger.error(f"Zapper API error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'An unexpected error occurred. Please check server logs.'
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'financial-dashboard-backend',
        'api_key_configured': bool(ZAPPER_API_KEY)
    }), 200


@app.route('/', methods=['GET'])
def index():
    """Root endpoint with API documentation"""
    return jsonify({
        'service': 'Financial Dashboard Backend',
        'version': '1.0.0',
        'endpoints': {
            '/': 'API documentation (this page)',
            '/health': 'Health check endpoint',
            '/api/defi-balance': 'Get Beefy vault balance for a wallet'
        },
        'usage': {
            'endpoint': '/api/defi-balance',
            'method': 'GET',
            'parameters': {
                'wallet_address': 'Ethereum wallet address (optional if DEFAULT_WALLET_ADDRESS is set)'
            },
            'example': '/api/defi-balance?wallet_address=0x1234567890123456789012345678901234567890'
        }
    }), 200


if __name__ == '__main__':
    # Verify configuration on startup
    if not ZAPPER_API_KEY:
        logger.warning("ZAPPER_API_KEY not set in environment variables!")
    if not DEFAULT_WALLET_ADDRESS:
        logger.warning("DEFAULT_WALLET_ADDRESS not set in environment variables")

    # Run the Flask app
    # In production, use a proper WSGI server like gunicorn
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', 5000)),
        debug=os.getenv('FLASK_ENV') == 'development'
    )
