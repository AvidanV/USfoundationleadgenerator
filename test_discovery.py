#!/usr/bin/env python3
"""
Test script to validate the foundation discovery system with a small sample.

This script tests the discovery of 100 foundations to ensure everything works correctly.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from discover_foundations import main
from loguru import logger


if __name__ == "__main__":
    logger.info("Running test discovery with max 100 foundations...")

    success = main(
        min_assets=0,  # All foundations regardless of assets
        state=None,  # Search all states
        max_results=100,  # Limit to 100 for testing
        rate_limit=5.0,  # Conservative rate limit for testing
        log_level="DEBUG"  # Verbose logging for testing
    )

    if success:
        logger.success("✓ Test completed successfully!")
        sys.exit(0)
    else:
        logger.error("✗ Test failed!")
        sys.exit(1)
