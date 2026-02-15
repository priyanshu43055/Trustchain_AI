# Implementation Plan: TrustChain - AI Agent for Fake Product Detection & Seller Verification

## Overview

This implementation plan breaks down the TrustChain AI agent system into discrete, incremental coding tasks. The approach follows a bottom-up strategy: build core tools first, then integrate them into the agent orchestrator, and finally add the UI layer. Each task builds on previous work, ensuring no orphaned code.

The implementation uses:
- **Python 3.11** for all Lambda functions (agent orchestrator and verification tools)
- **JavaScript/React** for the web UI
- **AWS CDK** (Python) for infrastructure as code

## Tasks

- [ ] 1. Set up project structure and AWS infrastructure
  - Create Python project with virtual environment
  - Set up AWS CDK project for infrastructure
  - Define DynamoDB table schemas (verification_results, seller_database, product_database, fraud_patterns)
  - Define S3 bucket structure (product-images, training-data)
  - Create IAM roles for Lambda functions with least privilege
  - Set up CloudWatch log groups
  - _Requirements: 6.1, 6.2, 8.4_

- [ ] 2. Implement URL Parser Tool
  - [ ] 2.1 Create URL parser Lambda function
    - Implement regex patterns for Amazon India, Flipkart, Meesho, Indiamart, ONDC URLs
    - Extract platform type, product ID, seller ID from URLs
    - Implement fallback parsing for unknown formats
    - Return structured URLParseResult
    - _Requirements: 5.1, 5.2_
  
  - [ ]* 2.2 Write property test for URL parser
    - **Property 15: URL Parsing Correctness**
    - **Validates: Requirements 5.1, 5.2**
  
  - [ ]* 2.3 Write unit tests for URL parser
    - Test each platform's URL format
    - Test malformed URLs and error handling
    - Test edge cases (missing IDs, special characters)
    - _Requirements: 5.1, 5.2, 5.4_

- [ ] 3. Implement Web Scraper Tool
  - [ ] 3.1 Create web scraper Lambda function
    - Implement scraping logic using requests + BeautifulSoup
    - Create platform-specific selectors for Amazon, Flipkart, Meesho, Indiamart
    - Extract title, description, price, images, seller info, ratings
    - Implement robots.txt checking
    - Implement rate limiting (max 10 req/min per platform)
    - Handle timeouts (5 second max)
    - Return structured ProductData
    - _Requirements: 5.1, 8.3_
  
  - [ ]* 3.2 Write property test for web scraper
    - **Property 23: Robots.txt Compliance**
    - **Property 24: Rate Limit Enforcement**
    - **Validates: Requirements 8.3**
  
  - [ ]* 3.3 Write unit tests for web scraper
    - Test scraping for each platform (use mocked HTML)
    - Test robots.txt checking
    - Test rate limiting
    - Test timeout handling
    - _Requirements: 5.1, 8.3_

- [ ] 4. Implement Image Analysis Tool
  - [ ] 4.1 Create image analyzer Lambda function
    - Download images from URLs and upload to S3
    - Integrate AWS Rekognition DetectLabels for object detection
    - Integrate AWS Rekognition DetectText for text in images
    - Implement image quality assessment (resolution, compression)
    - Detect watermarks and stock photo indicators
    - Compare multiple images for consistency
    - Return ImageAnalysisResult with quality score, detected logos, anomalies
    - _Requirements: 2.1, 6.2_
  
  - [ ]* 4.2 Write property test for image analyzer
    - **Property 34: Image Quality Assessment**
    - **Validates: Requirements 2.1**
  
  - [ ]* 4.3 Write unit tests for image analyzer
    - Test with high-quality images (should pass)
    - Test with low-quality images (should flag)
    - Test with watermarked images (should flag)
    - Test Rekognition integration (use mocked responses)
    - _Requirements: 2.1_

