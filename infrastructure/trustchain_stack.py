"""AWS CDK stack definition for TrustChain infrastructure"""

from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_iam as iam,
    aws_logs as logs,
    aws_lambda as lambda_,
)
from constructs import Construct


class TrustChainStack(Stack):
    """Main CDK stack for TrustChain infrastructure"""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ========================================
        # DynamoDB Tables
        # ========================================

        # Verification Results Table
        self.verification_results_table = dynamodb.Table(
            self,
            "VerificationResultsTable",
            table_name="trustchain-verification-results",
            partition_key=dynamodb.Attribute(
                name="request_id", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.AWS_MANAGED,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
            time_to_live_attribute="ttl",  # Auto-delete after 90 days
        )

        # Add GSI for URL lookups
        self.verification_results_table.add_global_secondary_index(
            index_name="url-index",
            partition_key=dynamodb.Attribute(
                name="url_hash", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp", type=dynamodb.AttributeType.STRING
            ),
        )

        # Seller Database Table
        self.seller_database_table = dynamodb.Table(
            self,
            "SellerDatabaseTable",
            table_name="trustchain-seller-database",
            partition_key=dynamodb.Attribute(
                name="seller_id", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="platform", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.AWS_MANAGED,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # Product Database Table
        self.product_database_table = dynamodb.Table(
            self,
            "ProductDatabaseTable",
            table_name="trustchain-product-database",
            partition_key=dynamodb.Attribute(
                name="product_id", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="platform", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.AWS_MANAGED,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # Fraud Patterns Table
        self.fraud_patterns_table = dynamodb.Table(
            self,
            "FraudPatternsTable",
            table_name="trustchain-fraud-patterns",
            partition_key=dynamodb.Attribute(
                name="pattern_id", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="pattern_type", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            encryption=dynamodb.TableEncryption.AWS_MANAGED,
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # ========================================
        # S3 Buckets
        # ========================================

        # Product Images Bucket
        self.product_images_bucket = s3.Bucket(
            self,
            "ProductImagesBucket",
            bucket_name=f"trustchain-product-images-{self.account}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=False,
            removal_policy=RemovalPolicy.RETAIN,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="archive-old-images",
                    enabled=True,
                    transitions=[
                        s3.Transition(
                            storage_class=s3.StorageClass.GLACIER,
                            transition_after=Duration.days(90),
                        )
                    ],
                )
            ],
        )

        # Training Data Bucket
        self.training_data_bucket = s3.Bucket(
            self,
            "TrainingDataBucket",
            bucket_name=f"trustchain-training-data-{self.account}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

        # ========================================
        # IAM Roles for Lambda Functions
        # ========================================

        # Base Lambda execution role
        self.lambda_base_role = iam.Role(
            self,
            "LambdaBaseRole",
            role_name="trustchain-lambda-base-role",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                ),
            ],
        )

        # Agent Orchestrator Role (needs Bedrock access)
        self.agent_orchestrator_role = iam.Role(
            self,
            "AgentOrchestratorRole",
            role_name="trustchain-agent-orchestrator-role",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                ),
            ],
        )

        # Grant Bedrock access
        self.agent_orchestrator_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"
                ],
            )
        )

        # Grant Lambda invocation for tool execution
        self.agent_orchestrator_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["lambda:InvokeFunction"],
                resources=[f"arn:aws:lambda:{self.region}:{self.account}:function:trustchain-*"],
            )
        )

        # Image Analyzer Role (needs Rekognition access)
        self.image_analyzer_role = iam.Role(
            self,
            "ImageAnalyzerRole",
            role_name="trustchain-image-analyzer-role",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                ),
            ],
        )

        # Grant Rekognition access
        self.image_analyzer_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "rekognition:DetectLabels",
                    "rekognition:DetectText",
                    "rekognition:DetectModerationLabels",
                ],
                resources=["*"],
            )
        )

        # Text Analyzer Role (needs Comprehend access)
        self.text_analyzer_role = iam.Role(
            self,
            "TextAnalyzerRole",
            role_name="trustchain-text-analyzer-role",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                ),
            ],
        )

        # Grant Comprehend access
        self.text_analyzer_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "comprehend:DetectSentiment",
                    "comprehend:DetectEntities",
                    "comprehend:ClassifyDocument",
                ],
                resources=["*"],
            )
        )

        # Grant DynamoDB access to all Lambda roles
        for role in [
            self.lambda_base_role,
            self.agent_orchestrator_role,
            self.image_analyzer_role,
            self.text_analyzer_role,
        ]:
            self.verification_results_table.grant_read_write_data(role)
            self.seller_database_table.grant_read_write_data(role)
            self.product_database_table.grant_read_write_data(role)
            self.fraud_patterns_table.grant_read_write_data(role)

        # Grant S3 access to all Lambda roles
        for role in [
            self.lambda_base_role,
            self.agent_orchestrator_role,
            self.image_analyzer_role,
            self.text_analyzer_role,
        ]:
            self.product_images_bucket.grant_read_write(role)
            self.training_data_bucket.grant_read_write(role)

        # ========================================
        # CloudWatch Log Groups
        # ========================================

        # Agent Orchestrator Log Group
        self.agent_orchestrator_log_group = logs.LogGroup(
            self,
            "AgentOrchestratorLogGroup",
            log_group_name="/aws/lambda/trustchain-agent-orchestrator",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # URL Parser Log Group
        self.url_parser_log_group = logs.LogGroup(
            self,
            "UrlParserLogGroup",
            log_group_name="/aws/lambda/trustchain-url-parser",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Web Scraper Log Group
        self.web_scraper_log_group = logs.LogGroup(
            self,
            "WebScraperLogGroup",
            log_group_name="/aws/lambda/trustchain-web-scraper",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Image Analyzer Log Group
        self.image_analyzer_log_group = logs.LogGroup(
            self,
            "ImageAnalyzerLogGroup",
            log_group_name="/aws/lambda/trustchain-image-analyzer",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Text Analyzer Log Group
        self.text_analyzer_log_group = logs.LogGroup(
            self,
            "TextAnalyzerLogGroup",
            log_group_name="/aws/lambda/trustchain-text-analyzer",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Price Checker Log Group
        self.price_checker_log_group = logs.LogGroup(
            self,
            "PriceCheckerLogGroup",
            log_group_name="/aws/lambda/trustchain-price-checker",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Seller Analyzer Log Group
        self.seller_analyzer_log_group = logs.LogGroup(
            self,
            "SellerAnalyzerLogGroup",
            log_group_name="/aws/lambda/trustchain-seller-analyzer",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Cross-Platform Search Log Group
        self.cross_platform_search_log_group = logs.LogGroup(
            self,
            "CrossPlatformSearchLogGroup",
            log_group_name="/aws/lambda/trustchain-cross-platform-search",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Govt Data Verifier Log Group
        self.govt_data_verifier_log_group = logs.LogGroup(
            self,
            "GovtDataVerifierLogGroup",
            log_group_name="/aws/lambda/trustchain-govt-data-verifier",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Score Aggregator Log Group
        self.score_aggregator_log_group = logs.LogGroup(
            self,
            "ScoreAggregatorLogGroup",
            log_group_name="/aws/lambda/trustchain-score-aggregator",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # ========================================
        # Lambda Functions
        # ========================================

        # Agent Orchestrator Lambda
        self.agent_orchestrator_lambda = lambda_.Function(
            self,
            "AgentOrchestratorLambda",
            function_name="trustchain-agent-orchestrator",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="src.agent.orchestrator.lambda_handler",
            code=lambda_.Code.from_asset("../"),
            role=self.agent_orchestrator_role,
            timeout=Duration.seconds(30),
            memory_size=512,
            environment={
                "AWS_REGION": self.region,
                "AWS_ACCOUNT_ID": self.account,
                "VERIFICATION_RESULTS_TABLE": self.verification_results_table.table_name,
                "SELLER_DATABASE_TABLE": self.seller_database_table.table_name,
                "PRODUCT_DATABASE_TABLE": self.product_database_table.table_name,
                "FRAUD_PATTERNS_TABLE": self.fraud_patterns_table.table_name,
                "PRODUCT_IMAGES_BUCKET": self.product_images_bucket.bucket_name,
            },
        )

        # ========================================
        # API Gateway
        # ========================================

        from aws_cdk import (
            aws_apigateway as apigateway,
        )

        # Create API Gateway
        self.api = apigateway.RestApi(
            self,
            "TrustChainApi",
            rest_api_name="TrustChain Verification API",
            description="API for TrustChain product verification",
            deploy_options=apigateway.StageOptions(
                stage_name="v1",
                throttling_rate_limit=1000,
                throttling_burst_limit=2000,
                logging_level=apigateway.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True,
            ),
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,
                allow_methods=apigateway.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "X-Api-Key", "Authorization"],
            ),
        )

        # Create API key for authentication
        self.api_key = apigateway.ApiKey(
            self,
            "TrustChainApiKey",
            api_key_name="trustchain-api-key",
            description="API key for TrustChain verification API",
        )

        # Create usage plan
        self.usage_plan = apigateway.UsagePlan(
            self,
            "TrustChainUsagePlan",
            name="TrustChain Standard Plan",
            description="Standard usage plan for TrustChain API",
            throttle=apigateway.ThrottleSettings(
                rate_limit=1000,
                burst_limit=2000,
            ),
            quota=apigateway.QuotaSettings(
                limit=100000,
                period=apigateway.Period.MONTH,
            ),
        )

        # Associate API key with usage plan
        self.usage_plan.add_api_key(self.api_key)
        self.usage_plan.add_api_stage(
            stage=self.api.deployment_stage,
        )

        # Create /api resource
        api_resource = self.api.root.add_resource("api")
        
        # Create /api/v1 resource
        v1_resource = api_resource.add_resource("v1")
        
        # Create /api/v1/verify resource
        verify_resource = v1_resource.add_resource("verify")

        # Create request validator
        request_validator = apigateway.RequestValidator(
            self,
            "VerifyRequestValidator",
            rest_api=self.api,
            request_validator_name="verify-request-validator",
            validate_request_body=True,
            validate_request_parameters=True,
        )

        # Define request model
        request_model = apigateway.Model(
            self,
            "VerifyRequestModel",
            rest_api=self.api,
            content_type="application/json",
            model_name="VerifyRequest",
            schema=apigateway.JsonSchema(
                schema=apigateway.JsonSchemaVersion.DRAFT4,
                title="VerifyRequest",
                type=apigateway.JsonSchemaType.OBJECT,
                properties={
                    "url": apigateway.JsonSchema(
                        type=apigateway.JsonSchemaType.STRING,
                        min_length=1,
                    ),
                    "language": apigateway.JsonSchema(
                        type=apigateway.JsonSchemaType.STRING,
                        enum=["en", "hi"],
                    ),
                },
                required=["url"],
            ),
        )

        # Create Lambda integration
        lambda_integration = apigateway.LambdaIntegration(
            self.agent_orchestrator_lambda,
            proxy=False,
            integration_responses=[
                apigateway.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'",
                    },
                ),
                apigateway.IntegrationResponse(
                    status_code="400",
                    selection_pattern=".*Invalid.*",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'",
                    },
                ),
                apigateway.IntegrationResponse(
                    status_code="500",
                    selection_pattern=".*Error.*",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'",
                    },
                ),
            ],
        )

        # Add POST method to /api/v1/verify
        verify_resource.add_method(
            "POST",
            lambda_integration,
            api_key_required=True,
            request_validator=request_validator,
            request_models={
                "application/json": request_model,
            },
            method_responses=[
                apigateway.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True,
                    },
                ),
                apigateway.MethodResponse(
                    status_code="400",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True,
                    },
                ),
                apigateway.MethodResponse(
                    status_code="500",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True,
                    },
                ),
            ],
        )
