# TrustChain AWS Architecture Diagram (Mermaid)

Copy the code below and paste it into https://mermaid.live to generate a PNG diagram.

```mermaid
graph TB
    subgraph "Client Layer"
        Users[👥 Users]
        WebUI[🌐 Web UI<br/>React SPA]
        Mobile[📱 Mobile Apps]
        ONDC[🏪 ONDC Integration]
    end
    
    CDN[☁️ CloudFront CDN]
    
    subgraph "API Layer"
        API[🚪 API Gateway<br/>POST /api/v1/verify<br/>Auth & Rate Limit]
    end
    
    subgraph "AI Agent Orchestration"
        Orchestrator[⚙️ Agent Orchestrator<br/>Lambda]
        Bedrock[🤖 Amazon Bedrock<br/>Claude 3 Sonnet<br/>Planning & Reasoning]
    end
    
    subgraph "Verification Tools - Lambda Functions"
        URLParser[📝 URL Parser]
        WebScraper[🕷️ Web Scraper]
        ImageAnalyzer[🖼️ Image Analyzer]
        TextAnalyzer[📄 Text Analyzer]
        PriceChecker[💰 Price Anomaly]
        CrossPlatform[🔄 Cross-Platform]
        GovtVerifier[🏛️ Govt Data Verifier]
        SellerAnalyzer[👤 Seller Reputation]
        ScoreAggregator[📊 Score Aggregator]
    end
    
    subgraph "AWS AI/ML Services"
        Rekognition[👁️ Rekognition<br/>Image Analysis]
        Comprehend[📖 Comprehend<br/>Text Analysis]
        SageMaker[🧠 SageMaker<br/>Anomaly Detection]
    end
    
    subgraph "Data Storage"
        DynamoDB1[(🗄️ DynamoDB<br/>verification_results)]
        DynamoDB2[(🗄️ DynamoDB<br/>seller_database)]
        DynamoDB3[(🗄️ DynamoDB<br/>product_database)]
        DynamoDB4[(🗄️ DynamoDB<br/>fraud_patterns)]
        S3_1[📦 S3<br/>product-images]
        S3_2[📦 S3<br/>training-data]
        S3_3[📦 S3<br/>web-ui]
    end
    
    subgraph "Monitoring & Security"
        CloudWatch[📈 CloudWatch<br/>Logs & Metrics]
        IAM[🔐 IAM Roles]
        Secrets[🔑 Secrets Manager]
    end
    
    subgraph "External Services"
        Ecommerce[🛒 E-commerce<br/>Platforms]
        GovtAPIs[🏛️ Government<br/>APIs]
        PriceAPIs[💹 Price APIs]
    end
    
    %% Client connections
    Users --> WebUI
    Users --> Mobile
    Users --> ONDC
    WebUI --> CDN
    Mobile --> API
    ONDC --> API
    CDN --> API
    CDN --> S3_3
    
    %% API to Orchestrator
    API --> Orchestrator
    
    %% Orchestrator to Bedrock
    Orchestrator <--> Bedrock
    
    %% Orchestrator to Tools
    Orchestrator --> URLParser
    Orchestrator --> WebScraper
    Orchestrator --> ImageAnalyzer
    Orchestrator --> TextAnalyzer
    Orchestrator --> PriceChecker
    Orchestrator --> CrossPlatform
    Orchestrator --> GovtVerifier
    Orchestrator --> SellerAnalyzer
    
    %% Tools to AI Services
    ImageAnalyzer --> Rekognition
    TextAnalyzer --> Comprehend
    PriceChecker --> SageMaker
    SellerAnalyzer --> SageMaker
    
    %% Tools to Score Aggregator
    ImageAnalyzer --> ScoreAggregator
    TextAnalyzer --> ScoreAggregator
    PriceChecker --> ScoreAggregator
    CrossPlatform --> ScoreAggregator
    GovtVerifier --> ScoreAggregator
    SellerAnalyzer --> ScoreAggregator
    ScoreAggregator --> Orchestrator
    
    %% Data Storage
    Orchestrator --> DynamoDB1
    WebScraper --> S3_1
    ImageAnalyzer --> S3_1
    PriceChecker --> DynamoDB3
    SellerAnalyzer --> DynamoDB2
    GovtVerifier --> DynamoDB4
    SageMaker --> S3_2
    
    %% External Services
    WebScraper --> Ecommerce
    GovtVerifier --> GovtAPIs
    PriceChecker --> PriceAPIs
    CrossPlatform --> Ecommerce
    
    %% Monitoring
    Orchestrator --> CloudWatch
    API --> CloudWatch
    API --> IAM
    Orchestrator --> Secrets
    
    style Bedrock fill:#FF9900,stroke:#232F3E,stroke-width:3px
    style Orchestrator fill:#FF9900,stroke:#232F3E,stroke-width:2px
    style API fill:#FF4F8B,stroke:#232F3E,stroke-width:2px
    style Rekognition fill:#01A88D,stroke:#232F3E,stroke-width:2px
    style Comprehend fill:#01A88D,stroke:#232F3E,stroke-width:2px
    style SageMaker fill:#01A88D,stroke:#232F3E,stroke-width:2px
```

## Instructions to Generate PNG:

1. Go to https://mermaid.live
2. Paste the mermaid code above
3. Click "Download PNG" or "Download SVG"
4. Save as `trustchain-architecture.png`

Alternatively, you can use:
- https://mermaid.ink/ (direct PNG generation)
- VS Code with Mermaid extension
- GitHub (renders Mermaid automatically in markdown)