- [ ] 5. Implement Text Analysis Tool
  - [ ] 5.1 Create text analyzer Lambda function
    - Integrate AWS Comprehend DetectSentiment
    - Integrate AWS Comprehend DetectEntities
    - Implement fraud pattern detection (excessive superlatives, spelling errors, vague descriptions)
    - Check for missing information (no warranty, no return policy)
    - Return TextAnalysisResult with sentiment, entities, fraud indicators
    - _Requirements: 2.2_
  
  - [ ]* 5.2 Write property test for text analyzer
    - **Property 11: Evidence Citation in Explanations** (partial - tests that fraud indicators are detected)
    - **Validates: Requirements 2.2, 4.1**
  
  - [ ]* 5.3 Write unit tests for text analyzer
    - Test with genuine product descriptions (low fraud probability)
    - Test with fraudulent descriptions (high fraud probability)
    - Test Comprehend integration (use mocked responses)
    - Test specific fraud patterns (spelling errors, excessive claims)
    - _Requirements: 2.2_

- [ ] 6. Implement Price Anomaly Detection Tool
  - [ ] 6.1 Create price checker Lambda function
    - Query DynamoDB for historical prices of similar products
    - Calculate market average for category and brand
    - Compute deviation percentage
    - Flag prices >40% below market as high-risk anomalies
    - Return PriceAnalysisResult with anomaly score, market average, explanation
    - _Requirements: 2.3_
  
  - [ ]* 6.2 Write property test for price checker
    - **Property 31: Price Anomaly Detection Threshold**
    - **Validates: Requirements 2.3**
  
  - [ ]* 6.3 Write unit tests for price checker
    - Test with normal prices (no anomaly)
    - Test with prices 50% below market (should flag)
    - Test with missing historical data (should handle gracefully)
    - _Requirements: 2.3_

- [ ] 7. Checkpoint - Ensure core verification tools work
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement Seller Reputation Tool
  - [ ] 8.1 Create seller analyzer Lambda function
    - Check DynamoDB for known fraudulent sellers
    - Analyze account age (flag if <90 days)
    - Analyze review patterns (flag if >95% positive with >50 reviews in 30 days)
    - Check product portfolio diversity
    - Return SellerAnalysisResult with reputation score, red flags
    - _Requirements: 3.1, 3.3, 3.4, 6.3_
  
  - [ ]* 8.2 Write property tests for seller analyzer
    - **Property 32: Seller Account Age Risk Assessment**
    - **Property 33: Review Pattern Anomaly Detection**
    - **Property 19: Fraud Database Lookup**
    - **Validates: Requirements 3.1, 3.3, 6.3**
  
  - [ ]* 8.3 Write unit tests for seller analyzer
    - Test with new seller accounts (should flag)
    - Test with established sellers (should not flag)
    - Test with suspicious review patterns (should flag)
    - Test fraud database lookup
    - _Requirements: 3.1, 3.3, 6.3_

- [ ] 9. Implement Cross-Platform Search Tool
  - [ ] 9.1 Create cross-platform search Lambda function
    - Implement search across multiple platforms using product title
    - Implement image comparison using perceptual hashing
    - Compare seller names across platforms
    - Identify discrepancies (different prices, descriptions, images)
    - Return CrossPlatformResult with matches, consistency score, discrepancies
    - _Requirements: 2.4, 3.2_
  
  - [ ]* 9.2 Write property test for cross-platform search
    - **Property 8: Cross-Platform Consistency Detection**
    - **Validates: Requirements 2.4, 3.2**
  
  - [ ]* 9.3 Write unit tests for cross-platform search
    - Test with consistent product across platforms (high consistency score)
    - Test with inconsistent product (should detect discrepancies)
    - Test image comparison logic
    - _Requirements: 2.4, 3.2_

- [ ] 10. Implement Government Data Verification Tool
  - [ ] 10.1 Create govt data verifier Lambda function
    - Implement FSSAI license verification (API integration or database lookup)
    - Implement BIS certification verification
    - Implement trademark registration verification
    - Implement caching for certification lookups (7-day cache)
    - Handle API unavailability gracefully
    - Return GovtVerificationResult with validity status, warnings
    - _Requirements: 2.5, 10.1, 10.2, 10.3, 10.5_
  
  - [ ]* 10.2 Write property tests for govt data verifier
    - **Property 9: Certification Verification for Regulated Products**
    - **Property 29: Missing Certification Flagging**
    - **Property 30: Certification Cache Utilization**
    - **Validates: Requirements 2.5, 10.1, 10.2, 10.3, 10.4, 10.5**
  
  - [ ]* 10.3 Write unit tests for govt data verifier
    - Test FSSAI verification for food products
    - Test BIS verification for electronics
    - Test trademark verification for branded products
    - Test caching logic
    - Test handling of unavailable APIs
    - _Requirements: 2.5, 10.1, 10.2, 10.3, 10.4, 10.5_

