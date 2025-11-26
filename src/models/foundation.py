"""Foundation data models using Pydantic and SQLAlchemy."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Text, Index
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Foundation(BaseModel):
    """Pydantic model for foundation data validation."""

    ein: str = Field(..., description="Employer Identification Number")
    name: str = Field(..., description="Organization name")
    city: Optional[str] = Field(None, description="City")
    state: Optional[str] = Field(None, description="State code")
    zip_code: Optional[str] = Field(None, description="ZIP code")

    # Financial data
    total_assets: int = Field(..., description="Total assets in dollars")
    total_revenue: Optional[int] = Field(None, description="Total revenue in dollars")

    # Organization details
    ntee_code: Optional[str] = Field(None, description="NTEE classification code")
    subsection_code: Optional[str] = Field(None, description="IRS subsection code")
    ruling_date: Optional[str] = Field(None, description="IRS ruling date")

    # Additional metadata
    organization_type: Optional[str] = Field(None, description="Type of organization")
    foundation_type: Optional[str] = Field(None, description="Foundation classification")

    # Timestamps
    discovered_at: datetime = Field(default_factory=datetime.utcnow, description="When we discovered this foundation")

    @field_validator('ein')
    @classmethod
    def validate_ein(cls, v: str) -> str:
        """Ensure EIN is properly formatted."""
        # Remove any non-digit characters
        clean_ein = ''.join(c for c in v if c.isdigit())
        if len(clean_ein) != 9:
            raise ValueError(f"EIN must be 9 digits, got {len(clean_ein)}")
        return clean_ein

    @field_validator('total_assets')
    @classmethod
    def validate_assets(cls, v: int) -> int:
        """Ensure assets are positive."""
        if v < 0:
            raise ValueError("Total assets must be non-negative")
        return v

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "ein": "123456789",
                "name": "Example Foundation",
                "city": "New York",
                "state": "NY",
                "zip_code": "10001",
                "total_assets": 15000000,
                "total_revenue": 2000000,
                "ntee_code": "T20",
                "subsection_code": "03",
            }
        }


class FoundationDB(Base):
    """SQLAlchemy model for foundation database storage."""

    __tablename__ = 'foundations'

    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Core identifiers
    ein = Column(String(9), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)

    # Location
    city = Column(String(100))
    state = Column(String(2), index=True)
    zip_code = Column(String(10))

    # Financial data (using BigInteger for large amounts)
    total_assets = Column(BigInteger, nullable=False, index=True)
    total_revenue = Column(BigInteger)

    # Organization details
    ntee_code = Column(String(10), index=True)
    subsection_code = Column(String(5))
    ruling_date = Column(String(20))

    # Additional metadata
    organization_type = Column(String(100))
    foundation_type = Column(String(100))

    # Timestamps
    discovered_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Indexes for common queries
    __table_args__ = (
        Index('idx_assets_state', 'total_assets', 'state'),
        Index('idx_ntee_assets', 'ntee_code', 'total_assets'),
    )

    def __repr__(self):
        return f"<Foundation(ein={self.ein}, name={self.name}, assets=${self.total_assets:,})>"

    @classmethod
    def from_pydantic(cls, foundation: Foundation) -> 'FoundationDB':
        """Create a database model instance from a Pydantic model."""
        return cls(
            ein=foundation.ein,
            name=foundation.name,
            city=foundation.city,
            state=foundation.state,
            zip_code=foundation.zip_code,
            total_assets=foundation.total_assets,
            total_revenue=foundation.total_revenue,
            ntee_code=foundation.ntee_code,
            subsection_code=foundation.subsection_code,
            ruling_date=foundation.ruling_date,
            organization_type=foundation.organization_type,
            foundation_type=foundation.foundation_type,
            discovered_at=foundation.discovered_at,
        )
