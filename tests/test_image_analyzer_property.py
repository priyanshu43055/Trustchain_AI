"""Property-based tests for Image Analyzer Tool

Feature: trustchain-product-verification, Property 34: Image Quality Assessment
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from unittest.mock import patch, Mock
from io import BytesIO
from PIL import Image
from src.tools.image_analyzer import ImageAnalyzer
from src.shared.models import ImageAnalysisResult


def create_test_image(width, height):
    """Helper to create a test image with specified dimensions"""
    img = Image.new('RGB', (width, height), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    return img_bytes.getvalue()


# Feature: trustchain-product-verification, Property 34: Image Quality Assessment
@settings(max_examples=100)
@given(
    width=st.integers(min_value=100, max_value=2000),
    height=st.integers(min_value=100, max_value=2000),
)
def test_property_image_quality_assessment(width, height):
    """
    Property 34: Image Quality Assessment
    
    For any product with images having resolution <500x500 pixels or visible watermarks,
    the image analysis tool should flag low quality as a red flag.
    
    Validates: Requirements 2.1
    """
    # Create test image with given dimensions
    image_bytes = create_test_image(width, height)
    
    # Assess image quality
    quality_score, anomalies = ImageAnalyzer.assess_image_quality(image_bytes)
    
    # Property: Quality score should always be between 0.0 and 1.0
    assert 0.0 <= quality_score <= 1.0, \
        f"Quality score {quality_score} is outside valid range [0.0, 1.0]"
    
    # Property: Low resolution images (<500x500) should be flagged
    if width < 500 or height < 500:
        assert any('low_resolution' in a for a in anomalies), \
            f"Low resolution image ({width}x{height}) should be flagged but got anomalies: {anomalies}"
        assert quality_score < 1.0, \
            f"Low resolution image should have reduced quality score, got {quality_score}"
    
    # Property: High resolution images (>=500x500) should not be flagged for low resolution
    if width >= 500 and height >= 500:
        assert not any('low_resolution' in a for a in anomalies), \
            f"High resolution image ({width}x{height}) should not be flagged for low resolution, got: {anomalies}"


@settings(max_examples=100)
@given(
    num_images=st.integers(min_value=0, max_value=5),
    has_watermark=st.booleans(),
    has_stock_indicators=st.booleans(),
)
@patch('src.tools.image_analyzer.ImageAnalyzer.download_image')
@patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3')
@patch('src.tools.image_analyzer.rekognition_client')
def test_property_image_analysis_result_structure(
    mock_rekognition, mock_upload, mock_download,
    num_images, has_watermark, has_stock_indicators
):
    """
    Property: Image analysis should always return a valid ImageAnalysisResult
    with all required fields, regardless of input.
    
    Validates: Requirements 2.1
    """
    # Generate image URLs
    image_urls = [f"https://example.com/image{i}.jpg" for i in range(num_images)]
    
    if num_images > 0:
        # Mock download
        image_bytes = create_test_image(800, 600)
        mock_download.return_value = (image_bytes, 'image/jpeg')
        
        # Mock S3 upload
        mock_upload.return_value = 'products/test/0_hash.jpg'
        
        # Mock Rekognition responses
        mock_rekognition.detect_labels.return_value = {
            'Labels': [
                {'Name': 'Studio Shot' if has_stock_indicators else 'Phone', 'Confidence': 90.0}
            ]
        }
        
        watermark_text = 'WATERMARK' if has_watermark else 'iPhone 13'
        mock_rekognition.detect_text.return_value = {
            'TextDetections': [
                {
                    'Type': 'LINE',
                    'DetectedText': watermark_text,
                    'Confidence': 95.0
                }
            ]
        }
    
    # Analyze images
    result = ImageAnalyzer.analyze_images(image_urls, 'test_product', 'electronics')
    
    # Property: Result should always be an ImageAnalysisResult
    assert isinstance(result, ImageAnalysisResult), \
        f"Result should be ImageAnalysisResult, got {type(result)}"
    
    # Property: Quality score should be in valid range [0.0, 1.0]
    assert 0.0 <= result.quality_score <= 1.0, \
        f"Quality score {result.quality_score} is outside valid range"
    
    # Property: Confidence should be in valid range [0.0, 1.0]
    assert 0.0 <= result.confidence <= 1.0, \
        f"Confidence {result.confidence} is outside valid range"
    
    # Property: Image count should match processed images
    assert result.image_count == min(num_images, 5), \
        f"Image count {result.image_count} doesn't match expected {min(num_images, 5)}"
    
    # Property: All list fields should be lists
    assert isinstance(result.logos_detected, list), "logos_detected should be a list"
    assert isinstance(result.anomalies, list), "anomalies should be a list"
    assert isinstance(result.text_in_images, list), "text_in_images should be a list"
    
    # Property: Boolean fields should be booleans
    assert isinstance(result.watermark_detected, bool), "watermark_detected should be boolean"
    assert isinstance(result.stock_photo_indicators, bool), "stock_photo_indicators should be boolean"
    
    # Property: If watermark detected, it should be flagged
    if num_images > 0 and has_watermark:
        assert result.watermark_detected is True, \
            "Watermark should be detected when present"
        assert 'watermark_detected' in result.anomalies, \
            "Watermark should be in anomalies list"
    
    # Property: If stock indicators detected, it should be flagged
    if num_images > 0 and has_stock_indicators:
        assert result.stock_photo_indicators is True, \
            "Stock photo indicators should be detected when present"


@settings(max_examples=100)
@given(
    image_count=st.integers(min_value=2, max_value=5),
    quality_variance=st.floats(min_value=0.0, max_value=0.6),
)
@patch('src.tools.image_analyzer.ImageAnalyzer.download_image')
@patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3')
@patch('src.tools.image_analyzer.rekognition_client')
def test_property_image_consistency_detection(
    mock_rekognition, mock_upload, mock_download,
    image_count, quality_variance
):
    """
    Property: When multiple images have significantly different quality levels,
    the analyzer should detect inconsistency.
    
    Validates: Requirements 2.1
    """
    # Create images with varying quality
    image_urls = [f"https://example.com/image{i}.jpg" for i in range(image_count)]
    
    # Mock download to return images with different resolutions
    def mock_download_side_effect(url):
        idx = int(url.split('image')[1].split('.')[0])
        # Create images with varying quality based on quality_variance
        if idx == 0:
            # First image is high quality
            return (create_test_image(800, 600), 'image/jpeg')
        else:
            # Other images have quality based on variance
            # If variance is high, make them low quality
            if quality_variance > 0.4:
                return (create_test_image(300, 200), 'image/jpeg')
            else:
                return (create_test_image(750, 550), 'image/jpeg')
    
    mock_download.side_effect = mock_download_side_effect
    mock_upload.return_value = 'products/test/0_hash.jpg'
    
    # Mock Rekognition responses
    mock_rekognition.detect_labels.return_value = {'Labels': []}
    mock_rekognition.detect_text.return_value = {'TextDetections': []}
    
    # Analyze images
    result = ImageAnalyzer.analyze_images(image_urls, 'test_product')
    
    # Property: If quality variance is high (>0.4), inconsistency should be detected
    if quality_variance > 0.4:
        assert any('inconsistent' in a for a in result.anomalies), \
            f"High quality variance ({quality_variance}) should be detected as inconsistency"
    
    # Property: Result should always have valid structure
    assert isinstance(result, ImageAnalysisResult)
    assert 0.0 <= result.quality_score <= 1.0
    assert result.image_count == image_count


@settings(max_examples=100)
@given(
    width=st.integers(min_value=100, max_value=2000),
    height=st.integers(min_value=100, max_value=2000),
)
def test_property_aspect_ratio_detection(width, height):
    """
    Property: Images with extreme aspect ratios (>3:1 or <1:3) should be flagged
    as having unusual aspect ratios.
    
    Validates: Requirements 2.1
    """
    # Avoid division by zero
    assume(height > 0)
    
    # Create test image
    image_bytes = create_test_image(width, height)
    
    # Assess image quality
    quality_score, anomalies = ImageAnalyzer.assess_image_quality(image_bytes)
    
    # Calculate aspect ratio
    aspect_ratio = width / height
    
    # Property: Extreme aspect ratios should be flagged
    if aspect_ratio > 3.0 or aspect_ratio < 0.33:
        assert any('unusual_aspect_ratio' in a for a in anomalies), \
            f"Extreme aspect ratio {aspect_ratio:.2f} ({width}x{height}) should be flagged"
    
    # Property: Normal aspect ratios should not be flagged for this issue
    if 0.33 <= aspect_ratio <= 3.0:
        assert not any('unusual_aspect_ratio' in a for a in anomalies), \
            f"Normal aspect ratio {aspect_ratio:.2f} should not be flagged for unusual aspect ratio"


@settings(max_examples=100)
@given(
    low_quality_count=st.integers(min_value=0, max_value=5),
    total_count=st.integers(min_value=1, max_value=5),
)
def test_property_low_quality_count_accuracy(low_quality_count, total_count):
    """
    Property: The low_quality_count in the result should accurately reflect
    the number of images with quality_score < 0.6.
    
    Validates: Requirements 2.1
    """
    # Ensure low_quality_count doesn't exceed total_count
    assume(low_quality_count <= total_count)
    
    # Create mock images with controlled quality
    with patch('src.tools.image_analyzer.ImageAnalyzer.download_image') as mock_download, \
         patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3') as mock_upload, \
         patch('src.tools.image_analyzer.rekognition_client') as mock_rekognition:
        
        # Generate image URLs
        image_urls = [f"https://example.com/image{i}.jpg" for i in range(total_count)]
        
        # Mock download to return images with controlled quality
        def mock_download_side_effect(url):
            idx = int(url.split('image')[1].split('.')[0])
            # First low_quality_count images are low quality
            if idx < low_quality_count:
                return (create_test_image(300, 200), 'image/jpeg')
            else:
                return (create_test_image(800, 600), 'image/jpeg')
        
        mock_download.side_effect = mock_download_side_effect
        mock_upload.return_value = 'products/test/0_hash.jpg'
        
        # Mock Rekognition responses
        mock_rekognition.detect_labels.return_value = {'Labels': []}
        mock_rekognition.detect_text.return_value = {'TextDetections': []}
        
        # Analyze images
        result = ImageAnalyzer.analyze_images(image_urls, 'test_product')
        
        # Property: low_quality_count should match the number of low quality images
        assert result.low_quality_count == low_quality_count, \
            f"Expected {low_quality_count} low quality images, got {result.low_quality_count}"
        
        # Property: If all images are low quality, quality score should be low
        if low_quality_count == total_count:
            assert result.quality_score < 0.7, \
                f"All images are low quality, but quality_score is {result.quality_score}"
        
        # Property: If no images are low quality, quality score should be higher
        if low_quality_count == 0:
            assert result.quality_score >= 0.7, \
                f"No images are low quality, but quality_score is {result.quality_score}"
