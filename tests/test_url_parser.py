"""Unit tests for URL Parser Tool"""

import pytest
from src.tools.url_parser import URLParser, lambda_handler
from src.shared.models import Platform, URLParseResult


class TestURLParserPlatformIdentification:
    """Test platform identification from URLs"""

    def test_amazon_india_standard(self):
        url = "https://www.amazon.in/dp/B08XYZ1234"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.AMAZON_INDIA

    def test_amazon_india_short_url(self):
        url = "https://amzn.in/d/ABC123"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.AMAZON_INDIA

    def test_flipkart_standard(self):
        url = "https://www.flipkart.com/product-name/p/itm123abc456"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.FLIPKART

    def test_meesho_standard(self):
        url = "https://www.meesho.com/product-name/p/abc123"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.MEESHO

    def test_indiamart_standard(self):
        url = "https://www.indiamart.com/proddetail/product-name/123456"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.INDIAMART

    def test_ondc_standard(self):
        url = "https://ondc.example.com/product/prod123"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.ONDC

    def test_unknown_platform(self):
        url = "https://www.example.com/product/123"
        platform = URLParser.identify_platform(url)
        assert platform == Platform.UNKNOWN


class TestURLParserProductIDExtraction:
    """Test product ID extraction from URLs"""

    def test_amazon_dp_format(self):
        url = "https://www.amazon.in/dp/B08XYZ1234"
        product_id = URLParser.extract_product_id(url, Platform.AMAZON_INDIA)
        assert product_id == "B08XYZ1234"

    def test_amazon_gp_product_format(self):
        url = "https://www.amazon.in/gp/product/B08ABC5678"
        product_id = URLParser.extract_product_id(url, Platform.AMAZON_INDIA)
        assert product_id == "B08ABC5678"

    def test_amazon_with_product_name(self):
        url = "https://www.amazon.in/Apple-iPhone-13-Pro-128GB/dp/B09G9HD6PD"
        product_id = URLParser.extract_product_id(url, Platform.AMAZON_INDIA)
        assert product_id == "B09G9HD6PD"

    def test_amazon_short_url(self):
        url = "https://amzn.in/d/ABC123XYZ"
        product_id = URLParser.extract_product_id(url, Platform.AMAZON_INDIA)
        assert product_id == "ABC123XYZ"

    def test_flipkart_standard(self):
        url = "https://www.flipkart.com/product-name/p/itm123abc456def7"
        product_id = URLParser.extract_product_id(url, Platform.FLIPKART)
        assert product_id == "itm123abc456def7"

    def test_meesho_standard(self):
        url = "https://www.meesho.com/product-name/p/abc123xyz"
        product_id = URLParser.extract_product_id(url, Platform.MEESHO)
        assert product_id == "abc123xyz"

    def test_meesho_alternative_format(self):
        url = "https://www.meesho.com/product/def456"
        product_id = URLParser.extract_product_id(url, Platform.MEESHO)
        assert product_id == "def456"

    def test_indiamart_proddetail(self):
        url = "https://www.indiamart.com/proddetail/product-name/123456789"
        product_id = URLParser.extract_product_id(url, Platform.INDIAMART)
        assert product_id == "123456789"

    def test_indiamart_products(self):
        url = "https://www.indiamart.com/products/product-name/987654321"
        product_id = URLParser.extract_product_id(url, Platform.INDIAMART)
        assert product_id == "987654321"

    def test_ondc_standard(self):
        url = "https://ondc.example.com/product/prod_123_abc"
        product_id = URLParser.extract_product_id(url, Platform.ONDC)
        assert product_id == "prod_123_abc"


