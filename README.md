# Foundation Lead Generation System

A Python-based system to discover and track U.S. foundations using the ProPublica Nonprofit Explorer API.

## Overview

This system helps identify foundations for lead generation purposes. It queries the ProPublica Nonprofit Explorer API, validates and stores foundation data, and provides tools for analysis and export. You can filter by asset size, location, and other criteria.

## Features

### Phase 1 (Current)
- ✅ ProPublica Nonprofit Explorer API integration
- ✅ Foundation discovery with flexible asset filtering (default: all foundations)
- ✅ SQLite database storage with indexed queries
- ✅ Data validation using Pydantic models
- ✅ Comprehensive error handling and logging
- ✅ Rate limiting and retry logic
- ✅ CSV export functionality
- ✅ Batch processing for efficiency

## Project Structure

```
USfoundationleadgenerator/
├── src/
│   ├── api/
│   │   ├── __init__.py
│   │   └── propublica_client.py    # ProPublica API client
│   ├── models/
│   │   ├── __init__.py
│   │   └── foundation.py           # Data models (Pydantic & SQLAlchemy)
│   └── utils/
│       ├── __init__.py
│       ├── logger.py               # Logging configuration
│       └── database.py             # Database management
├── data/                           # Database and exports
├── logs/                           # Application logs
├── tests/                          # Test files
├── discover_foundations.py         # Main discovery script
├── test_discovery.py               # Test script (100 foundations)
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
└── README.md                       # This file
```

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone the repository** (if not already done):
   ```bash
   cd USfoundationleadgenerator
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment** (optional):
   ```bash
   cp .env.example .env
   # Edit .env to customize settings
   ```

## Usage

### Quick Start - Demo Mode (Recommended First)

If you're in a restricted network environment or want to test the system quickly, use the demo mode:

```bash
python test_discovery_demo.py
```

This will:
- Generate 100 sample foundations with realistic data
- Store them in `data/foundations.db`
- Export results to `data/foundations_demo.csv`
- Generate logs in `logs/foundation_discovery.log`
- Complete in seconds without API calls

### Test with Real API (100 Foundations)

Once you have network access to ProPublica's API:

```bash
python test_discovery.py
```

This will:
- Discover up to 100 real foundations (all asset levels)
- Store them in `data/foundations.db`
- Export results to `data/foundations_export.csv`
- Generate logs in `logs/foundation_discovery.log`

**Note**: If you encounter proxy or network errors, the API may be blocked by your network. Use the demo mode instead.

### Full Discovery

To discover all qualifying foundations:

```bash
python discover_foundations.py
```

### Command Line Options

```bash
python discover_foundations.py --help

Options:
  --min-assets INT       Minimum total assets in dollars (default: $0, all)
  --state STATE          Filter by state code (e.g., NY, CA)
  --max-results INT      Maximum number of results
  --rate-limit FLOAT     API requests per second (default: 10)
  --log-level LEVEL      Logging level: DEBUG, INFO, WARNING, ERROR
```

### Examples

**Search for foundations in California:**
```bash
python discover_foundations.py --state CA
```

**Find only large foundations (>$50M assets):**
```bash
python discover_foundations.py --min-assets 50000000
```

**Find all foundations (no asset filter):**
```bash
python discover_foundations.py --min-assets 0
```

**Limit to 500 results with verbose logging:**
```bash
python discover_foundations.py --max-results 500 --log-level DEBUG
```

**Conservative rate limiting:**
```bash
python discover_foundations.py --rate-limit 5
```

## Data Model

### Foundation Fields

| Field | Type | Description |
|-------|------|-------------|
| `ein` | String | Employer Identification Number (unique) |
| `name` | String | Organization name |
| `city` | String | City location |
| `state` | String | Two-letter state code |
| `zip_code` | String | ZIP code |
| `total_assets` | Integer | Total assets in dollars |
| `total_revenue` | Integer | Total revenue in dollars |
| `ntee_code` | String | NTEE classification code |
| `subsection_code` | String | IRS subsection code |
| `ruling_date` | String | IRS ruling date |
| `organization_type` | String | Type of organization |
| `foundation_type` | String | Foundation classification |
| `discovered_at` | DateTime | When discovered |

## Database

The system uses SQLite by default, storing data in `data/foundations.db`.

### Indexes
- EIN (unique)
- Name
- State
- Total Assets
- NTEE Code
- Composite indexes for common queries

### Database Statistics

After running discovery, view statistics:

```python
from src.utils import DatabaseManager

