"""Web Scraper Tool - Fetches and extracts product data from e-commerce platforms"""

import re
import time
import requests
from bs4 import BeautifulSoup
from typing import Optional, Dict, List
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser
from datetime import datetime, timedelta
from src.shared.models import ProductData, Platform


class RateLimiter:
    """Rate limiter to enforce max requests per minute per platform"""
    
    def __init__(self, max_requests_per_minute: int = 10):
        self.max_requests = max_requests_per_minute
        self.requests: Dict[str, List[datetime]] = {}
    
    def can_request(self, platform: str) -> bool:
        """Check if a request can be made for the given platform"""
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        
        # Clean old requests
        if platform in self.requests:
            self.requests[platform] = [
                req_time for req_time in self.requests[platform]
                if req_time > cutoff
            ]
        else:
            self.requests[platform] = []
        
        return len(self.requests[platform]) < self.max_requests
    
    def record_request(self, platform: str):
        """Record a request for the given platform"""
        if platform not in self.requests:
            self.requests[platform] = []
        self.requests[platform].append(datetime.now())
    
    def wait_if_needed(self, platform: str):
        """Wait if rate limit is exceeded"""
        while not self.can_request(platform):
            time.sleep(1)


class RobotsTxtChecker:
    """Checker for robots.txt compliance"""
    
    def __init__(self):
        self.parsers: Dict[str, RobotFileParser] = {}
        self.user_agent = "TrustChainBot/1.0"
    
    def can_fetch(self, url: str) -> bool:
        """Check if URL can be fetched according to robots.txt"""
        try:
            parsed = urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            
            # Get or create parser for this domain
            if base_url not in self.parsers:
                parser = RobotFileParser()
                robots_url = urljoin(base_url, "/robots.txt")
                parser.set_url(robots_url)
                try:
                    parser.read()
                    self.parsers[base_url] = parser
                except Exception:
                    # If robots.txt can't be read, assume allowed
                    return True
            
            return self.parsers[base_url].can_fetch(self.user_agent, url)
        
        except Exception:
            # If any error, assume allowed
            return True


