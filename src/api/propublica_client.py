"""ProPublica Nonprofit Explorer API client."""

import time
from typing import List, Optional, Dict, Any, Generator
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from loguru import logger

from src.models import Foundation


class ProPublicaClient:
    """Client for interacting with ProPublica Nonprofit Explorer API."""

    BASE_URL = "https://projects.propublica.org/nonprofits/api/v2"

    def __init__(self, rate_limit: float = 10.0):
        """
        Initialize the ProPublica API client.

        Args:
            rate_limit: Maximum requests per second (default: 10)
        """
        self.rate_limit = rate_limit
        self.min_delay = 1.0 / rate_limit if rate_limit > 0 else 0
        self.last_request_time = 0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Foundation-Lead-Generator/1.0'
        })

    def _rate_limit_delay(self):
        """Ensure we don't exceed rate limit."""
        if self.min_delay > 0:
            elapsed = time.time() - self.last_request_time
            if elapsed < self.min_delay:
                time.sleep(self.min_delay - elapsed)
        self.last_request_time = time.time()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.RequestException, ConnectionError)),
    )
    def _make_request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make a rate-limited request to the API.

        Args:
            endpoint: API endpoint path
            params: Query parameters

        Returns:
            JSON response as dictionary

        Raises:
            requests.RequestException: If request fails after retries
        """
        self._rate_limit_delay()

        url = f"{self.BASE_URL}/{endpoint}"
        logger.debug(f"Making request to {url} with params {params}")

        response = self.session.get(url, params=params, timeout=30)
        response.raise_for_status()

        return response.json()

    def search_organizations(
        self,
        query: str = "",
        state: Optional[str] = None,
        ntee_code: Optional[str] = None,
        c_code: Optional[int] = None,
        page: int = 0
    ) -> Dict[str, Any]:
        """
        Search for organizations using the ProPublica API.

        Args:
            query: Search query string
            state: Two-letter state code
            ntee_code: NTEE classification code
            c_code: IRS classification code (3 = Private Foundation)
            page: Page number for pagination

        Returns:
            API response with organizations data
        """
        params = {}

        if query:
            params['q'] = query
        if state:
            params['state[id]'] = state
        if ntee_code:
            params['ntee[id]'] = ntee_code
        if c_code is not None:
            params['c_code[id]'] = c_code
        if page > 0:
            params['page'] = page

        return self._make_request("search.json", params)

    def get_organization(self, ein: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific organization by EIN.

        Args:
            ein: Employer Identification Number

        Returns:
            Organization details
        """
        # Clean EIN
        clean_ein = ''.join(c for c in ein if c.isdigit())
        return self._make_request(f"organizations/{clean_ein}.json")

    def parse_organization(self, org_data: Dict[str, Any]) -> Optional[Foundation]:
        """
        Parse organization data from API response into Foundation model.

        Args:
            org_data: Raw organization data from API

        Returns:
            Foundation instance or None if parsing fails
        """
        try:
            # The API structure has the organization data nested
            org = org_data.get('organization', org_data)

            # Extract financial data (use most recent filings)
            total_assets = 0
            total_revenue = 0

            if 'filings_with_data' in org and org['filings_with_data']:
                latest_filing = org['filings_with_data'][0]
                total_assets = latest_filing.get('totassetsend', 0) or 0
                total_revenue = latest_filing.get('totrevenue', 0) or 0
            elif 'totassetsend' in org:
                total_assets = org.get('totassetsend', 0) or 0
                total_revenue = org.get('totrevenue', 0) or 0

            # Skip if assets are None or 0
            if not total_assets:
                logger.debug(f"Skipping {org.get('name')} - no asset data")
                return None

            foundation = Foundation(
                ein=str(org.get('ein', '')),
                name=org.get('name', ''),
                city=org.get('city', ''),
                state=org.get('state', ''),
                zip_code=org.get('zipcode', ''),
                total_assets=int(total_assets),
                total_revenue=int(total_revenue) if total_revenue else None,
                ntee_code=org.get('ntee_code', ''),
                subsection_code=str(org.get('subseccd', '')),
                ruling_date=org.get('ruling_date', ''),
                organization_type=org.get('organization_type', ''),
                foundation_type=org.get('foundation_type', ''),
            )

            return foundation

        except (ValueError, KeyError, TypeError) as e:
            logger.warning(f"Failed to parse organization data: {e}")
            logger.debug(f"Problematic data: {org_data}")
            return None

    def discover_foundations(
        self,
        min_assets: int = 0,
        state: Optional[str] = None,
        max_results: Optional[int] = None,
        c_code: int = 3  # 3 = Private Foundation
    ) -> Generator[Foundation, None, None]:
        """
        Discover foundations meeting asset criteria.

        Args:
            min_assets: Minimum total assets in dollars (default: 0, all foundations)
            state: Filter by state code
            max_results: Maximum number of results to return
            c_code: IRS classification code (3 = Private Foundation)

        Yields:
            Foundation objects meeting criteria
        """
        page = 0
        total_found = 0
        total_processed = 0

        logger.info(f"Starting foundation discovery: min_assets=${min_assets:,}, state={state or 'ALL'}")

        while True:
            try:
                # Search for private foundations
                response = self.search_organizations(
                    c_code=c_code,
                    state=state,
                    page=page
                )

                organizations = response.get('organizations', [])

                if not organizations:
                    logger.info(f"No more organizations found at page {page}")
                    break

                logger.info(f"Processing page {page} with {len(organizations)} organizations")

                for org_data in organizations:
                    total_processed += 1

                    # Parse the organization
                    foundation = self.parse_organization(org_data)

                    if foundation is None:
                        continue

                    # Filter by minimum assets
                    if foundation.total_assets >= min_assets:
                        total_found += 1
                        logger.debug(
                            f"Found qualifying foundation: {foundation.name} "
                            f"(${foundation.total_assets:,})"
                        )
                        yield foundation

                        # Check if we've hit max_results
                        if max_results and total_found >= max_results:
                            logger.info(f"Reached max_results limit of {max_results}")
                            return

                # Check if there are more pages
                total_results = response.get('total_results', 0)
                num_pages = response.get('num_pages', 0)

                logger.info(
                    f"Progress: page {page + 1}/{num_pages}, "
                    f"processed {total_processed}, found {total_found} qualifying foundations"
                )

                if page >= num_pages - 1:
                    logger.info("Reached last page")
                    break

                page += 1

            except requests.RequestException as e:
                logger.error(f"Request failed on page {page}: {e}")
                raise

            except Exception as e:
                logger.error(f"Unexpected error on page {page}: {e}")
                raise

        logger.info(
            f"Discovery complete: processed {total_processed} organizations, "
            f"found {total_found} qualifying foundations"
        )