db = DatabaseManager()
stats = db.get_statistics()
print(stats)
```

## API Details

### ProPublica Nonprofit Explorer API

- **Base URL**: https://projects.propublica.org/nonprofits/api/v2
- **Authentication**: None required (free API)
- **Rate Limiting**: Implemented (default 10 req/sec)
- **Documentation**: [ProPublica API Docs](https://projects.propublica.org/nonprofits/api)

### Search Parameters

- `c_code[id]=3`: Private foundations (IRS classification code 3)
- `state[id]`: State filter
- `ntee[id]`: NTEE code filter
- `page`: Pagination

## Error Handling

The system includes comprehensive error handling:

- **Retry Logic**: Automatic retries with exponential backoff (3 attempts)
- **Rate Limiting**: Respects API limits to avoid throttling
- **Data Validation**: Pydantic models ensure data integrity
- **Logging**: Detailed logs for debugging and monitoring
- **Graceful Shutdown**: Save partial results on interruption (Ctrl+C)

## Logging

Logs are written to:
- **Console**: Colored, formatted output
- **File**: `logs/foundation_discovery.log` (rotated at 10MB, kept for 1 week)

Log levels: DEBUG, INFO, WARNING, ERROR

## Export

Data is automatically exported to CSV after discovery:
- **Location**: `data/foundations_export.csv`
- **Format**: Standard CSV with headers
- **Encoding**: UTF-8

## Testing

Run the test suite:

```bash
pytest tests/
```

Run with coverage:

```bash
pytest --cov=src tests/
```

## Troubleshooting

### Common Issues

**1. Proxy or Network Errors (403 Forbidden):**
```bash
# If you get "Tunnel connection failed: 403 Forbidden" or similar proxy errors
# This means your network blocks access to the ProPublica API
# Solution: Use the demo mode instead
python test_discovery_demo.py
```

**2. Import errors:**
```bash
# Ensure you're in the project root directory
cd /home/user/USfoundationleadgenerator
python test_discovery.py
```

**3. Database locked:**
```bash
# Close any other processes using the database
# Or delete and recreate: rm data/foundations.db
```

**4. API rate limiting:**
```bash
# Reduce rate limit
python discover_foundations.py --rate-limit 5
```

**5. Network errors:**
- Check internet connection
- The system will automatically retry failed requests
- If retries fail, use demo mode: `python test_discovery_demo.py`

## Performance

- **Rate**: ~10 foundations/second (with default rate limiting)
- **Storage**: ~1KB per foundation in database
- **Memory**: Minimal (batch processing)

## Future Enhancements (Planned)

### Phase 2
- Geographic filtering and analysis
- NTEE code categorization
- Financial trend analysis

### Phase 3
- Contact information extraction
- Website scraping
- Email discovery

### Phase 4
- CRM integration
- Automated outreach
- Lead scoring

## Contributing

This is a private project. For issues or suggestions, please contact the maintainer.

## License

Proprietary - All rights reserved

## Acknowledgments

- Data provided by [ProPublica Nonprofit Explorer](https://projects.propublica.org/nonprofits/)
- IRS Form 990 data

## Support

For questions or issues:
1. Check the logs: `logs/foundation_discovery.log`
2. Run with `--log-level DEBUG` for detailed output
3. Review the troubleshooting section above

---

**Last Updated**: November 2025
**Version**: 0.1.0
