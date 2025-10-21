# Financial Dashboard Backend

A production-ready Flask backend that fetches DeFi balances from Zapper.fi API, specifically tracking Beefy Finance vault positions.

## Features

- Fetches wallet balances from Zapper.fi API
- Parses and aggregates Beefy Finance vault balances
- RESTful API endpoint for easy integration
- Comprehensive error handling
- Production-ready logging
- Environment-based configuration
- Health check endpoint

## Prerequisites

- Python 3.8 or higher
- Zapper.fi API key (get one at https://zapper.xyz/api)
- pip (Python package manager)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd financial-dashboard-attempt1
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
```

5. Edit `.env` file and add your credentials:
```env
ZAPPER_API_KEY=your_actual_api_key_here
DEFAULT_WALLET_ADDRESS=0xYourWalletAddressHere
```

## Configuration

### Environment Variables

- `ZAPPER_API_KEY` (required): Your Zapper.fi API key
- `DEFAULT_WALLET_ADDRESS` (optional): Default Ethereum wallet address to query
- `FLASK_ENV` (optional): Set to `development` for debug mode, `production` for production
- `PORT` (optional): Port to run the server on (default: 5000)

## Usage

### Running the Server

**Development mode:**
```bash
python app.py
```

**Production mode (using Gunicorn):**
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

The server will start on `http://localhost:5000`

### API Endpoints

#### 1. Get Beefy Balance

**Endpoint:** `GET /api/defi-balance`

**Query Parameters:**
- `wallet_address` (optional): Ethereum wallet address to query. If not provided, uses `DEFAULT_WALLET_ADDRESS` from environment variables.

**Example Request:**
```bash
curl "http://localhost:5000/api/defi-balance?wallet_address=0x1234567890123456789012345678901234567890"
```

**Success Response:**
```json
{
  "success": true,
  "wallet_address": "0x1234567890123456789012345678901234567890",
  "beefy_balance_usd": 1234.56,
  "message": "Balance retrieved successfully"
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Error message describing what went wrong"
}
```

#### 2. Health Check

**Endpoint:** `GET /health`

**Example Request:**
```bash
curl "http://localhost:5000/health"
```

**Response:**
```json
{
  "status": "healthy",
  "service": "financial-dashboard-backend",
  "api_key_configured": true
}
```

#### 3. API Documentation

**Endpoint:** `GET /`

Returns API documentation and usage examples.

## Error Handling

The application handles various error scenarios:

- **Invalid API key:** Returns 500 error with message about missing/invalid API key
- **Invalid wallet address:** Returns 500 error with validation message
- **No Beefy positions:** Returns success with balance of 0 and appropriate message
- **Network errors:** Returns 500 error with timeout/connection details
- **API rate limits:** Returns 500 error with HTTP status details

## Project Structure

```
financial-dashboard-attempt1/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variable template
├── .env                  # Your actual environment variables (not in git)
└── README.md            # This file
```

## Security Considerations

- Never commit `.env` file to version control
- Keep your Zapper API key secure
- Use environment variables for all sensitive data
- In production, use HTTPS and proper authentication
- Consider rate limiting for production deployments

## Development

### Adding New Features

The codebase is structured for easy extension:

- `fetch_zapper_app_balances()`: Handles API communication
- `parse_beefy_balance()`: Parses response data
- Add new routes in the main app section

### Logging

The application uses Python's built-in logging module. Logs include:
- API request attempts
- Response status codes
- Balance calculations
- Error details

## Production Deployment

For production deployment:

1. Set `FLASK_ENV=production` in your `.env` file
2. Use a production WSGI server like Gunicorn
3. Set up reverse proxy (nginx/Apache)
4. Enable HTTPS
5. Configure proper firewall rules
6. Set up monitoring and alerting
7. Consider using Docker for containerization

**Example Docker command (if using Docker):**
```bash
docker build -t financial-dashboard .
docker run -p 5000:5000 --env-file .env financial-dashboard
```

## Troubleshooting

**Issue: "Zapper API key not configured"**
- Solution: Make sure `.env` file exists and contains `ZAPPER_API_KEY`

**Issue: "No wallet address provided"**
- Solution: Either set `DEFAULT_WALLET_ADDRESS` in `.env` or pass `wallet_address` parameter

**Issue: API returns 0 balance but wallet has Beefy positions**
- Solution: Check Zapper API response format - it may have changed. Enable debug logging and inspect the raw response.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

MIT License - feel free to use this code for your projects.

## Support

For issues or questions:
- Check the troubleshooting section
- Review server logs for detailed error messages
- Ensure your Zapper API key is valid and has appropriate permissions

## Acknowledgments

- Built with Flask
- Powered by Zapper.fi API
- Designed for Beefy Finance vault tracking
