#!/usr/bin/env python3
"""
Generate TrustChain AWS Architecture Diagram
"""

from diagrams import Diagram, Cluster, Edge
from diagrams.aws.compute import Lambda
from diagrams.aws.network import APIGateway, CloudFront
from diagrams.aws.database import Dynamodb
from diagrams.aws.storage import S3
from diagrams.aws.ml import Rekognition, Comprehend, Sagemaker, SagemakerModel
from diagrams.aws.management import Cloudwatch
from diagrams.aws.security import IAM, SecretsManager
from diagrams.onprem.client import Users, Client
from diagrams.onprem.compute import Server

# Custom attributes for better visualization
graph_attr = {
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
    "splines": "ortho",
    "nodesep": "0.8",
    "ranksep": "1.0"
}

node_attr = {
    "fontsize": "12",
    "height": "1.2",
    "width": "1.2"
}

edge_attr = {
    "fontsize": "10"
}

with Diagram(
    "TrustChain - AI Agent Architecture for Product Verification",
    filename="docs/trustchain-architecture",
    show=False,
    direction="TB",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr
):
    
    # Client Layer
    with Cluster("Client Layer"):
        users = Users("Users")
        web_ui = Client("Web UI\n(React)")
        mobile = Client("Mobile Apps")
        ondc = Client("ONDC\nIntegration")
    
    # CDN Layer
    cdn = CloudFront("CloudFront\nCDN")
    
    # API Gateway
    api_gateway = APIGateway("API Gateway\n/api/v1/verify\nAuth & Rate Limit")
    
    # Orchestration Layer
    with Cluster("AI Agent Orchestration"):
        orchestrator = Lambda("Agent Orchestrator\nLambda")
        bedrock = SagemakerModel("Amazon Bedrock\nClaude 3 Sonnet\nPlanning & Reasoning")
    
    # Verification Tools Layer
    with Cluster("Verification Tools (Lambda Functions)"):
        with Cluster("Data Collection"):
            url_parser = Lambda("URL Parser")
            web_scraper = Lambda("Web Scraper")
        
        with Cluster("AI Analysis"):
            image_analyzer = Lambda("Image\nAnalyzer")
            text_analyzer = Lambda("Text\nAnalyzer")
            price_checker = Lambda("Price\nAnomaly")
        
        with Cluster("Verification"):
            cross_platform = Lambda("Cross-Platform\nSearch")
            govt_verifier = Lambda("Govt Data\nVerifier")
            seller_analyzer = Lambda("Seller\nReputation")
        
        score_aggregator = Lambda("Score\nAggregator")
    
    # AI/ML Services
    with Cluster("AWS AI/ML Services"):
        rekognition = Rekognition("Rekognition\nImage Analysis")
        comprehend = Comprehend("Comprehend\nText Analysis")
        sagemaker = Sagemaker("SageMaker\nAnomaly Detection")
    
    # Data Storage
    with Cluster("Data Storage"):
        with Cluster("DynamoDB Tables"):
            dynamo_results = Dynamodb("verification_results")
            dynamo_sellers = Dynamodb("seller_database")
            dynamo_products = Dynamodb("product_database")
            dynamo_fraud = Dynamodb("fraud_patterns")
        
        with Cluster("S3 Buckets"):
            s3_images = S3("product-images")
            s3_training = S3("training-data")
            s3_ui = S3("web-ui")
    
    # Monitoring & Security
    with Cluster("Monitoring & Security"):
        cloudwatch = Cloudwatch("CloudWatch\nLogs & Metrics")
        iam = IAM("IAM\nRoles")
        secrets = SecretsManager("Secrets Manager\nAPI Keys")
    
    # External Services
    with Cluster("External Integrations"):
        ecommerce = Server("E-commerce\nPlatforms")
        govt_apis = Server("Government\nAPIs")
        price_apis = Server("Price\nAPIs")
    
    # Client to CDN/API Gateway
    users >> web_ui >> cdn >> api_gateway
    users >> mobile >> api_gateway
    users >> ondc >> api_gateway
    
    # API Gateway to Orchestrator
    api_gateway >> orchestrator
    
    # Orchestrator to Bedrock (bidirectional)
    orchestrator >> Edge(label="plan") >> bedrock
    bedrock >> Edge(label="tools") >> orchestrator
    
    # Orchestrator to Tools
    orchestrator >> url_parser
    orchestrator >> web_scraper
    orchestrator >> image_analyzer
    orchestrator >> text_analyzer
    orchestrator >> price_checker
    orchestrator >> cross_platform
    orchestrator >> govt_verifier
    orchestrator >> seller_analyzer
    
    # Tools to AI Services
    image_analyzer >> rekognition
    text_analyzer >> comprehend
    price_checker >> sagemaker
    seller_analyzer >> sagemaker
    
    # Tools to Score Aggregator
    image_analyzer >> score_aggregator
    text_analyzer >> score_aggregator
    price_checker >> score_aggregator
    cross_platform >> score_aggregator
    govt_verifier >> score_aggregator
    seller_analyzer >> score_aggregator
    
    # Score Aggregator back to Orchestrator
    score_aggregator >> orchestrator
    
    # Data Storage connections
    orchestrator >> dynamo_results
    web_scraper >> s3_images
    image_analyzer >> s3_images
    price_checker >> dynamo_products
    seller_analyzer >> dynamo_sellers
    govt_verifier >> dynamo_fraud
    sagemaker >> s3_training
    
    # External integrations
    web_scraper >> ecommerce
    govt_verifier >> govt_apis
    price_checker >> price_apis
    cross_platform >> ecommerce
    
    # Monitoring
    orchestrator >> cloudwatch
    api_gateway >> cloudwatch
    
    # Security
    api_gateway >> iam
    orchestrator >> secrets
    
    # CDN to S3
    cdn >> s3_ui

print("✅ Architecture diagram generated successfully!")
print("📁 File saved as: docs/trustchain-architecture.png")
