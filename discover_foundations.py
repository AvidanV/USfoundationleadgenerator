#!/usr/bin/env python3
"""
Main script to discover foundations using ProPublica Nonprofit Explorer API.

This script searches for private foundations and stores them in a local database.
You can filter by minimum assets, state, or other criteria.
"""

import os
import sys
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.api import ProPublicaClient
from src.utils import setup_logger, DatabaseManager
from loguru import logger


def main(
    min_assets: int = 0,
    state: Optional[str] = None,
    max_results: Optional[int] = None,
    rate_limit: float = 10.0,
    log_level: str = "INFO"
):
    """
    Discover foundations and store them in the database.

    Args:
        min_assets: Minimum total assets in dollars (default: $0, all foundations)
        state: Filter by state code (default: None, searches all states)
        max_results: Maximum number of results (default: None, no limit)
        rate_limit: API requests per second (default: 10)
        log_level: Logging level (default: INFO)
    """
    # Setup logging
    setup_logger(log_level=log_level)

    logger.info("=" * 80)
    logger.info("Foundation Lead Generation System - Discovery Phase")
    logger.info("=" * 80)
    logger.info(f"Configuration:")
    logger.info(f"  - Minimum assets: ${min_assets:,}")
    logger.info(f"  - State filter: {state or 'ALL'}")
    logger.info(f"  - Max results: {max_results or 'UNLIMITED'}")
    logger.info(f"  - Rate limit: {rate_limit} req/sec")
    logger.info("=" * 80)

    # Initialize database
    db = DatabaseManager()
    db.create_tables()

    # Initialize API client
    client = ProPublicaClient(rate_limit=rate_limit)

    # Track statistics
    total_discovered = 0
    total_new = 0
    batch = []
    batch_size = 10  # Save to DB every 10 foundations

    try:
        # Discover foundations
        for foundation in client.discover_foundations(
            min_assets=min_assets,
            state=state,
            max_results=max_results
        ):
            total_discovered += 1
            batch.append(foundation)

            # Save batch to database
            if len(batch) >= batch_size:
                new_count = db.add_foundations_batch(batch)
                total_new += new_count
                logger.info(
                    f"Progress: {total_discovered} discovered, {total_new} new in DB"
                )
                batch = []

        # Save remaining foundations
        if batch:
            new_count = db.add_foundations_batch(batch)
            total_new += new_count

        logger.info("=" * 80)
        logger.info("Discovery Complete!")
        logger.info(f"  - Total discovered: {total_discovered}")
        logger.info(f"  - New in database: {total_new}")
        logger.info(f"  - Already existed: {total_discovered - total_new}")

        # Get database statistics
        stats = db.get_statistics()
        logger.info("=" * 80)
        logger.info("Database Statistics:")
        logger.info(f"  - Total foundations: {stats['total_foundations']}")
        logger.info(f"  - Total assets: ${stats['total_assets']:,.0f}")
        logger.info(f"  - Average assets: ${stats['avg_assets']:,.0f}")
        logger.info(f"  - Maximum assets: ${stats['max_assets']:,.0f}")
        logger.info(f"  - States covered: {stats['states_covered']}")
        logger.info("=" * 80)

        # Export to CSV
        output_file = "data/foundations_export.csv"
        db.export_to_csv(output_file, min_assets=min_assets)
        logger.info(f"Exported results to: {output_file}")

        return True

    except KeyboardInterrupt:
        logger.warning("\n\nDiscovery interrupted by user")
        if batch:
            logger.info("Saving partial batch...")
            db.add_foundations_batch(batch)
        return False

    except Exception as e:
        logger.error(f"Discovery failed with error: {e}")
        logger.exception("Full traceback:")
        return False


if __name__ == "__main__":
    import argparse

    # Load environment variables
    load_dotenv()

    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Discover foundations using ProPublica Nonprofit Explorer API"
    )

    parser.add_argument(
        "--min-assets",
        type=int,
        default=int(os.getenv("MIN_ASSETS", "0")),
        help="Minimum total assets in dollars (default: $0, all foundations)"
    )

    parser.add_argument(
        "--state",
        type=str,
        default=None,
        help="Filter by state code (e.g., NY, CA)"
    )

    parser.add_argument(
        "--max-results",
        type=int,
        default=None,
        help="Maximum number of results to discover"
    )

    parser.add_argument(
        "--rate-limit",
        type=float,
        default=float(os.getenv("API_RATE_LIMIT", "10")),
        help="API requests per second (default: 10)"
    )

    parser.add_argument(
        "--log-level",
        type=str,
        default=os.getenv("LOG_LEVEL", "INFO"),
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)"
    )

    args = parser.parse_args()

    # Run discovery
    success = main(
        min_assets=args.min_assets,
        state=args.state,
        max_results=args.max_results,
        rate_limit=args.rate_limit,
        log_level=args.log_level
    )

    sys.exit(0 if success else 1)