- [ ] 11. Implement Score Aggregation Tool
  - [ ] 11.1 Create score aggregator Lambda function
    - Implement weighted aggregation of verification signals (image 20%, text 15%, price 20%, cross-platform 15%, govt 15%, seller 15%)
    - Adjust weights based on available data
    - Compute confidence score based on data completeness
    - Return TrustScores with product_score, seller_score, confidence
    - _Requirements: 1.4, 2.6, 3.5_
  
  - [ ]* 11.2 Write property tests for score aggregator
    - **Property 4: Trust Score Validity**
    - **Property 7: Score Reflects Evidence Quality**
    - **Validates: Requirements 1.4, 2.6, 3.5**
  
  - [ ]* 11.3 Write unit tests for score aggregator
    - Test with all signals present (high confidence)
    - Test with partial signals (lower confidence)
    - Test that more red flags = lower scores
    - Test score range validation (0-100)
    - _Requirements: 1.4, 2.6, 3.5_

- [ ] 12. Checkpoint - Ensure all verification tools are integrated
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 13. Implement Agent Orchestrator Core
  - [ ] 13.1 Create agent orchestrator Lambda function
    - Set up Amazon Bedrock client for Claude 3 Sonnet
    - Implement agent loop: initialize → plan → execute tools → reason → repeat
    - Implement tool invocation dispatcher (routes to appropriate Lambda functions)
    - Implement state management across tool invocations
    - Implement timeout handling (30 second max for entire verification)
    - Return VerificationResult with scores, explanation, evidence
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_
  
  - [ ]* 13.2 Write property tests for agent orchestrator
    - **Property 1: Platform-Appropriate Tool Selection**
    - **Property 2: LLM Orchestration Invocation**
    - **Property 3: Adaptive Tool Invocation**
    - **Property 5: State Preservation Across Tool Invocations**
    - **Property 6: Graceful Tool Failure Handling**
    - **Property 35: Agent Completion Guarantee**
    - **Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 7.3**
  
  - [ ]* 13.3 Write unit tests for agent orchestrator
    - Test tool invocation logic
    - Test state management
    - Test timeout handling
    - Test tool failure handling
    - Test Bedrock integration (use mocked responses)
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [ ] 14. Implement LLM Prompting and Reasoning
  - [ ] 14.1 Create system prompt template
    - Define agent role and available tools
    - Specify verification strategy and red flags to watch for
    - Define output format for tool invocations
    - Include few-shot examples of verification workflows
    - _Requirements: 1.2, 4.1, 4.2, 4.4, 4.5_
  
  - [ ] 14.2 Implement explanation generation logic
    - Parse LLM output to extract explanation and recommendations
    - Ensure explanations cite specific evidence
    - Implement conflict resolution in explanations
    - Prioritize critical red flags in explanations
    - Generate actionable recommendations based on risk level
    - _Requirements: 4.1, 4.2, 4.4, 4.5_
  
  - [ ]* 14.3 Write property tests for explanation generation
    - **Property 11: Evidence Citation in Explanations**
    - **Property 12: Conflict Resolution in Explanations**
    - **Property 13: Critical Red Flag Prioritization**
    - **Property 14: Actionable Recommendations**
    - **Validates: Requirements 4.1, 4.2, 4.4, 4.5**
  
  - [ ]* 14.4 Write unit tests for explanation generation
    - Test that explanations reference evidence
    - Test conflict resolution logic
    - Test red flag prioritization
    - Test recommendation generation
    - _Requirements: 4.1, 4.2, 4.4, 4.5_

- [ ] 15. Implement Data Persistence Layer
  - [ ] 15.1 Create database helper functions
    - Implement DynamoDB write operations for verification results
    - Implement S3 upload operations for product images
    - Implement fraud database lookup and update operations
    - Implement caching logic (product cache, certification cache)
    - _Requirements: 6.1, 6.2, 6.3, 7.4_
  
  - [ ]* 15.2 Write property tests for data persistence
    - **Property 18: Verification Result Persistence**
    - **Property 21: Cache Utilization**
    - **Property 22: PII Exclusion from Storage**
    - **Validates: Requirements 6.1, 6.2, 7.4, 8.2**
  
  - [ ]* 15.3 Write unit tests for data persistence
    - Test DynamoDB write operations (use mocked DynamoDB)
    - Test S3 upload operations (use mocked S3)
    - Test caching logic
    - Test PII filtering
    - _Requirements: 6.1, 6.2, 7.4, 8.2_

