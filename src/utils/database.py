"""Database management utilities."""

from pathlib import Path
from typing import List, Optional
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from loguru import logger

from src.models import Foundation, FoundationDB
from src.models.foundation import Base


class DatabaseManager:
    """Manage database connections and operations."""

    def __init__(self, database_url: str = "sqlite:///data/foundations.db"):
        """
        Initialize database manager.

        Args:
            database_url: SQLAlchemy database URL
        """
        self.database_url = database_url

        # Ensure data directory exists for SQLite
        if database_url.startswith('sqlite:///'):
            db_path = Path(database_url.replace('sqlite:///', ''))
            db_path.parent.mkdir(parents=True, exist_ok=True)

        # Create engine
        self.engine = create_engine(
            database_url,
            echo=False,  # Set to True for SQL debugging
            pool_pre_ping=True,  # Verify connections before using
        )

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        logger.info(f"Database manager initialized: {database_url}")

    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    def add_foundation(self, foundation: Foundation, session: Optional[Session] = None) -> bool:
        """
        Add a foundation to the database.

        Args:
            foundation: Foundation instance to add
            session: Optional existing session to use

        Returns:
            True if added successfully, False if already exists
        """
        close_session = False
        if session is None:
            session = self.get_session()
            close_session = True

        try:
            # Check if foundation already exists
            existing = session.query(FoundationDB).filter_by(ein=foundation.ein).first()

            if existing:
                logger.debug(f"Foundation {foundation.ein} already exists, updating")
                # Update existing record
                existing.name = foundation.name
                existing.city = foundation.city
                existing.state = foundation.state
                existing.zip_code = foundation.zip_code
                existing.total_assets = foundation.total_assets
                existing.total_revenue = foundation.total_revenue
                existing.ntee_code = foundation.ntee_code
                existing.subsection_code = foundation.subsection_code
                existing.ruling_date = foundation.ruling_date
                existing.organization_type = foundation.organization_type
                existing.foundation_type = foundation.foundation_type
                session.commit()
                return False
            else:
                # Add new record
                db_foundation = FoundationDB.from_pydantic(foundation)
                session.add(db_foundation)
                session.commit()
                logger.debug(f"Added foundation {foundation.ein} to database")
                return True

        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Database error adding foundation {foundation.ein}: {e}")
            raise

        finally:
            if close_session:
                session.close()

    def add_foundations_batch(self, foundations: List[Foundation]) -> int:
        """
        Add multiple foundations in a batch.

        Args:
            foundations: List of Foundation instances

        Returns:
            Number of new foundations added
        """
        session = self.get_session()
        added_count = 0

        try:
            for foundation in foundations:
                if self.add_foundation(foundation, session):
                    added_count += 1

            logger.info(f"Batch add complete: {added_count} new foundations added")
            return added_count

        finally:
            session.close()

    def get_foundation_by_ein(self, ein: str) -> Optional[FoundationDB]:
        """Get a foundation by EIN."""
        session = self.get_session()
        try:
            return session.query(FoundationDB).filter_by(ein=ein).first()
        finally:
            session.close()

    def get_foundations_by_state(self, state: str, min_assets: Optional[int] = None) -> List[FoundationDB]:
        """
        Get foundations by state, optionally filtered by minimum assets.

        Args:
            state: Two-letter state code
            min_assets: Minimum total assets

        Returns:
            List of matching foundations
        """
        session = self.get_session()
        try:
            query = session.query(FoundationDB).filter_by(state=state)

            if min_assets:
                query = query.filter(FoundationDB.total_assets >= min_assets)

            return query.order_by(FoundationDB.total_assets.desc()).all()
        finally:
            session.close()

    def get_total_count(self) -> int:
        """Get total number of foundations in database."""
        session = self.get_session()
        try:
            return session.query(func.count(FoundationDB.id)).scalar()
        finally:
            session.close()

    def get_statistics(self) -> dict:
        """Get database statistics."""
        session = self.get_session()
        try:
            stats = {
                'total_foundations': session.query(func.count(FoundationDB.id)).scalar(),
                'total_assets': session.query(func.sum(FoundationDB.total_assets)).scalar() or 0,
                'avg_assets': session.query(func.avg(FoundationDB.total_assets)).scalar() or 0,
                'max_assets': session.query(func.max(FoundationDB.total_assets)).scalar() or 0,
                'states_covered': session.query(func.count(func.distinct(FoundationDB.state))).scalar(),
            }
            return stats
        finally:
            session.close()

    def export_to_csv(self, output_file: str, min_assets: Optional[int] = None):
        """
        Export foundations to CSV file.

        Args:
            output_file: Path to output CSV file
            min_assets: Optional minimum assets filter
        """
        import csv

        session = self.get_session()
        try:
            query = session.query(FoundationDB)

            if min_assets:
                query = query.filter(FoundationDB.total_assets >= min_assets)

            query = query.order_by(FoundationDB.total_assets.desc())

            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                # Write header
                writer.writerow([
                    'EIN', 'Name', 'City', 'State', 'Zip',
                    'Total Assets', 'Total Revenue',
                    'NTEE Code', 'Organization Type',
                    'Discovered At'
                ])

                # Write data
                for foundation in query:
                    writer.writerow([
                        foundation.ein,
                        foundation.name,
                        foundation.city,
                        foundation.state,
                        foundation.zip_code,
                        foundation.total_assets,
                        foundation.total_revenue,
                        foundation.ntee_code,
                        foundation.organization_type,
                        foundation.discovered_at,
                    ])

            logger.info(f"Exported foundations to {output_file}")

        finally:
            session.close()
