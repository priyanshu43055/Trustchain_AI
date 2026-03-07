"""Pytest configuration and fixtures for TrustChain tests"""

import pytest
import boto3
from moto import mock_aws

# Default table and bucket names for testing
VERIFICATION_RESULTS_TABLE = "verification_results"
SELLER_DATABASE_TABLE = "seller_database"
PRODUCT_DATABASE_TABLE = "product_database"
FRAUD_PATTERNS_TABLE = "fraud_patterns"
PRODUCT_IMAGES_BUCKET = "trustchain-product-images"
TRAINING_DATA_BUCKET = "trustchain-training-data"


@pytest.fixture
def aws_credentials(monkeypatch):
    """Mock AWS credentials for testing"""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SECURITY_TOKEN", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")


@pytest.fixture
def dynamodb_mock(aws_credentials):
    """Mock DynamoDB for testing"""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")

        # Create verification results table
        dynamodb.create_table(
            TableName=VERIFICATION_RESULTS_TABLE,
            KeySchema=[
                {"AttributeName": "request_id", "KeyType": "HASH"},
                {"AttributeName": "timestamp", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "request_id", "AttributeType": "S"},
                {"AttributeName": "timestamp", "AttributeType": "S"},
                {"AttributeName": "url_hash", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "url-index",
                    "KeySchema": [
                        {"AttributeName": "url_hash", "KeyType": "HASH"},
                        {"AttributeName": "timestamp", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        # Create seller database table
        dynamodb.create_table(
            TableName=SELLER_DATABASE_TABLE,
            KeySchema=[
                {"AttributeName": "seller_id", "KeyType": "HASH"},
                {"AttributeName": "platform", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "seller_id", "AttributeType": "S"},
                {"AttributeName": "platform", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        # Create product database table
        dynamodb.create_table(
            TableName=PRODUCT_DATABASE_TABLE,
            KeySchema=[
                {"AttributeName": "product_id", "KeyType": "HASH"},
                {"AttributeName": "platform", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "product_id", "AttributeType": "S"},
                {"AttributeName": "platform", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        # Create fraud patterns table
        dynamodb.create_table(
            TableName=FRAUD_PATTERNS_TABLE,
            KeySchema=[
                {"AttributeName": "pattern_id", "KeyType": "HASH"},
                {"AttributeName": "pattern_type", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "pattern_id", "AttributeType": "S"},
                {"AttributeName": "pattern_type", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        yield dynamodb


@pytest.fixture
def s3_mock(aws_credentials):
    """Mock S3 for testing"""
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")

        # Create product images bucket
        s3.create_bucket(
            Bucket=PRODUCT_IMAGES_BUCKET,
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )

        # Create training data bucket
        s3.create_bucket(
            Bucket=TRAINING_DATA_BUCKET,
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )

        yield s3