class WebScraper:
    """Scraper for extracting product data from e-commerce platforms"""
    
    def __init__(self, rate_limit: int = 10, timeout: int = 5):
        self.rate_limiter = RateLimiter(max_requests_per_minute=rate_limit)
        self.robots_checker = RobotsTxtChecker()
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'TrustChainBot/1.0 (Product Verification Service)',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    def scrape_product(self, url: str, platform: str, product_id: str) -> ProductData:
        """
        Scrape product page and extract structured data
        
        Args:
            url: Product page URL
            platform: Platform identifier (amazon_india, flipkart, etc.)
            product_id: Product ID extracted from URL
            
        Returns:
            ProductData with title, description, price, images, seller_info
        """
        # Check robots.txt
        if not self.robots_checker.can_fetch(url):
            raise ValueError(f"Robots.txt disallows fetching {url}")
        
        # Check rate limit
        self.rate_limiter.wait_if_needed(platform)
        
        # Fetch page
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            self.rate_limiter.record_request(platform)
        except requests.Timeout:
            raise TimeoutError(f"Request timed out after {self.timeout} seconds")
        except requests.RequestException as e:
            raise ConnectionError(f"Failed to fetch page: {str(e)}")
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract data based on platform
        try:
            platform_enum = Platform(platform) if platform in [p.value for p in Platform] else Platform.UNKNOWN
        except ValueError:
            raise ValueError(f"Unsupported platform: {platform}")
        
        if platform_enum == Platform.AMAZON_INDIA:
            return self._scrape_amazon(soup, product_id)
        elif platform_enum == Platform.FLIPKART:
            return self._scrape_flipkart(soup, product_id)
        elif platform_enum == Platform.MEESHO:
            return self._scrape_meesho(soup, product_id)
        elif platform_enum == Platform.INDIAMART:
            return self._scrape_indiamart(soup, product_id)
        else:
            raise ValueError(f"Unsupported platform: {platform}")
    
    def _scrape_amazon(self, soup: BeautifulSoup, product_id: str) -> ProductData:
        """Extract product data from Amazon India"""
        # Title
        title_elem = soup.find('span', {'id': 'productTitle'})
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # Description
        description = ""
        desc_elem = soup.find('div', {'id': 'feature-bullets'})
        if desc_elem:
            description = desc_elem.get_text(strip=True)
        else:
            # Try alternative description location
            desc_elem = soup.find('div', {'id': 'productDescription'})
            if desc_elem:
                description = desc_elem.get_text(strip=True)
        
        # Price
        price = 0.0
        price_elem = soup.find('span', {'class': 'a-price-whole'})
        if price_elem:
            price_text = price_elem.get_text(strip=True).replace(',', '').replace('₹', '')
            try:
                price = float(price_text)
            except ValueError:
                pass
        
        # Images
        images = []
        img_container = soup.find('div', {'id': 'altImages'})
        if img_container:
            img_tags = img_container.find_all('img')
            for img in img_tags:
                img_url = img.get('src', '')
                if img_url and 'images-amazon.com' in img_url:
                    # Get high-res version
                    img_url = re.sub(r'\._.*?_\.', '.', img_url)
                    images.append(img_url)
        
        # Brand
        brand = ""
        brand_elem = soup.find('a', {'id': 'bylineInfo'})
        if brand_elem:
            brand = brand_elem.get_text(strip=True).replace('Visit the ', '').replace(' Store', '')
        
        # Seller info
        seller_name = ""
        seller_id = None
        seller_elem = soup.find('a', {'id': 'sellerProfileTriggerId'})
        if seller_elem:
            seller_name = seller_elem.get_text(strip=True)
            seller_link = seller_elem.get('href', '')
            seller_match = re.search(r'seller=([A-Z0-9]+)', seller_link)
            if seller_match:
                seller_id = seller_match.group(1)
        
        # Rating
        rating = None
        rating_elem = soup.find('span', {'class': 'a-icon-alt'})
        if rating_elem:
            rating_text = rating_elem.get_text(strip=True)
            rating_match = re.search(r'([\d.]+)', rating_text)
            if rating_match:
                try:
                    rating = float(rating_match.group(1))
                except ValueError:
                    pass
        
        # Review count
        review_count = None
        review_elem = soup.find('span', {'id': 'acrCustomerReviewText'})
        if review_elem:
            review_text = review_elem.get_text(strip=True)
            review_match = re.search(r'([\d,]+)', review_text)
            if review_match:
                try:
                    review_count = int(review_match.group(1).replace(',', ''))
                except ValueError:
                    pass
        
        # Category
        category = None
        breadcrumb = soup.find('div', {'id': 'wayfinding-breadcrumbs_feature_div'})
        if breadcrumb:
            links = breadcrumb.find_all('a')
            if len(links) > 0:
                category = links[-1].get_text(strip=True)
        
        # Certifications (look for BIS, ISI marks in description/images)
        certifications = []
        full_text = (title + " " + description).lower()
        if 'bis' in full_text or 'bureau of indian standards' in full_text:
            certifications.append('BIS')
        if 'isi mark' in full_text or 'isi certified' in full_text:
            certifications.append('ISI')
        
        return ProductData(
            platform=Platform.AMAZON_INDIA.value,
            product_id=product_id,
            title=title,
            description=description,
            price=price,
            currency="INR",
            images=images,
            category=category,
            brand=brand,
            seller_id=seller_id,
            seller_name=seller_name,
            rating=rating,
            review_count=review_count,
            certifications=certifications
        )
    
    def _scrape_flipkart(self, soup: BeautifulSoup, product_id: str) -> ProductData:
        """Extract product data from Flipkart"""
        # Title
        title_elem = soup.find('span', {'class': 'B_NuCI'}) or soup.find('h1', {'class': 'yhB1nd'})
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # Description
        description = ""
        desc_elem = soup.find('div', {'class': '_1mXcCf'})
        if desc_elem:
            description = desc_elem.get_text(strip=True)
        
        # Price
        price = 0.0
        price_elem = soup.find('div', {'class': '_30jeq3'})
        if price_elem:
            price_text = price_elem.get_text(strip=True).replace('₹', '').replace('Rs', '').replace(',', '').strip()
            try:
                price = float(price_text)
            except ValueError:
                pass
        
        # Images
        images = []
        img_container = soup.find('div', {'class': '_3li7GG'})
        if img_container:
            img_tags = img_container.find_all('img')
            for img in img_tags:
                img_url = img.get('src', '')
                if img_url:
                    images.append(img_url)
        
        # Brand
        brand = ""
        brand_elem = soup.find('a', {'class': '_2rpwqI'})
        if brand_elem:
            brand = brand_elem.get_text(strip=True)
        
        # Seller info
        seller_name = ""
        seller_elem = soup.find('div', {'id': 'sellerName'})
        if seller_elem:
            seller_name = seller_elem.get_text(strip=True)
        
        # Rating
        rating = None
        rating_elem = soup.find('div', {'class': '_3LWZlK'})
        if rating_elem:
            rating_text = rating_elem.get_text(strip=True)
            try:
                rating = float(rating_text)
            except ValueError:
                pass
        
        # Review count
        review_count = None
        review_elem = soup.find('span', {'class': '_2_R_DZ'})
        if review_elem:
            review_text = review_elem.get_text(strip=True)
            review_match = re.search(r'([\d,]+)', review_text)
            if review_match:
                try:
                    review_count = int(review_match.group(1).replace(',', ''))
                except ValueError:
                    pass
        
        # Certifications
        certifications = []
        full_text = (title + " " + description).lower()
        if 'bis' in full_text:
            certifications.append('BIS')
        if 'fssai' in full_text:
            certifications.append('FSSAI')
        
        return ProductData(
            platform=Platform.FLIPKART.value,
            product_id=product_id,
            title=title,
            description=description,
            price=price,
            currency="INR",
            images=images,
            brand=brand,
            seller_name=seller_name,
            rating=rating,
            review_count=review_count,
            certifications=certifications
        )
    
    def _scrape_meesho(self, soup: BeautifulSoup, product_id: str) -> ProductData:
        """Extract product data from Meesho"""
        # Title
        title_elem = soup.find('h1', {'class': 'sc-eDvSVe'}) or soup.find('span', {'class': 'Title__StyledTitle'})
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # Description
        description = ""
        desc_elem = soup.find('div', {'class': 'ProductDescription'})
        if desc_elem:
            description = desc_elem.get_text(strip=True)
        
        # Price
        price = 0.0
        price_elem = soup.find('h4', {'class': 'sc-dkrFOg'})
        if price_elem:
            price_text = price_elem.get_text(strip=True).replace('₹', '').replace('Rs', '').replace(',', '').strip()
            try:
                price = float(price_text)
            except ValueError:
                pass
        
        # Images
        images = []
        img_tags = soup.find_all('img', {'class': 'sc-gswNZR'})
        for img in img_tags:
            img_url = img.get('src', '')
            if img_url:
                images.append(img_url)
        
        # Rating
        rating = None
        rating_elem = soup.find('span', {'class': 'sc-fXEqDS'})
        if rating_elem:
            rating_text = rating_elem.get_text(strip=True)
            try:
                rating = float(rating_text)
            except ValueError:
                pass
        
        # Review count
        review_count = None
        review_elem = soup.find('p', {'class': 'sc-eDvSVe'})
        if review_elem:
            review_text = review_elem.get_text(strip=True)
            review_match = re.search(r'([\d,]+)', review_text)
            if review_match:
                try:
                    review_count = int(review_match.group(1).replace(',', ''))
                except ValueError:
                    pass
        
        # Certifications
        certifications = []
        full_text = (title + " " + description).lower()
        if 'bis' in full_text:
            certifications.append('BIS')
        if 'fssai' in full_text:
            certifications.append('FSSAI')
        
        return ProductData(
            platform=Platform.MEESHO.value,
            product_id=product_id,
            title=title,
            description=description,
            price=price,
            currency="INR",
            images=images,
            rating=rating,
            review_count=review_count,
            certifications=certifications
        )
    
    def _scrape_indiamart(self, soup: BeautifulSoup, product_id: str) -> ProductData:
        """Extract product data from Indiamart"""
        # Title
        title_elem = soup.find('h1', {'class': 'prd-name'}) or soup.find('h1')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # Description
        description = ""
        desc_elem = soup.find('div', {'class': 'pdp-des'})
        if desc_elem:
            description = desc_elem.get_text(strip=True)
        
        # Price
        price = 0.0
        price_elem = soup.find('span', {'class': 'prc'})
        if price_elem:
            price_text = price_elem.get_text(strip=True).replace('₹', '').replace('Rs', '').replace(',', '').replace('/piece', '').replace('/unit', '').strip()
            try:
                # Extract just the number part
                price_parts = price_text.split()
                if price_parts:
                    price = float(price_parts[0])
            except (ValueError, IndexError):
                pass
        
        # Images
        images = []
        img_container = soup.find('div', {'class': 'imgWrp'})
        if img_container:
            img_tags = img_container.find_all('img')
            for img in img_tags:
                img_url = img.get('src', '') or img.get('data-src', '')
                if img_url:
                    images.append(img_url)
        
        # Seller info
        seller_name = ""
        seller_elem = soup.find('span', {'class': 'company-name'})
        if seller_elem:
            seller_name = seller_elem.get_text(strip=True)
        
        # Certifications
        certifications = []
        full_text = (title + " " + description).lower()
        if 'bis' in full_text:
            certifications.append('BIS')
        if 'fssai' in full_text:
            certifications.append('FSSAI')
        if 'iso' in full_text:
            certifications.append('ISO')
        
        return ProductData(
            platform=Platform.INDIAMART.value,
            product_id=product_id,
            title=title,
            description=description,
            price=price,
            currency="INR",
            images=images,
            seller_name=seller_name,
            certifications=certifications
        )