- [ ] 16. Implement API Gateway Integration
  - [ ] 16.1 Create API Gateway endpoint
    - Define POST /api/v1/verify endpoint
    - Implement request validation (URL format, required fields)
    - Implement API key authentication
    - Implement rate limiting (1000 req/min per key)
    - Implement CORS configuration
    - Wire endpoint to agent orchestrator Lambda
    - _Requirements: 8.4_
  
  - [ ] 16.2 Implement error response handling
    - Define error response formats (400, 429, 500)
    - Implement error mapping from Lambda to API Gateway
    - _Requirements: 5.4_
  
  - [ ]* 16.3 Write integration tests for API endpoint
    - Test successful verification flow
    - Test error responses (invalid URL, rate limiting, internal errors)
    - Test authentication
    - _Requirements: 8.4_

- [ ] 17. Checkpoint - Ensure end-to-end verification works
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 18. Implement Multi-Language Support
  - [ ] 18.1 Add language parameter to API and agent
    - Modify API to accept language parameter (en, hi)
    - Pass language preference to LLM orchestrator
    - Update system prompt to generate explanations in requested language
    - _Requirements: 9.5_
  
  - [ ]* 18.2 Write property test for multi-language support
    - **Property 28: Multi-Language Support**
    - **Validates: Requirements 9.5**
  
  - [ ]* 18.3 Write unit tests for multi-language support
    - Test English explanation generation
    - Test Hindi explanation generation
    - _Requirements: 9.5_

- [ ] 19. Implement Risk Level Computation
  - [ ] 19.1 Add risk level calculation
    - Compute risk_level (low/medium/high) based on trust scores
    - High if either score <40, medium if either score 40-70, low if both >70
    - Include risk_level in API response
    - _Requirements: 9.4_
  
  - [ ]* 19.2 Write property test for risk level computation
    - **Property 27: Risk Level Computation**
    - **Validates: Requirements 9.4**
  
  - [ ]* 19.3 Write unit tests for risk level computation
    - Test all risk level thresholds
    - _Requirements: 9.4_

- [ ] 20. Implement Real-Time Status Updates
  - [ ] 20.1 Add status update mechanism
    - Implement WebSocket or Server-Sent Events for status updates
    - Emit status updates from agent orchestrator as tools execute
    - Include tool name and status in updates
    - _Requirements: 9.2_
  
  - [ ]* 20.2 Write property test for status updates
    - **Property 25: Real-Time Status Updates**
    - **Validates: Requirements 9.2**
  
  - [ ]* 20.3 Write unit tests for status updates
    - Test that status updates are emitted
    - Test status update format
    - _Requirements: 9.2_

- [ ] 21. Implement Complete Result Validation
  - [ ] 21.1 Add result validation logic
    - Validate that all required fields are present in VerificationResult
    - Ensure product_trust_score, seller_trust_score, explanation, evidence, red_flags, recommendations are included
    - _Requirements: 9.3_
  
  - [ ]* 21.2 Write property test for complete result fields
    - **Property 26: Complete Result Fields**
    - **Validates: Requirements 9.3**

- [ ] 22. Implement Data Normalization
  - [ ] 22.1 Add data normalization logic
    - Create normalization functions for each platform's data format
    - Ensure consistent field names and types across platforms
    - _Requirements: 5.5_
  
  - [ ]* 22.2 Write property test for data normalization
    - **Property 17: Data Normalization Consistency**
    - **Validates: Requirements 5.5**
  
  - [ ]* 22.3 Write unit tests for data normalization
    - Test normalization for each platform
    - Test that normalized data has consistent structure
    - _Requirements: 5.5_

- [ ] 23. Implement Error Handling and Resilience
  - [ ] 23.1 Add comprehensive error handling
    - Implement retry logic for transient AWS service errors (3 attempts with exponential backoff)
    - Implement graceful degradation (continue with partial results if tools fail)
    - Implement error logging to CloudWatch
    - _Requirements: 1.5, 7.3_
  
  - [ ]* 23.2 Write property test for error handling
    - **Property 20: Timeout Enforcement**
    - **Validates: Requirements 7.3**
  
  - [ ]* 23.3 Write unit tests for error handling
    - Test retry logic
    - Test graceful degradation
    - Test error logging
    - _Requirements: 1.5, 7.3_

