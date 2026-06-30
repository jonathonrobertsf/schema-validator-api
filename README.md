# Schema.org Validator API

A FastAPI-based service that validates SEO schema against schema.org documentation. This API can be used to ensure your structured data is correctly formatted and follows schema.org best practices.

## Features

- Validates schema.org JSON-LD data
- Supports **all 1,466 schema.org types** (loaded from official schema.org data)
- Detailed validation for 24 common types with required/recommended/optional field checks
- Basic validation for all other types using schema.org property definitions
- Supports **multiple @type values** (e.g., `["@type": ["Organization", "LocalBusiness"]]`)
- Supports **@graph structures** with multiple schema objects
- Provides detailed error, warning, and info messages
- RESTful API with automatic OpenAPI documentation
- Deployed on Vercel as serverless functions

## Supported Schema Types

The API supports **all 1,466 schema.org types**. Detailed validation (with required/recommended/optional fields) is available for:

- Organization, Person, Article, BlogPosting, NewsArticle
- Product, LocalBusiness, Restaurant, WebSite
- BreadcrumbList, FAQPage, HowTo, Event, JobPosting
- Review, AggregateRating, Book, Movie, MusicRecording
- Recipe, TVSeries, Course, Place, Offer

All other types receive basic validation against schema.org property definitions.

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

Or using uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### POST /validate
Validates schema.org JSON-LD data.

**Request Body:**
```json
{
  "schema_data": {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "Example Company",
    "url": "https://example.com"
  }
}
```

**Response:**
```json
{
  "valid": true,
  "schema_type": "Organization",
  "issues": [],
  "warnings": [],
  "info": []
}
```

### GET /types
Returns a list of all supported schema.org types.

### GET /health
Health check endpoint.

### GET /
API information and available endpoints.

## Example Usage

### Using cURL
```bash
curl -X POST "http://localhost:8000/validate" \
  -H "Content-Type: application/json" \
  -d '{
    "schema_data": {
      "@context": "https://schema.org",
      "@type": "Organization",
      "name": "Example Company",
      "url": "https://example.com"
    }
  }'
```

### Using Python
```python
import requests

response = requests.post(
    "http://localhost:8000/validate",
    json={
        "schema_data": {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": "Example Company",
            "url": "https://example.com"
        }
    }
)
print(response.json())
```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Deployment

### Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

Or using uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Vercel Deployment

This API is configured for Vercel deployment as serverless functions.

1. **Push to GitHub**:
```bash
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```

2. **Deploy to Vercel**:
   - Go to [vercel.com](https://vercel.com)
   - Click "Add New Project"
   - Import your GitHub repository
   - Vercel will automatically detect the Python configuration
   - Click "Deploy"

3. **Environment Variables** (if needed):
   - Add any required environment variables in Vercel dashboard

The API will be available at `https://your-project.vercel.app`

## Monetization

This API can be sold as a SaaS service by:
1. Adding authentication (API keys, OAuth)
2. Implementing rate limiting
3. Adding usage tracking and billing
4. Creating tiered pricing plans
5. Adding webhook notifications for batch validation

## License

Proprietary - All rights reserved
