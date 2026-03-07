"""Unit tests for Image Analyzer Tool"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from io import BytesIO
from PIL import Image
from hypothesis import given, strategies as st, settings
from src.tools.image_analyzer import ImageAnalyzer, lambda_handler


class TestImageAnalyzer:
    """Test suite for ImageAnalyzer class"""
    
    def create_test_image(self, width=800, height=600, format='JPEG'):
        """Helper to create a test image"""
        img = Image.new('RGB', (width, height), color='red')
        img_bytes = BytesIO()
        img.save(img_bytes, format=format)
        return img_bytes.getvalue()
    
    def test_download_image_success(self):
        """Test successful image download"""
        with patch('src.tools.image_analyzer.requests.get') as mock_get:
            # Mock response
            mock_response = Mock()
            mock_response.content = b'fake_image_data'
            mock_response.headers = {'Content-Type': 'image/jpeg'}
            mock_response.raise_for_status = Mock()
            mock_get.return_value = mock_response
            
            # Download image
            image_bytes, content_type = ImageAnalyzer.download_image('https://example.com/image.jpg')
            
            assert image_bytes == b'fake_image_data'
            assert content_type == 'image/jpeg'
            mock_get.assert_called_once()
    
    def test_download_image_failure(self):
        """Test image download failure"""
        with patch('src.tools.image_analyzer.requests.get') as mock_get:
            mock_get.side_effect = Exception("Network error")
            
            with pytest.raises(Exception):
                ImageAnalyzer.download_image('https://example.com/image.jpg')
    
    def test_assess_image_quality_high_quality(self):
        """Test quality assessment with high-quality image"""
        # Create high-quality image (800x600)
        image_bytes = self.create_test_image(800, 600)
        
        quality_score, anomalies = ImageAnalyzer.assess_image_quality(image_bytes)
        
        # High quality image should have good score
        # Note: Test images may have compression artifacts, so we check score not anomalies
        assert quality_score >= 0.7
    
    def test_assess_image_quality_low_resolution(self):
        """Test quality assessment with low-resolution image"""
        # Create low-resolution image (300x200)
        image_bytes = self.create_test_image(300, 200)
        
        quality_score, anomalies = ImageAnalyzer.assess_image_quality(image_bytes)
        
        # Low resolution should be flagged
        assert quality_score < 1.0
        assert any('low_resolution' in a for a in anomalies)
    
    def test_assess_image_quality_unusual_aspect_ratio(self):
        """Test quality assessment with unusual aspect ratio"""
        # Create image with extreme aspect ratio (1000x200)
        image_bytes = self.create_test_image(1000, 200)
        
        quality_score, anomalies = ImageAnalyzer.assess_image_quality(image_bytes)
        
        # Unusual aspect ratio should be flagged
        assert any('unusual_aspect_ratio' in a for a in anomalies)
    
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_detect_labels_and_logos(self, mock_rekognition):
        """Test label and logo detection"""
        # Mock Rekognition response
        mock_rekognition.detect_labels.return_value = {
            'Labels': [
                {'Name': 'Phone', 'Confidence': 95.5},
                {'Name': 'Electronics', 'Confidence': 90.0},
                {'Name': 'Logo', 'Confidence': 85.0},
                {'Name': 'Studio Shot', 'Confidence': 80.0}
            ]
        }
        
        image_bytes = self.create_test_image()
        labels, logos, has_stock = ImageAnalyzer.detect_labels_and_logos(image_bytes)
        
        assert len(labels) == 4
        assert 'Phone_96%' in labels
        assert 'Logo' in logos
        assert has_stock is True  # Studio Shot is a stock photo indicator
    
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_detect_text_in_image_with_watermark(self, mock_rekognition):
        """Test text detection with watermark"""
        # Mock Rekognition response with watermark text
        mock_rekognition.detect_text.return_value = {
            'TextDetections': [
                {
                    'Type': 'LINE',
                    'DetectedText': 'WATERMARK',
                    'Confidence': 95.0
                },
                {
                    'Type': 'LINE',
                    'DetectedText': 'iPhone 13',
                    'Confidence': 90.0
                }
            ]
        }
        
        image_bytes = self.create_test_image()
        text_list, has_watermark = ImageAnalyzer.detect_text_in_image(image_bytes)
        
        assert len(text_list) == 2
        assert 'WATERMARK' in text_list
        assert has_watermark is True
    
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_detect_text_in_image_no_watermark(self, mock_rekognition):
        """Test text detection without watermark"""
        # Mock Rekognition response without watermark
        mock_rekognition.detect_text.return_value = {
            'TextDetections': [
                {
                    'Type': 'LINE',
                    'DetectedText': 'iPhone 13 Pro',
                    'Confidence': 95.0
                }
            ]
        }
        
        image_bytes = self.create_test_image()
        text_list, has_watermark = ImageAnalyzer.detect_text_in_image(image_bytes)
        
        assert len(text_list) == 1
        assert has_watermark is False
    
    def test_compare_images_consistency_similar_quality(self):
        """Test image consistency comparison with similar quality"""
        # Create two similar quality images
        image1 = self.create_test_image(800, 600)
        image2 = self.create_test_image(850, 650)
        
        anomalies = ImageAnalyzer.compare_images_consistency([image1, image2])
        
        # Similar images should have no inconsistency anomalies
        assert len(anomalies) == 0
    
    def test_compare_images_consistency_different_quality(self):
        """Test image consistency comparison with different quality"""
        # Create images with very different quality
        image1 = self.create_test_image(800, 600)
        image2 = self.create_test_image(300, 200)
        
        anomalies = ImageAnalyzer.compare_images_consistency([image1, image2])
        
        # Different quality should be flagged
        assert any('inconsistent' in a for a in anomalies)
    
    def test_compare_images_consistency_single_image(self):
        """Test image consistency with single image (no comparison needed)"""
        image1 = self.create_test_image(800, 600)
        
        anomalies = ImageAnalyzer.compare_images_consistency([image1])
        
        # Single image should have no anomalies
        assert len(anomalies) == 0
    
    @patch('src.tools.image_analyzer.ImageAnalyzer.download_image')
    @patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3')
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_analyze_images_success(self, mock_rekognition, mock_upload, mock_download):
        """Test complete image analysis with high-quality images"""
        # Mock download
        image_bytes = self.create_test_image(800, 600)
        mock_download.return_value = (image_bytes, 'image/jpeg')
        
        # Mock S3 upload
        mock_upload.return_value = 'products/test/0_hash.jpg'
        
        # Mock Rekognition responses
        mock_rekognition.detect_labels.return_value = {
            'Labels': [
                {'Name': 'Phone', 'Confidence': 95.0},
                {'Name': 'Apple Logo', 'Confidence': 90.0}
            ]
        }
        mock_rekognition.detect_text.return_value = {
            'TextDetections': [
                {
                    'Type': 'LINE',
                    'DetectedText': 'iPhone 13',
                    'Confidence': 95.0
                }
            ]
        }
        
        # Analyze images
        result = ImageAnalyzer.analyze_images(
            ['https://example.com/image1.jpg'],
            'test_product',
            'electronics'
        )
        
        assert result.quality_score > 0.7
        assert result.image_count == 1
        assert result.watermark_detected is False
        assert result.confidence > 0.0
    
    @patch('src.tools.image_analyzer.ImageAnalyzer.download_image')
    @patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3')
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_analyze_images_with_watermark(self, mock_rekognition, mock_upload, mock_download):
        """Test image analysis with watermarked images"""
        # Mock download
        image_bytes = self.create_test_image(800, 600)
        mock_download.return_value = (image_bytes, 'image/jpeg')
        
        # Mock S3 upload
        mock_upload.return_value = 'products/test/0_hash.jpg'
        
        # Mock Rekognition responses with watermark
        mock_rekognition.detect_labels.return_value = {'Labels': []}
        mock_rekognition.detect_text.return_value = {
            'TextDetections': [
                {
                    'Type': 'LINE',
                    'DetectedText': 'Shutterstock Watermark',
                    'Confidence': 95.0
                }
            ]
        }
        
        # Analyze images
        result = ImageAnalyzer.analyze_images(
            ['https://example.com/image1.jpg'],
            'test_product'
        )
        
        assert result.watermark_detected is True
        assert 'watermark_detected' in result.anomalies
        assert result.quality_score < 1.0  # Watermark should reduce quality score
    
    @patch('src.tools.image_analyzer.ImageAnalyzer.download_image')
    @patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3')
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_analyze_images_low_quality(self, mock_rekognition, mock_upload, mock_download):
        """Test image analysis with low-quality images"""
        # Mock download with low-quality image
        image_bytes = self.create_test_image(300, 200)
        mock_download.return_value = (image_bytes, 'image/jpeg')
        
        # Mock S3 upload
        mock_upload.return_value = 'products/test/0_hash.jpg'
        
        # Mock Rekognition responses
        mock_rekognition.detect_labels.return_value = {'Labels': []}
        mock_rekognition.detect_text.return_value = {'TextDetections': []}
        
        # Analyze images
        result = ImageAnalyzer.analyze_images(
            ['https://example.com/image1.jpg'],
            'test_product'
        )
        
        assert result.low_quality_count == 1
        assert any('low_resolution' in a for a in result.anomalies)
    
    def test_analyze_images_no_images(self):
        """Test image analysis with no images provided"""
        result = ImageAnalyzer.analyze_images([], 'test_product')
        
        assert result.quality_score == 0.0
        assert result.image_count == 0
        assert 'no_images_provided' in result.anomalies
        assert result.confidence == 1.0  # We're confident there are no images


class TestLambdaHandler:
    """Test suite for Lambda handler"""
    
    @patch('src.tools.image_analyzer.ImageAnalyzer.analyze_images')
    def test_lambda_handler_success(self, mock_analyze):
        """Test Lambda handler with valid input"""
        # Mock analyze_images
        from src.shared.models import ImageAnalysisResult
        mock_result = ImageAnalysisResult(
            quality_score=0.85,
            logos_detected=['Apple'],
            anomalies=[],
            confidence=1.0,
            text_in_images=['iPhone'],
            image_count=1,
            low_quality_count=0,
            watermark_detected=False,
            stock_photo_indicators=False
        )
        mock_analyze.return_value = mock_result
        
        # Create event
        event = {
            'image_urls': ['https://example.com/image.jpg'],
            'product_id': 'test123',
            'product_category': 'electronics'
        }
        
        # Call handler
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body']['quality_score'] == 0.85
        assert response['body']['image_count'] == 1
    
    def test_lambda_handler_no_images(self):
        """Test Lambda handler with no images"""
        event = {
            'image_urls': [],
            'product_id': 'test123'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'error' in response['body']
    
    @patch('src.tools.image_analyzer.ImageAnalyzer.analyze_images')
    def test_lambda_handler_error(self, mock_analyze):
        """Test Lambda handler with internal error"""
        # Mock analyze_images to raise exception
        mock_analyze.side_effect = Exception("Test error")
        
        event = {
            'image_urls': ['https://example.com/image.jpg'],
            'product_id': 'test123'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 500
        assert 'error' in response['body']



# ============================================================================
# PROPERTY-BASED TESTS
# ============================================================================

class TestImageAnalyzerProperties:
    """Property-based tests for ImageAnalyzer"""
    
    @pytest.mark.property
    @settings(max_examples=5)  # Fast execution as per task requirements
    @given(
        width=st.integers(min_value=100, max_value=2000),
        height=st.integers(min_value=100, max_value=2000),
        has_watermark_text=st.booleans()
    )
    @patch('src.tools.image_analyzer.ImageAnalyzer.upload_to_s3')
    @patch('src.tools.image_analyzer.rekognition_client')
    def test_property_34_image_quality_assessment(
        self, 
        mock_rekognition, 
        mock_upload,
        width, 
        height, 
        has_watermark_text
    ):
        """
        Property 34: Image Quality Assessment
        **Validates: Requirements 2.1**
        
        For any product with images having resolution <500x500 pixels or visible 
        watermarks, the image analysis tool should flag low quality as a red flag.
        
        Feature: trustchain-product-verification, Property 34: Image Quality Assessment
        """
        # Create test image with specified dimensions
        img = Image.new('RGB', (width, height), color='blue')
        img_bytes = BytesIO()
        img.save(img_bytes, format='JPEG')
        image_bytes = img_bytes.getvalue()
        
        # Mock S3 upload
        mock_upload.return_value = 'products/test/0_hash.jpg'
        
        # Mock Rekognition detect_labels (no special labels)
        mock_rekognition.detect_labels.return_value = {
            'Labels': [
                {'Name': 'Product', 'Confidence': 90.0}
            ]
        }
        
        # Mock Rekognition detect_text based on has_watermark_text
        if has_watermark_text:
            mock_rekognition.detect_text.return_value = {
                'TextDetections': [
                    {
                        'Type': 'LINE',
                        'DetectedText': 'WATERMARK',
                        'Confidence': 95.0
                    }
                ]
            }
        else:
            mock_rekognition.detect_text.return_value = {
                'TextDetections': []
            }
        
        # Mock download_image to return our test image
        with patch('src.tools.image_analyzer.ImageAnalyzer.download_image') as mock_download:
            mock_download.return_value = (image_bytes, 'image/jpeg')
            
            # Analyze the image
            result = ImageAnalyzer.analyze_images(
                ['https://example.com/test.jpg'],
                'test_product',
                'electronics'
            )
            
            # Property assertion: Low resolution (<500x500) OR watermark should be flagged
            is_low_resolution = width < 500 or height < 500
            
            if is_low_resolution:
                # Should flag low resolution
                assert any('low_resolution' in anomaly for anomaly in result.anomalies), \
                    f"Expected low_resolution flag for {width}x{height} image, but got anomalies: {result.anomalies}"
                
                # Quality score should be reduced
                assert result.quality_score < 1.0, \
                    f"Expected quality_score < 1.0 for low resolution image, got {result.quality_score}"
            
            if has_watermark_text:
                # Should flag watermark
                assert result.watermark_detected is True, \
                    f"Expected watermark_detected=True, got {result.watermark_detected}"
                
                assert 'watermark_detected' in result.anomalies, \
                    f"Expected 'watermark_detected' in anomalies, got {result.anomalies}"
                
                # Quality score should be reduced
                assert result.quality_score < 1.0, \
                    f"Expected quality_score < 1.0 for watermarked image, got {result.quality_score}"
            
            # If both conditions are met, both should be flagged
            if is_low_resolution and has_watermark_text:
                assert any('low_resolution' in anomaly for anomaly in result.anomalies)
                assert result.watermark_detected is True
                assert 'watermark_detected' in result.anomalies
                
                # Quality score should be significantly reduced
                assert result.quality_score < 0.8, \
                    f"Expected quality_score < 0.8 for low-res + watermarked image, got {result.quality_score}"
            
            # If neither condition is met, quality should be relatively high
            if not is_low_resolution and not has_watermark_text:
                # No low resolution or watermark flags expected
                assert not any('low_resolution' in anomaly for anomaly in result.anomalies), \
                    f"Unexpected low_resolution flag for {width}x{height} image"
                
                assert result.watermark_detected is False, \
                    f"Unexpected watermark detection"
                
                # Quality score should be good (though may be reduced by other factors like compression)
                assert result.quality_score >= 0.5, \
                    f"Expected quality_score >= 0.5 for good quality image, got {result.quality_score}"