def lambda_handler(event, context):
    """
    AWS Lambda handler for web scraping
    
    Expected event format:
    {
        "url": "https://amazon.in/dp/B08XYZ123",
        "platform": "amazon_india",
        "product_id": "B08XYZ123"
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "platform": "amazon_india",
            "product_id": "B08XYZ123",
            "title": "Product Title",
            "description": "Product description...",
            "price": 1299.0,
            "currency": "INR",
            "images": ["url1", "url2"],
            ...
        }
    }
    """
    try:
        # Extract parameters from event
        url = event.get('url', '')
        platform = event.get('platform', '')
        product_id = event.get('product_id', '')
        
        if not url or not platform or not product_id:
            return {
                'statusCode': 400,
                'body': {
                    'error': 'Missing required parameters: url, platform, product_id'
                }
            }
        
        # Create scraper and scrape product
        scraper = WebScraper()
        product_data = scraper.scrape_product(url, platform, product_id)
        
        # Convert to dict for JSON serialization
        return {
            'statusCode': 200,
            'body': {
                'platform': product_data.platform,
                'product_id': product_data.product_id,
                'title': product_data.title,
                'description': product_data.description,
                'price': product_data.price,
                'currency': product_data.currency,
                'images': product_data.images,
                'category': product_data.category,
                'brand': product_data.brand,
                'seller_id': product_data.seller_id,
                'seller_name': product_data.seller_name,
                'rating': product_data.rating,
                'review_count': product_data.review_count,
                'certifications': product_data.certifications
            }
        }
    
    except ValueError as e:
        return {
            'statusCode': 400,
            'body': {
                'error': str(e)
            }
        }
    
    except TimeoutError as e:
        return {
            'statusCode': 504,
            'body': {
                'error': str(e)
            }
        }
    
    except ConnectionError as e:
        return {
            'statusCode': 502,
            'body': {
                'error': str(e)
            }
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': {
                'error': f"Internal error: {str(e)}"
            }
        }
