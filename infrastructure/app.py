#!/usr/bin/env python3
"""AWS CDK app entry point for TrustChain infrastructure"""

import aws_cdk as cdk
from trustchain_stack import TrustChainStack

app = cdk.App()

TrustChainStack(
    app,
    "TrustChainStack",
    description="TrustChain - AI Agent for Fake Product Detection & Seller Verification",
    env=cdk.Environment(
        account=app.node.try_get_context("account"),
        region=app.node.try_get_context("region") or "ap-south-1",  # Mumbai region for India
    ),
)

app.synth()