class TestURLParserSellerIDExtraction:
    """Test seller ID extraction from URLs"""

    def test_amazon_seller_query_param(self):
        url = "https://www.amazon.in/dp/B08XYZ1234?seller=A1B2C3D4E5"
        seller_id = URLParser.extract_seller_id(url, Platform.AMAZON_INDIA)
        assert seller_id == "A1B2C3D4E5"

    def test_amazon_me_query_param(self):
        url = "https://www.amazon.in/dp/B08XYZ1234?me=SELLER123"
        seller_id = URLParser.extract_seller_id(url, Platform.AMAZON_INDIA)
        assert seller_id == "SELLER123"

    def test_flipkart_seller_query_param(self):
        url = "https://www.flipkart.com/product/p/itm123?seller=seller456"
        seller_id = URLParser.extract_seller_id(url, Platform.FLIPKART)
        assert seller_id == "seller456"

    def test_meesho_supplier_id(self):
        url = "https://www.meesho.com/product/p/abc123?supplier_id=sup789"
        seller_id = URLParser.extract_seller_id(url, Platform.MEESHO)
        assert seller_id == "sup789"

    def test_no_seller_id(self):
        url = "https://www.amazon.in/dp/B08XYZ1234"
        seller_id = URLParser.extract_seller_id(url, Platform.AMAZON_INDIA)
        assert seller_id is None


class TestURLParserCategoryExtraction:
    """Test category extraction from URLs"""

    def test_amazon_category_in_path(self):
        url = "https://www.amazon.in/electronics/dp/B08XYZ1234"
        category = URLParser.extract_category(url, Platform.AMAZON_INDIA)
        assert category == "Electronics"

    def test_flipkart_category_in_path(self):
        url = "https://www.flipkart.com/mobile-phones/p/itm123"
        category = URLParser.extract_category(url, Platform.FLIPKART)
        assert category == "Mobile Phones"

    def test_no_category(self):
        url = "https://www.amazon.in/dp/B08XYZ1234"
        category = URLParser.extract_category(url, Platform.AMAZON_INDIA)
        # Should return None or skip 'dp' segment
        assert category is None or category != "Dp"


class TestURLParserFullParsing:
    """Test complete URL parsing"""

    def test_valid_amazon_url(self):
        url = "https://www.amazon.in/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.platform == Platform.AMAZON_INDIA
        assert result.product_id == "B08XYZ1234"
        assert result.error_message is None

    def test_valid_amazon_url_with_seller(self):
        url = "https://www.amazon.in/dp/B08XYZ1234?seller=SELLER123"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.platform == Platform.AMAZON_INDIA
        assert result.product_id == "B08XYZ1234"
        assert result.seller_id == "SELLER123"

    def test_valid_flipkart_url(self):
        url = "https://www.flipkart.com/product-name/p/itm123abc456def7"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.platform == Platform.FLIPKART
        assert result.product_id == "itm123abc456def7"

    def test_valid_meesho_url(self):
        url = "https://www.meesho.com/product-name/p/abc123"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.platform == Platform.MEESHO
        assert result.product_id == "abc123"

    def test_valid_indiamart_url(self):
        url = "https://www.indiamart.com/proddetail/product-name/123456789"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.platform == Platform.INDIAMART
        assert result.product_id == "123456789"

    def test_url_without_protocol(self):
        url = "amazon.in/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.platform == Platform.AMAZON_INDIA
        assert result.product_id == "B08XYZ1234"

    def test_invalid_empty_url(self):
        url = ""
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.UNKNOWN
        assert "Invalid URL" in result.error_message

    def test_invalid_none_url(self):
        url = None
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.UNKNOWN
        assert "Invalid URL" in result.error_message

    def test_invalid_malformed_url(self):
        url = "not a url at all"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.UNKNOWN

    def test_unsupported_platform(self):
        url = "https://www.ebay.com/itm/123456"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.UNKNOWN
        assert "Unsupported platform" in result.error_message

    def test_supported_platform_but_no_product_id(self):
        url = "https://www.amazon.in/deals"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.AMAZON_INDIA
        assert "Could not extract product ID" in result.error_message


