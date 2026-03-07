"""URL Parser Tool - Extracts platform and product identifiers from e-commerce URLs"""

import re
from typing import Optional
from urllib.parse import urlparse, parse_qs
from src.shared.models import URLParseResult, Platform


class URLParser:
    """Parser for extracting product information from e-commerce URLs"""

    # Regex patterns for each platform
    PATTERNS = {
        Platform.AMAZON_INDIA: [
            # Standard product page: amazon.in/dp/PRODUCT_ID or amazon.in/gp/product/PRODUCT_ID
            r'amazon\.in/(?:dp|gp/product)/([A-Z0-9]{10})',
            # With additional path: amazon.in/product-name/dp/PRODUCT_ID
            r'amazon\.in/[^/]+/dp/([A-Z0-9]{10})',
            # Short URL: amzn.in/d/PRODUCT_ID
            r'amzn\.in/d/([A-Z0-9]+)',
        ],
        Platform.FLIPKART: [
            # Standard product page: flipkart.com/product-name/p/PRODUCT_ID
            r'flipkart\.com/[^/]+/p/([a-zA-Z0-9]+)',
            # Alternative format: flipkart.com/product-name/product-id
            r'flipkart\.com/[^/]+/([a-zA-Z0-9]{16})',
        ],
        Platform.MEESHO: [
            # Standard product page: meesho.com/product-name/p/PRODUCT_ID
            r'meesho\.com/[^/]+/p/([a-z0-9]+)',
            # Alternative format: meesho.com/product/PRODUCT_ID
            r'meesho\.com/product/([a-z0-9]+)',
        ],
        Platform.INDIAMART: [
            # Standard product page: indiamart.com/proddetail/PRODUCT_ID
            r'indiamart\.com/proddetail/[^/]+/(\d+)',
            # Alternative format: indiamart.com/products/PRODUCT_ID
            r'indiamart\.com/products/[^/]+/(\d+)',
        ],
        Platform.ONDC: [
            # ONDC URLs vary by platform, generic pattern
            r'ondc\.[^/]+/product/([a-zA-Z0-9_-]+)',
            # Alternative ONDC format
            r'[^/]+\.ondc\.[^/]+/p/([a-zA-Z0-9_-]+)',
        ],
    }

    # Seller ID patterns (platform-specific)
    SELLER_PATTERNS = {
        Platform.AMAZON_INDIA: [
            r'seller=([A-Z0-9]+)',
            r'me=([A-Z0-9]+)',
        ],
        Platform.FLIPKART: [
            r'seller=([a-zA-Z0-9]+)',
        ],
        Platform.MEESHO: [
            r'supplier_id=([a-z0-9]+)',
        ],
        Platform.INDIAMART: [
            r'company/(\d+)',
        ],
    }

    @staticmethod
    def identify_platform(url: str) -> Platform:
        """Identify the e-commerce platform from URL"""
        url_lower = url.lower()
        
        if 'amazon.in' in url_lower or 'amzn.in' in url_lower:
            return Platform.AMAZON_INDIA
        elif 'flipkart.com' in url_lower:
            return Platform.FLIPKART
        elif 'meesho.com' in url_lower:
            return Platform.MEESHO
        elif 'indiamart.com' in url_lower:
            return Platform.INDIAMART
        elif 'ondc' in url_lower:
            return Platform.ONDC
        else:
            return Platform.UNKNOWN

    @staticmethod
    def extract_product_id(url: str, platform: Platform) -> Optional[str]:
        """Extract product ID using platform-specific patterns"""
        if platform not in URLParser.PATTERNS:
            return None
        
        for pattern in URLParser.PATTERNS[platform]:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None

    @staticmethod
    def extract_seller_id(url: str, platform: Platform) -> Optional[str]:
        """Extract seller ID using platform-specific patterns"""
        if platform not in URLParser.SELLER_PATTERNS:
            return None
        
        for pattern in URLParser.SELLER_PATTERNS[platform]:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                return match.group(1)
        
        # Also try query parameters
        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            
            # Check common seller parameter names
            for param_name in ['seller', 'seller_id', 'supplier_id', 'me']:
                if param_name in query_params:
                    return query_params[param_name][0]
        except Exception:
            pass
        
        return None

    @staticmethod
    def extract_category(url: str, platform: Platform) -> Optional[str]:
        """Extract product category from URL path (best effort)"""
        try:
            parsed = urlparse(url)
            path_parts = [p for p in parsed.path.split('/') if p]
            
            # For most platforms, the first path segment is often the category
            if len(path_parts) > 0 and platform != Platform.UNKNOWN:
                # Skip common non-category segments
                skip_segments = {'dp', 'gp', 'product', 'p', 'proddetail', 'products'}
                for part in path_parts:
                    if part.lower() not in skip_segments and not re.match(r'^[A-Z0-9]{10,}$', part):
                        return part.replace('-', ' ').title()
        except Exception:
            pass
        
        return None

    @staticmethod
    def parse_url(url: str) -> URLParseResult:
        """
        Parse product URL and extract metadata
        
        Args:
            url: Product URL from any supported platform
            
        Returns:
            URLParseResult with platform, product_id, seller_id, category
        """
        # Validate URL format
        if not url or not isinstance(url, str):
            return URLParseResult(
                platform=Platform.UNKNOWN,
                raw_url=url or "",
                is_valid=False,
                error_message="Invalid URL: URL must be a non-empty string"
            )
        
        # Basic URL validation
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            # Try adding https://
            url = 'https://' + url
        
        try:
            parsed = urlparse(url)
            if not parsed.netloc:
                return URLParseResult(
                    platform=Platform.UNKNOWN,
                    raw_url=url,
                    is_valid=False,
                    error_message="Invalid URL: No domain found"
                )
        except Exception as e:
            return URLParseResult(
                platform=Platform.UNKNOWN,
                raw_url=url,
                is_valid=False,
                error_message=f"Invalid URL format: {str(e)}"
            )
        
        # Identify platform
        platform = URLParser.identify_platform(url)
        
        if platform == Platform.UNKNOWN:
            return URLParseResult(
                platform=Platform.UNKNOWN,
                raw_url=url,
                is_valid=False,
                error_message="Unsupported platform: Platform not recognized"
            )
        
        # Extract product ID
        product_id = URLParser.extract_product_id(url, platform)
        
        # Extract seller ID (optional)
        seller_id = URLParser.extract_seller_id(url, platform)
        
        # Extract category (optional, best effort)
        category = URLParser.extract_category(url, platform)
        
        # Validate that we at least got a product ID
        if not product_id:
            return URLParseResult(
                platform=platform,
                raw_url=url,
                is_valid=False,
                error_message=f"Could not extract product ID from {platform.value} URL"
            )
        
        return URLParseResult(
            platform=platform,
            product_id=product_id,
            seller_id=seller_id,
            category=category,
            raw_url=url,
            is_valid=True,
            error_message=None
        )


def lambda_handler(event, context):
    """
    AWS Lambda handler for URL parsing
    
    Expected event format:
    {
        "url": "https://amazon.in/dp/B08XYZ123"
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "platform": "amazon_india",
            "product_id": "B08XYZ123",
            "seller_id": null,
            "category": null,
            "raw_url": "https://amazon.in/dp/B08XYZ123",
            "is_valid": true,
            "error_message": null
        }
    }
    """
    try:
        # Extract URL from event
        url = event.get('url', '')
        
        # Parse URL
        result = URLParser.parse_url(url)
        
        # Return response
        return {
            'statusCode': 200 if result.is_valid else 400,
            'body': result.to_dict()
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': {
                'platform': Platform.UNKNOWN.value,
                'is_valid': False,
                'error_message': f"Internal error: {str(e)}"
            }
        }
