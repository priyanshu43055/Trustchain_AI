"""Image Analyzer Tool - Analyzes product images for authenticity indicators using AWS Rekognition"""

import os
import hashlib
import logging
from typing import List, Dict, Tuple
from io import BytesIO
from urllib.parse import urlparse
import boto3
import requests
from PIL import Image
from src.shared.models import ImageAnalysisResult
from src.shared.config import PRODUCT_IMAGES_BUCKET, AWS_REGION

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
s3_client = boto3.client('s3', region_name=AWS_REGION)
rekognition_client = boto3.client('rekognition', region_name=AWS_REGION)


class ImageAnalyzer:
    """Analyzer for product images using AWS Rekognition and quality checks"""
    
    # Minimum acceptable image dimensions
    MIN_WIDTH = 500
    MIN_HEIGHT = 500
    
    # Watermark indicators (common text patterns)
    WATERMARK_KEYWORDS = [
        'watermark', 'sample', 'preview', 'demo', 'stock photo',
        'shutterstock', 'getty', 'istockphoto', 'dreamstime',
        'alamy', 'depositphotos', 'adobe stock'
    ]
    
    # Stock photo indicators (labels from Rekognition)
    STOCK_PHOTO_LABELS = [
        'Studio Shot', 'White Background', 'Isolated', 'Cut Out'
    ]
    
    @staticmethod
    def download_image(image_url: str, timeout: int = 5) -> Tuple[bytes, str]:
        """
        Download image from URL
        
        Args:
            image_url: URL of the image to download
            timeout: Request timeout in seconds
            
        Returns:
            Tuple of (image_bytes, content_type)
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(image_url, timeout=timeout, headers=headers, stream=True)
            response.raise_for_status()
            
            # Read image content
            image_bytes = response.content
            content_type = response.headers.get('Content-Type', 'image/jpeg')
            
            return image_bytes, content_type
        
        except Exception as e:
            logger.error(f"Failed to download image from {image_url}: {str(e)}")
            raise
    
    @staticmethod
    def upload_to_s3(image_bytes: bytes, product_id: str, image_index: int) -> str:
        """
        Upload image to S3 bucket
        
        Args:
            image_bytes: Image data as bytes
            product_id: Product identifier
            image_index: Index of the image (for multiple images)
            
        Returns:
            S3 key of uploaded image
        """
        try:
            # Generate unique key using hash
            image_hash = hashlib.md5(image_bytes).hexdigest()
            s3_key = f"products/{product_id}/{image_index}_{image_hash}.jpg"
            
            # Upload to S3
            s3_client.put_object(
                Bucket=PRODUCT_IMAGES_BUCKET,
                Key=s3_key,
                Body=image_bytes,
                ContentType='image/jpeg'
            )
            
            logger.info(f"Uploaded image to S3: {s3_key}")
            return s3_key
        
        except Exception as e:
            logger.error(f"Failed to upload image to S3: {str(e)}")
            raise
    
    @staticmethod
    def assess_image_quality(image_bytes: bytes) -> Tuple[float, List[str]]:
        """
        Assess image quality (resolution, compression artifacts)
        
        Args:
            image_bytes: Image data as bytes
            
        Returns:
            Tuple of (quality_score, anomalies_list)
        """
        anomalies = []
        quality_score = 1.0
        
        try:
            # Open image with PIL
            image = Image.open(BytesIO(image_bytes))
            width, height = image.size
            
            # Check resolution
            if width < ImageAnalyzer.MIN_WIDTH or height < ImageAnalyzer.MIN_HEIGHT:
                anomalies.append(f"low_resolution_{width}x{height}")
                quality_score -= 0.3
            
            # Check aspect ratio (extreme ratios might indicate cropped/manipulated images)
            aspect_ratio = width / height if height > 0 else 1
            if aspect_ratio > 3 or aspect_ratio < 0.33:
                anomalies.append(f"unusual_aspect_ratio_{aspect_ratio:.2f}")
                quality_score -= 0.1
            
            # Check file size vs resolution (detect heavy compression)
            file_size = len(image_bytes)
            pixels = width * height
            bytes_per_pixel = file_size / pixels if pixels > 0 else 0
            
            # Typical JPEG: 0.5-2 bytes per pixel. Very low indicates heavy compression
            if bytes_per_pixel < 0.3:
                anomalies.append("heavy_compression")
                quality_score -= 0.2
            
            # Ensure quality score is in valid range
            quality_score = max(0.0, min(1.0, quality_score))
            
            return quality_score, anomalies
        
        except Exception as e:
            logger.error(f"Failed to assess image quality: {str(e)}")
            return 0.5, ["quality_assessment_failed"]
    
    @staticmethod
    def detect_labels_and_logos(image_bytes: bytes) -> Tuple[List[str], List[str], bool]:
        """
        Use Rekognition to detect labels and logos
        
        Args:
            image_bytes: Image data as bytes
            
        Returns:
            Tuple of (detected_labels, detected_logos, has_stock_indicators)
        """
        try:
            # Call Rekognition DetectLabels
            response = rekognition_client.detect_labels(
                Image={'Bytes': image_bytes},
                MaxLabels=20,
                MinConfidence=70
            )
            
            detected_labels = []
            detected_logos = []
            has_stock_indicators = False
            
            # Process labels
            for label in response.get('Labels', []):
                label_name = label['Name']
                confidence = label['Confidence']
                
                detected_labels.append(f"{label_name}_{confidence:.0f}%")
                
                # Check for stock photo indicators
                if label_name in ImageAnalyzer.STOCK_PHOTO_LABELS:
                    has_stock_indicators = True
                
                # Check for brand/logo labels
                if 'Logo' in label_name or 'Brand' in label_name:
                    detected_logos.append(label_name)
            
            return detected_labels, detected_logos, has_stock_indicators
        
        except Exception as e:
            logger.error(f"Failed to detect labels: {str(e)}")
            return [], [], False
    
    @staticmethod
    def detect_text_in_image(image_bytes: bytes) -> Tuple[List[str], bool]:
        """
        Use Rekognition to detect text in images
        
        Args:
            image_bytes: Image data as bytes
            
        Returns:
            Tuple of (detected_text_list, has_watermark)
        """
        try:
            # Call Rekognition DetectText
            response = rekognition_client.detect_text(
                Image={'Bytes': image_bytes}
            )
            
            detected_text = []
            has_watermark = False
            
            # Process detected text
            for text_detection in response.get('TextDetections', []):
                if text_detection['Type'] == 'LINE':
                    text = text_detection['DetectedText']
                    confidence = text_detection['Confidence']
                    
                    if confidence > 80:
                        detected_text.append(text)
                        
                        # Check for watermark keywords
                        text_lower = text.lower()
                        for keyword in ImageAnalyzer.WATERMARK_KEYWORDS:
                            if keyword in text_lower:
                                has_watermark = True
                                break
            
            return detected_text, has_watermark
        
        except Exception as e:
            logger.error(f"Failed to detect text: {str(e)}")
            return [], False
    
    @staticmethod
    def compare_images_consistency(image_data_list: List[bytes]) -> List[str]:
        """
        Compare multiple images for consistency
        
        Args:
            image_data_list: List of image bytes
            
        Returns:
            List of inconsistency anomalies
        """
        anomalies = []
        
        if len(image_data_list) < 2:
            return anomalies
        
        try:
            # Check if images have vastly different quality levels
            quality_scores = []
            for image_bytes in image_data_list:
                quality_score, _ = ImageAnalyzer.assess_image_quality(image_bytes)
                quality_scores.append(quality_score)
            
            # If quality varies significantly, flag it
            if len(quality_scores) > 1:
                quality_range = max(quality_scores) - min(quality_scores)
                if quality_range > 0.4:
                    anomalies.append("inconsistent_image_quality")
            
            # Check if images have vastly different sizes
            sizes = []
            for image_bytes in image_data_list:
                try:
                    image = Image.open(BytesIO(image_bytes))
                    sizes.append(image.size)
                except:
                    pass
            
            if len(sizes) > 1:
                widths = [s[0] for s in sizes]
                heights = [s[1] for s in sizes]
                
                width_range = max(widths) - min(widths)
                height_range = max(heights) - min(heights)
                
                # If size varies by more than 50%, flag it
                if width_range > max(widths) * 0.5 or height_range > max(heights) * 0.5:
                    anomalies.append("inconsistent_image_dimensions")
        
        except Exception as e:
            logger.error(f"Failed to compare images: {str(e)}")
        
        return anomalies
    
    @staticmethod
    def analyze_images(image_urls: List[str], product_id: str, product_category: str = None) -> ImageAnalysisResult:
        """
        Analyze product images using AWS Rekognition
        
        Args:
            image_urls: List of product image URLs
            product_id: Product identifier for S3 storage
            product_category: Category for context (optional)
            
        Returns:
            ImageAnalysisResult with quality score, detected logos, anomalies
        """
        if not image_urls:
            return ImageAnalysisResult(
                quality_score=0.0,
                logos_detected=[],
                anomalies=["no_images_provided"],
                confidence=1.0,
                text_in_images=[],
                image_count=0,
                low_quality_count=0,
                watermark_detected=False,
                stock_photo_indicators=False
            )
        
        all_anomalies = []
        all_logos = []
        all_text = []
        quality_scores = []
        image_data_list = []
        low_quality_count = 0
        watermark_detected = False
        stock_photo_indicators = False
        
        # Process each image
        for idx, image_url in enumerate(image_urls[:5]):  # Limit to 5 images to control costs
            try:
                logger.info(f"Processing image {idx + 1}/{len(image_urls)}: {image_url}")
                
                # Download image
                image_bytes, content_type = ImageAnalyzer.download_image(image_url)
                image_data_list.append(image_bytes)
                
                # Upload to S3
                try:
                    ImageAnalyzer.upload_to_s3(image_bytes, product_id, idx)
                except Exception as e:
                    logger.warning(f"Failed to upload image to S3: {str(e)}")
                    # Continue processing even if S3 upload fails
                
                # Assess image quality
                quality_score, quality_anomalies = ImageAnalyzer.assess_image_quality(image_bytes)
                quality_scores.append(quality_score)
                all_anomalies.extend(quality_anomalies)
                
                if quality_score < 0.6:
                    low_quality_count += 1
                
                # Detect labels and logos
                labels, logos, has_stock = ImageAnalyzer.detect_labels_and_logos(image_bytes)
                all_logos.extend(logos)
                
                if has_stock:
                    stock_photo_indicators = True
                    all_anomalies.append("stock_photo_indicators")
                
                # Detect text in image
                text_list, has_watermark = ImageAnalyzer.detect_text_in_image(image_bytes)
                all_text.extend(text_list)
                
                if has_watermark:
                    watermark_detected = True
                    all_anomalies.append("watermark_detected")
            
            except Exception as e:
                logger.error(f"Failed to process image {idx}: {str(e)}")
                all_anomalies.append(f"image_{idx}_processing_failed")
        
        # Compare images for consistency
        if len(image_data_list) > 1:
            consistency_anomalies = ImageAnalyzer.compare_images_consistency(image_data_list)
            all_anomalies.extend(consistency_anomalies)
        
        # Calculate overall quality score
        if quality_scores:
            avg_quality_score = sum(quality_scores) / len(quality_scores)
        else:
            avg_quality_score = 0.0
        
        # Adjust quality score based on anomalies
        if watermark_detected:
            avg_quality_score *= 0.7
        if stock_photo_indicators:
            avg_quality_score *= 0.9
        
        # Calculate confidence based on number of images processed
        confidence = min(1.0, len(image_data_list) / 3.0)  # Full confidence with 3+ images
        
        # Remove duplicates from lists
        all_anomalies = list(set(all_anomalies))
        all_logos = list(set(all_logos))
        all_text = list(set(all_text))
        
        return ImageAnalysisResult(
            quality_score=round(avg_quality_score, 2),
            logos_detected=all_logos,
            anomalies=all_anomalies,
            confidence=round(confidence, 2),
            text_in_images=all_text,
            image_count=len(image_data_list),
            low_quality_count=low_quality_count,
            watermark_detected=watermark_detected,
            stock_photo_indicators=stock_photo_indicators
        )


def lambda_handler(event, context):
    """
    AWS Lambda handler for image analysis
    
    Expected event format:
    {
        "image_urls": ["https://example.com/image1.jpg", "https://example.com/image2.jpg"],
        "product_id": "B08XYZ123",
        "product_category": "electronics"
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "quality_score": 0.85,
            "logos_detected": ["Apple", "BIS"],
            "anomalies": [],
            "confidence": 1.0,
            "text_in_images": ["iPhone 13", "Pro"],
            "image_count": 3,
            "low_quality_count": 0,
            "watermark_detected": false,
            "stock_photo_indicators": false
        }
    }
    """
    try:
        # Extract parameters from event
        image_urls = event.get('image_urls', [])
        product_id = event.get('product_id', 'unknown')
        product_category = event.get('product_category')
        
        # Validate inputs
        if not image_urls:
            return {
                'statusCode': 400,
                'body': {
                    'error': 'No image URLs provided'
                }
            }
        
        # Analyze images
        result = ImageAnalyzer.analyze_images(image_urls, product_id, product_category)
        
        # Return response
        return {
            'statusCode': 200,
            'body': result.to_dict()
        }
    
    except Exception as e:
        logger.error(f"Lambda handler error: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': {
                'error': f"Internal error: {str(e)}"
            }
        }