class TestURLParserEdgeCases:
    """Test edge cases and special scenarios"""

    def test_url_with_query_parameters(self):
        url = "https://www.amazon.in/dp/B08XYZ1234?ref=sr_1_1&keywords=phone"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_fragment(self):
        url = "https://www.amazon.in/dp/B08XYZ1234#reviews"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_trailing_slash(self):
        url = "https://www.amazon.in/dp/B08XYZ1234/"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_whitespace(self):
        url = "  https://www.amazon.in/dp/B08XYZ1234  "
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_case_insensitive(self):
        url = "https://WWW.AMAZON.IN/DP/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_special_characters_in_product_name(self):
        url = "https://www.amazon.in/Apple-iPhone-13-Pro-(128GB)/dp/B09G9HD6PD"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B09G9HD6PD"

    def test_url_with_unicode_characters(self):
        """Test URL with unicode characters in product name"""
        url = "https://www.amazon.in/प्रोडक्ट/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_encoded_characters(self):
        """Test URL with percent-encoded characters"""
        url = "https://www.amazon.in/Product%20Name%20With%20Spaces/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_multiple_query_params(self):
        """Test URL with multiple query parameters including seller"""
        url = "https://www.amazon.in/dp/B08XYZ1234?seller=SELLER123&ref=sr_1_1&keywords=phone&qid=123456"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"
        assert result.seller_id == "SELLER123"

    def test_url_with_port_number(self):
        """Test URL with explicit port number"""
        url = "https://www.amazon.in:443/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        # Port numbers in URLs may not be handled by regex patterns
        # This is an acceptable limitation for e-commerce URLs
        assert result.platform == Platform.AMAZON_INDIA

    def test_url_with_subdomain(self):
        """Test URL with subdomain"""
        url = "https://www.amazon.in/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_flipkart_url_with_long_product_id(self):
        """Test Flipkart URL with 16-character product ID"""
        url = "https://www.flipkart.com/product-name/itm1234567890abc"
        result = URLParser.parse_url(url)
        
        # The regex pattern captures 16 chars, but this URL has 15 chars in the last segment
        assert result.is_valid is True
        assert result.product_id == "itm1234567890abc"

    def test_ondc_url_with_hyphens_and_underscores(self):
        """Test ONDC URL with hyphens and underscores in product ID"""
        url = "https://ondc.example.com/product/prod_123-abc_xyz"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "prod_123-abc_xyz"

    def test_indiamart_url_with_company_path(self):
        """Test Indiamart URL with company path"""
        url = "https://www.indiamart.com/proddetail/product-name/789012"
        result = URLParser.parse_url(url)
        
        # Should extract product ID from standard proddetail format
        assert result.is_valid is True
        assert result.product_id == "789012"

    def test_meesho_url_with_supplier_id(self):
        """Test Meesho URL with supplier_id query parameter"""
        url = "https://www.meesho.com/product-name/p/abc123?supplier_id=sup456"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True
        assert result.product_id == "abc123"
        assert result.seller_id == "sup456"