- [ ] 24. Checkpoint - Ensure all core features are complete
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 25. Build Web UI
  - [ ] 25.1 Create React application
    - Set up React project with TypeScript
    - Create main verification page with URL input
    - Implement API client to call /api/v1/verify endpoint
    - Display loading state with real-time status updates
    - Display verification results (scores, explanation, evidence, red flags)
    - Implement visual risk indicators (red/yellow/green)
    - Add language selector (English/Hindi)
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_
  
  - [ ]* 25.2 Write UI component tests
    - Test URL input and submission
    - Test result display
    - Test language switching
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_

- [ ] 26. Deploy Infrastructure
  - [ ] 26.1 Deploy AWS infrastructure using CDK
    - Deploy DynamoDB tables
    - Deploy S3 buckets
    - Deploy Lambda functions
    - Deploy API Gateway
    - Set up CloudWatch alarms
    - Configure IAM roles and policies
    - _Requirements: All_
  
  - [ ] 26.2 Deploy Web UI
    - Build React application
    - Deploy to S3 + CloudFront
    - Configure custom domain (optional)
    - _Requirements: 9.1_

- [ ] 27. Implement Monitoring and Logging
  - [ ] 27.1 Set up CloudWatch monitoring
    - Create CloudWatch dashboards for key metrics (request count, error rate, latency)
    - Set up CloudWatch alarms for error thresholds
    - Configure X-Ray tracing for distributed tracing
    - _Requirements: NFR-4, NFR-5_
  
  - [ ] 27.2 Implement comprehensive logging
    - Add structured logging to all Lambda functions
    - Log request IDs, URLs, tool invocations, errors
    - Ensure no PII is logged
    - _Requirements: 8.2, NFR-4_

- [ ] 28. Performance Optimization
  - [ ] 28.1 Optimize Lambda cold starts
    - Minimize Lambda package size
    - Use Lambda layers for shared dependencies
    - Configure provisioned concurrency for critical functions
    - _Requirements: 7.1, NFR-2_
  
  - [ ] 28.2 Implement caching optimizations
    - Verify product cache is working (24-hour cache)
    - Verify certification cache is working (7-day cache)
    - Implement API Gateway caching for frequently verified products
    - _Requirements: 7.4_

- [ ] 29. Security Hardening
  - [ ] 29.1 Implement security best practices
    - Enable DynamoDB encryption at rest
    - Enable S3 bucket encryption
    - Configure API Gateway with TLS 1.3
    - Implement least privilege IAM policies
    - Set up AWS Secrets Manager for API keys
    - _Requirements: 8.1, 8.4_
  
  - [ ] 29.2 Conduct security audit
    - Review IAM policies for least privilege
    - Test API authentication and authorization
    - Verify no hardcoded credentials
    - Test input validation and sanitization
    - _Requirements: 8.1, 8.2, 8.3, 8.4_

- [ ] 30. Final Integration Testing
  - [ ]* 30.1 Run end-to-end integration tests
    - Test complete verification flow for each platform
    - Test with genuine products (should score high)
    - Test with known counterfeit products (should score low)
    - Test error scenarios (invalid URLs, API failures, timeouts)
    - Test multi-language support
    - _Requirements: All_
  
  - [ ]* 30.2 Run load tests
    - Test with 100 concurrent requests
    - Test with 1000 concurrent requests
    - Verify 90% of requests complete within 15 seconds
    - Verify no degradation under load
    - _Requirements: 7.1, 7.2, NFR-2_

- [ ] 31. Final Checkpoint - Production Readiness
  - Ensure all tests pass, ask the user if questions arise.
  - Verify all success criteria are met
  - Prepare for launch

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties (100+ iterations each)
- Unit tests validate specific examples and edge cases
- Integration tests validate end-to-end flows
- The implementation follows a bottom-up approach: tools → orchestrator → API → UI
- All AWS service integrations use boto3 (Python AWS SDK)
- Use hypothesis library for property-based testing in Python
- Use pytest for unit testing in Python
- Use Jest for UI testing in JavaScript/React
- Total estimated implementation time: 6-8 weeks for full production system
