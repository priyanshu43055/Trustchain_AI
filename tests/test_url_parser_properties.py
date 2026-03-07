"""Property-based tests for URL Parser Tool

Feature: trustchain-product-verification, Property 15: URL Parsing Correctness
Validates: Requirements 5.1, 5.2

Property 15: URL Parsing Correctness
For any valid product URL from supported platforms (Amazon, Flipkart, Meesho, Indiamart, ONDC),
the URL parser should correctly extract platform type, product ID, and seller ID (when available).
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
from src.tools.url_parser import URLParser
from src.shared.models import Platform

# Reduce examples for faster test execution
settings.register_profile("fast", max_examples=5)
settings.load_profile("fast")


# Strategy for generating valid Amazon India product IDs (10 alphanumeric characters)
amazon_product_ids = st.text(
    alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
    min_size=10,
    max_size=10
)

# Strategy for generating valid Flipkart product IDs (16 alphanumeric characters)
flipkart_product_ids = st.text(
    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
    min_size=16,
    max_size=16
)

# Strategy for generating valid Meesho product IDs (lowercase alphanumeric)
meesho_product_ids = st.text(
    alphabet='abcdefghijklmnopqrstuvwxyz0123456789',
    min_size=5,
    max_size=15
)

# Strategy for generating valid Indiamart product IDs (numeric)
indiamart_product_ids = st.text(
    alphabet='0123456789',
    min_size=6,
    max_size=12
)

# Strategy for generating valid ONDC product IDs (alphanumeric with dashes and underscores)
ondc_product_ids = st.text(
    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-',
    min_size=5,
    max_size=20
)

# Strategy for generating seller IDs
amazon_seller_ids = st.text(
    alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
    min_size=5,
    max_size=15
)

flipkart_seller_ids = st.text(
    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
    min_size=5,
    max_size=15
)

meesho_seller_ids = st.text(
    alphabet='abcdefghijklmnopqrstuvwxyz0123456789',
    min_size=5,
    max_size=15
)


class TestURLParsingCorrectnessProperty:
    """Property 15: URL Parsing Correctness"""

    @given(product_id=amazon_product_ids)
    def test_amazon_dp_format_parsing(self, product_id):
        """
        Property: For any valid Amazon India product URL in /dp/ format,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.amazon.in/dp/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=amazon_product_ids)
    def test_amazon_gp_product_format_parsing(self, product_id):
        """
        Property: For any valid Amazon India product URL in /gp/product/ format,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.amazon.in/gp/product/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(
        product_id=amazon_product_ids,
        product_name=st.text(
            alphabet='abcdefghijklmnopqrstuvwxyz-',
            min_size=5,
            max_size=30
        )
    )
    def test_amazon_with_product_name_parsing(self, product_id, product_name):
        """
        Property: For any valid Amazon India product URL with product name in path,
        the parser should correctly extract platform and product ID.
        """
        # Ensure product name doesn't contain 'dp' to avoid confusion
        assume('dp' not in product_name)
        
        url = f"https://www.amazon.in/{product_name}/dp/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(
        product_id=amazon_product_ids,
        seller_id=amazon_seller_ids
    )
    def test_amazon_with_seller_id_parsing(self, product_id, seller_id):
        """
        Property: For any valid Amazon India product URL with seller query parameter,
        the parser should correctly extract platform, product ID, and seller ID.
        """
        url = f"https://www.amazon.in/dp/{product_id}?seller={seller_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.seller_id == seller_id, f"Seller ID should be {seller_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=flipkart_product_ids)
    def test_flipkart_standard_format_parsing(self, product_id):
        """
        Property: For any valid Flipkart product URL,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.flipkart.com/product-name/p/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.FLIPKART, "Platform should be Flipkart"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(
        product_id=flipkart_product_ids,
        seller_id=flipkart_seller_ids
    )
    def test_flipkart_with_seller_id_parsing(self, product_id, seller_id):
        """
        Property: For any valid Flipkart product URL with seller query parameter,
        the parser should correctly extract platform, product ID, and seller ID.
        """
        url = f"https://www.flipkart.com/product-name/p/{product_id}?seller={seller_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.FLIPKART, "Platform should be Flipkart"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.seller_id == seller_id, f"Seller ID should be {seller_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=meesho_product_ids)
    def test_meesho_standard_format_parsing(self, product_id):
        """
        Property: For any valid Meesho product URL in /p/ format,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.meesho.com/product-name/p/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.MEESHO, "Platform should be Meesho"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=meesho_product_ids)
    def test_meesho_alternative_format_parsing(self, product_id):
        """
        Property: For any valid Meesho product URL in /product/ format,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.meesho.com/product/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.MEESHO, "Platform should be Meesho"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(
        product_id=meesho_product_ids,
        seller_id=meesho_seller_ids
    )
    def test_meesho_with_seller_id_parsing(self, product_id, seller_id):
        """
        Property: For any valid Meesho product URL with supplier_id query parameter,
        the parser should correctly extract platform, product ID, and seller ID.
        """
        url = f"https://www.meesho.com/product/{product_id}?supplier_id={seller_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.MEESHO, "Platform should be Meesho"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.seller_id == seller_id, f"Seller ID should be {seller_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=indiamart_product_ids)
    def test_indiamart_proddetail_format_parsing(self, product_id):
        """
        Property: For any valid Indiamart product URL in /proddetail/ format,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.indiamart.com/proddetail/product-name/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.INDIAMART, "Platform should be Indiamart"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=indiamart_product_ids)
    def test_indiamart_products_format_parsing(self, product_id):
        """
        Property: For any valid Indiamart product URL in /products/ format,
        the parser should correctly extract platform and product ID.
        """
        url = f"https://www.indiamart.com/products/product-name/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.INDIAMART, "Platform should be Indiamart"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=ondc_product_ids)
    def test_ondc_standard_format_parsing(self, product_id):
        """
        Property: For any valid ONDC product URL,
        the parser should correctly extract platform and product ID.
        """
        # Filter out product IDs that start or end with dash/underscore
        assume(not product_id.startswith('-') and not product_id.startswith('_'))
        assume(not product_id.endswith('-') and not product_id.endswith('_'))
        
        url = f"https://ondc.example.com/product/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.ONDC, "Platform should be ONDC"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=amazon_product_ids)
    def test_amazon_url_without_protocol_parsing(self, product_id):
        """
        Property: For any valid Amazon product URL without protocol (http/https),
        the parser should add protocol and correctly parse the URL.
        """
        base_url = 'https://www.amazon.in/dp/'
        url_without_protocol = base_url.replace('https://', '') + product_id
        result = URLParser.parse_url(url_without_protocol)
        
        assert result.is_valid is True, f"URL should be valid: {url_without_protocol}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=flipkart_product_ids)
    def test_flipkart_url_without_protocol_parsing(self, product_id):
        """
        Property: For any valid Flipkart product URL without protocol (http/https),
        the parser should add protocol and correctly parse the URL.
        """
        base_url = 'https://www.flipkart.com/product/p/'
        url_without_protocol = base_url.replace('https://', '') + product_id
        result = URLParser.parse_url(url_without_protocol)
        
        assert result.is_valid is True, f"URL should be valid: {url_without_protocol}"
        assert result.platform == Platform.FLIPKART, "Platform should be Flipkart"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(
        product_id=amazon_product_ids,
        extra_params=st.dictionaries(
            keys=st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=3, max_size=10),
            values=st.text(alphabet='abcdefghijklmnopqrstuvwxyz0123456789', min_size=1, max_size=20),
            min_size=1,
            max_size=3
        )
    )
    def test_url_with_multiple_query_parameters(self, product_id, extra_params):
        """
        Property: For any valid product URL with multiple query parameters,
        the parser should correctly extract product ID regardless of other parameters.
        """
        # Build query string
        query_string = '&'.join([f"{k}={v}" for k, v in extra_params.items()])
        url = f"https://www.amazon.in/dp/{product_id}?{query_string}"
        
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(
        product_id=amazon_product_ids,
        whitespace=st.text(alphabet=' \t', min_size=1, max_size=5)
    )
    def test_url_with_whitespace_trimming(self, product_id, whitespace):
        """
        Property: For any valid product URL with leading/trailing whitespace,
        the parser should trim whitespace and correctly parse the URL.
        """
        url = f"{whitespace}https://www.amazon.in/dp/{product_id}{whitespace}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid after trimming: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=amazon_product_ids)
    def test_url_case_insensitivity(self, product_id):
        """
        Property: For any valid product URL with mixed case domain,
        the parser should handle case-insensitively and correctly parse the URL.
        """
        # Create URL with random case for domain
        url = f"https://WWW.AMAZON.IN/dp/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
        assert result.error_message is None, "Should not have error message"

    @given(product_id=amazon_product_ids)
    def test_amazon_parsed_url_preserved_in_result(self, product_id):
        """
        Property: For any valid Amazon product URL, the parser should preserve
        the original URL in the raw_url field of the result.
        """
        url = f"https://www.amazon.in/dp/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.raw_url == url, "Raw URL should be preserved"
        assert result.platform == Platform.AMAZON_INDIA, "Platform should be Amazon India"
        assert result.product_id == product_id, f"Product ID should be {product_id}"

    @given(product_id=flipkart_product_ids)
    def test_flipkart_parsed_url_preserved_in_result(self, product_id):
        """
        Property: For any valid Flipkart product URL, the parser should preserve
        the original URL in the raw_url field of the result.
        """
        url = f"https://www.flipkart.com/product/p/{product_id}"
        result = URLParser.parse_url(url)
        
        assert result.is_valid is True, f"URL should be valid: {url}"
        assert result.raw_url == url, "Raw URL should be preserved"
        assert result.platform == Platform.FLIPKART, "Platform should be Flipkart"
        assert result.product_id == product_id, f"Product ID should be {product_id}"