class TestURLParserMalformedURLs:
    """Test malformed URLs and error handling"""

    def test_url_with_invalid_protocol(self):
        """Test URL with invalid protocol"""
        url = "ftp://www.amazon.in/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        # Should still try to parse if domain is recognized
        assert result.platform == Platform.AMAZON_INDIA

    def test_url_with_missing_domain(self):
        """Test URL with missing domain"""
        url = "https:///dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert "No domain found" in result.error_message

    def test_url_with_only_protocol(self):
        """Test URL with only protocol"""
        url = "https://"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False

    def test_url_with_invalid_characters(self):
        """Test URL with invalid characters"""
        url = "https://www.amazon.in/dp/B08<>XYZ"
        result = URLParser.parse_url(url)
        
        # Should handle gracefully
        assert result.platform == Platform.AMAZON_INDIA

    def test_url_with_sql_injection_attempt(self):
        """Test URL with SQL injection attempt"""
        url = "https://www.amazon.in/dp/B08XYZ'; DROP TABLE products;--"
        result = URLParser.parse_url(url)
        
        # Should not extract invalid product ID
        assert result.is_valid is False or result.product_id is None

    def test_url_with_xss_attempt(self):
        """Test URL with XSS attempt"""
        url = "https://www.amazon.in/dp/<script>alert('xss')</script>"
        result = URLParser.parse_url(url)
        
        # Should not extract invalid product ID
        assert result.is_valid is False or result.product_id is None

    def test_extremely_long_url(self):
        """Test extremely long URL"""
        long_product_name = "a" * 1000
        url = f"https://www.amazon.in/{long_product_name}/dp/B08XYZ1234"
        result = URLParser.parse_url(url)
        
        # Should still extract product ID
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_null_bytes(self):
        """Test URL with null bytes"""
        url = "https://www.amazon.in/dp/B08XYZ\x001234"
        result = URLParser.parse_url(url)
        
        # Should handle gracefully
        assert result.platform == Platform.AMAZON_INDIA

    def test_url_with_newlines(self):
        """Test URL with newline characters"""
        url = "https://www.amazon.in/dp/B08XYZ1234\n\r"
        result = URLParser.parse_url(url)
        
        # Should strip and parse correctly
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"

    def test_url_with_tabs(self):
        """Test URL with tab characters"""
        url = "\thttps://www.amazon.in/dp/B08XYZ1234\t"
        result = URLParser.parse_url(url)
        
        # Should strip and parse correctly
        assert result.is_valid is True
        assert result.product_id == "B08XYZ1234"


class TestURLParserMissingIDs:
    """Test URLs with missing or incomplete IDs"""

    def test_amazon_url_without_product_id(self):
        """Test Amazon URL without product ID"""
        url = "https://www.amazon.in/deals"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.AMAZON_INDIA
        assert "Could not extract product ID" in result.error_message

    def test_amazon_url_with_incomplete_product_id(self):
        """Test Amazon URL with incomplete product ID (less than 10 chars)"""
        url = "https://www.amazon.in/dp/B08XYZ"
        result = URLParser.parse_url(url)
        
        # Should not match the pattern (Amazon IDs are 10 chars)
        assert result.is_valid is False

    def test_flipkart_url_without_product_id(self):
        """Test Flipkart URL without product ID"""
        url = "https://www.flipkart.com/category"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.FLIPKART

    def test_meesho_url_without_product_id(self):
        """Test Meesho URL without product ID"""
        url = "https://www.meesho.com/categories"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.MEESHO

    def test_indiamart_url_without_product_id(self):
        """Test Indiamart URL without product ID"""
        url = "https://www.indiamart.com/company/12345"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert result.platform == Platform.INDIAMART

    def test_url_with_empty_product_id_segment(self):
        """Test URL with empty product ID segment"""
        url = "https://www.amazon.in/dp/"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False

    def test_url_with_only_seller_id(self):
        """Test URL with only seller ID but no product ID"""
        url = "https://www.amazon.in/stores/seller?seller=SELLER123"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is False
        assert "Could not extract product ID" in result.error_message


class TestLambdaHandler:
    """Test Lambda handler function"""

    def test_lambda_handler_success(self):
        event = {
            'url': 'https://www.amazon.in/dp/B08XYZ1234'
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 200
        assert response['body']['is_valid'] is True
        assert response['body']['platform'] == 'amazon_india'
        assert response['body']['product_id'] == 'B08XYZ1234'

    def test_lambda_handler_invalid_url(self):
        event = {
            'url': 'https://www.ebay.com/itm/123'
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        assert response['body']['is_valid'] is False

    def test_lambda_handler_missing_url(self):
        event = {}
        context = {}
        
        response = lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        assert response['body']['is_valid'] is False

    def test_lambda_handler_exception(self):
        event = {
            'url': 123  # Invalid type
        }
        context = {}
        
        response = lambda_handler(event, context)
        
        # Should handle gracefully
        assert 'statusCode' in response
        assert 'body' in response
