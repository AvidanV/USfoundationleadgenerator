#!/usr/bin/env python3
"""
Demo test script with sample foundation data.

This script demonstrates the system functionality using mock data
when the API is unavailable due to network restrictions.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models import Foundation
from src.utils import setup_logger, DatabaseManager
from loguru import logger


def generate_sample_foundations(count: int = 100) -> list:
    """Generate sample foundation data for testing."""

    sample_foundations = []

    # Sample foundation names and locations
    samples = [
        ("Gates Foundation", "Seattle", "WA", 50000000000, "T20"),
        ("Ford Foundation", "New York", "NY", 16000000000, "T20"),
        ("Getty Trust", "Los Angeles", "CA", 13000000000, "A50"),
        ("Robert Wood Johnson Foundation", "Princeton", "NJ", 12000000000, "E"),
        ("Lilly Endowment", "Indianapolis", "IN", 22000000000, "T20"),
        ("Hewlett Foundation", "Menlo Park", "CA", 11000000000, "T20"),
        ("Packard Foundation", "Los Altos", "CA", 10500000000, "T20"),
        ("MacArthur Foundation", "Chicago", "IL", 7500000000, "T20"),
        ("Kellogg Foundation", "Battle Creek", "MI", 8000000000, "E"),
        ("Rockefeller Foundation", "New York", "NY", 5000000000, "T20"),
    ]

    for i in range(count):
        # Cycle through samples
        base = samples[i % len(samples)]

        # Add variation to make unique
        variation = i // len(samples)
        suffix = f" {chr(65 + variation)}" if variation > 0 else ""

        # Generate EIN (9 digits)
        ein = f"{130000000 + i:09d}"

        foundation = Foundation(
            ein=ein,
            name=f"{base[0]}{suffix}",
            city=base[1],
            state=base[2],
            zip_code="10001",
            total_assets=base[3] + (variation * 1000000),  # Add variation to assets
            total_revenue=int(base[3] * 0.05),  # 5% of assets as revenue
            ntee_code=base[4],
            subsection_code="03",
            ruling_date="2000-01-01",
            organization_type="Private Foundation",
            foundation_type="Independent",
            discovered_at=datetime.utcnow()
        )

        sample_foundations.append(foundation)

    return sample_foundations


def main():
    """Run demo test with sample data."""

    # Setup logging
    setup_logger(log_level="INFO")

    logger.info("=" * 80)
    logger.info("Foundation Lead Generation System - DEMO MODE")
    logger.info("=" * 80)
    logger.info("Using sample data for testing (API unavailable)")
    logger.info("=" * 80)

    # Initialize database
    db = DatabaseManager()
    db.create_tables()

    # Generate sample foundations
    logger.info("Generating 100 sample foundations...")
    foundations = generate_sample_foundations(100)

    # Add to database
    logger.info("Adding foundations to database...")
    total_new = 0
    batch_size = 10

    for i in range(0, len(foundations), batch_size):
        batch = foundations[i:i+batch_size]
        new_count = db.add_foundations_batch(batch)
        total_new += new_count
        logger.info(f"Progress: {i + len(batch)}/100 processed, {total_new} new in DB")

    logger.info("=" * 80)
    logger.info("Demo Complete!")
    logger.info(f"  - Total processed: {len(foundations)}")
    logger.info(f"  - New in database: {total_new}")
    logger.info(f"  - Already existed: {len(foundations) - total_new}")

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
    output_file = "data/foundations_demo.csv"
    db.export_to_csv(output_file)
    logger.info(f"Exported results to: {output_file}")

    # Show some sample records
    logger.info("=" * 80)
    logger.info("Sample Records (Top 10 by Assets):")
    logger.info("=" * 80)

    from sqlalchemy import select
    from src.models.foundation import FoundationDB

    session = db.get_session()
    top_foundations = session.query(FoundationDB).order_by(
        FoundationDB.total_assets.desc()
    ).limit(10).all()

    for i, foundation in enumerate(top_foundations, 1):
        logger.info(
            f"{i:2d}. {foundation.name:40s} | "
            f"{foundation.city:15s}, {foundation.state} | "
            f"${foundation.total_assets:15,d}"
        )

    session.close()

    logger.info("=" * 80)
    logger.success("✓ Demo completed successfully!")
    logger.info("\nNext steps:")
    logger.info("  1. Review the database: data/foundations.db")
    logger.info("  2. Check the CSV export: data/foundations_demo.csv")
    logger.info("  3. Review logs: logs/foundation_discovery.log")
    logger.info("  4. When API access is available, run: python discover_foundations.py")

    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        logger.exception("Full traceback:")
        sys.exit(1)
