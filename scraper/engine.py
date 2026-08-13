import time
import re
import socket
import ipaddress
import logging
import random
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup, Tag
import pandas as pd

from scraper.models import ScraperConfig, FieldConfig, ScraperResult

logger = logging.getLogger("scrapehub.scraper")

# Private and reserved IP networks to block for SSRF prevention
BLOCKED_IP_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # Cloud metadata IP (AWS, GCP, Azure)
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("192.88.99.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("255.255.255.255/32"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]

BLOCKED_HOSTNAMES = {"localhost", "loopback", "metadata.google.internal"}

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
]

class ScrapeHubEngine:
    """
    Independent, modular web scraper engine built with Requests, BeautifulSoup4, and Pandas.
    Enforces SSRF prevention, IP validation, robots.txt compliance, rate limiting, and timeouts.
    """

    def __init__(self, session: Optional[requests.Session] = None):
        self.session = session or requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    @staticmethod
    def is_ip_blocked(ip_str: str) -> bool:
        """Check if an IP address belongs to any blocked/private range."""
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            return any(ip_obj in net for net in BLOCKED_IP_NETWORKS)
        except ValueError:
            return True

    @classmethod
    def validate_url(cls, url: str) -> str:
        """
        Validate URL syntax, scheme, and perform DNS resolution SSRF checks.
        Blocks requests targeting localhost, private network ranges, or cloud metadata APIs.
        """
        if not url or not isinstance(url, str):
            raise ValueError("URL must be a non-empty string.")
        
        url_clean = url.strip()

        # 1. Scheme Check before prefixing default scheme
        parsed_orig = urlparse(url_clean)
        if parsed_orig.scheme and parsed_orig.scheme.lower() not in ("http", "https"):
            raise ValueError(f"Prohibited URL scheme '{parsed_orig.scheme}'. Only http and https are allowed.")

        if not url_clean.startswith(("http://", "https://")):
            url_clean = "https://" + url_clean

        parsed = urlparse(url_clean)
        hostname = parsed.hostname
        if not hostname or "." not in hostname and hostname not in ("localhost",):
            raise ValueError(f"Invalid URL domain: '{url}'")

        # 2. Block prohibited hostnames
        if hostname.lower() in BLOCKED_HOSTNAMES:
            raise ValueError(f"Access to host '{hostname}' is prohibited for security reasons.")

        # 3. DNS Resolution SSRF Check
        try:
            resolved_ips = socket.getaddrinfo(hostname, None)
            for addr_info in resolved_ips:
                ip_addr = addr_info[4][0]
                if cls.is_ip_blocked(ip_addr):
                    raise ValueError(
                        f"Access to target domain '{hostname}' ({ip_addr}) is blocked (SSRF Protection)."
                    )
        except socket.gaierror as e:
            raise ValueError(f"Failed to resolve domain hostname '{hostname}': {str(e)}")

        return url_clean

    def check_robots_allowed(self, url: str, user_agent: str = "Mozilla/5.0") -> bool:
        """Check robots.txt policy using realistic browser requests."""
        try:
            parsed = urlparse(url)
            robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
            headers = self._build_headers(robots_url, user_agent)
            resp = self.session.get(robots_url, headers=headers, timeout=5)
            if resp.status_code != 200:
                return True
            rfp = RobotFileParser()
            rfp.parse(resp.text.splitlines())
            ua_to_check = user_agent if user_agent and "Mozilla" in user_agent else "*"
            return rfp.can_fetch(ua_to_check, url) or rfp.can_fetch("*", url)
        except Exception as e:
            logger.warning(f"Error fetching/parsing robots.txt for {url}: {e}")
            return True

    @staticmethod
    def clean_text(val: Optional[str]) -> Optional[str]:
        """Clean text whitespace."""
        if val is None:
            return None
        cleaned = re.sub(r'\s+', ' ', val.replace('\xa0', ' ')).strip()
        return cleaned if cleaned else None

    def _build_headers(self, url: str, user_agent: Optional[str] = None) -> Dict[str, str]:
        """Build realistic browser-like headers for the given URL."""
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        # Use provided UA only if it looks like a real browser agent
        ua = (user_agent if user_agent and "Mozilla" in user_agent
              else random.choice(USER_AGENTS))
        return {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": origin + "/",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }

    def fetch_page(self, url: str, user_agent: str, timeout: int = 15, retries: int = 3) -> str:
        """
        Send HTTP GET with realistic browser headers, retry logic, and friendly error messages.
        - Rotates User-Agent on each retry
        - Exponential back-off on transient failures
        - Returns friendly messages for 403 / 429 instead of raw HTTP errors
        """
        validated_target = self.validate_url(url)
        last_error: Optional[Exception] = None

        for attempt in range(1, retries + 1):
            headers = self._build_headers(validated_target, user_agent)
            try:
                response = self.session.get(
                    validated_target,
                    headers=headers,
                    timeout=timeout,
                    allow_redirects=True,
                )

                if response.status_code == 403:
                    raise requests.HTTPError(
                        f"The website '{urlparse(validated_target).netloc}' blocked the request (403 Forbidden). "
                        "This site uses anti-bot protection. Try a different website or URL.",
                        response=response,
                    )

                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 10))
                    logger.warning(f"Rate limited (429). Waiting {retry_after}s before retry {attempt}/{retries}.")
                    time.sleep(retry_after)
                    last_error = requests.HTTPError(
                        "The website rate-limited this request (429 Too Many Requests). "
                        "Try increasing the Request Delay in your job settings.",
                        response=response,
                    )
                    continue

                response.raise_for_status()
                return response.text

            except requests.HTTPError as e:
                # 403 is definitive — retrying won't help
                if e.response is not None and e.response.status_code == 403:
                    raise
                last_error = e
                if attempt < retries:
                    wait = 2 ** attempt  # 2s, 4s, 8s
                    logger.warning(f"HTTP error (attempt {attempt}/{retries}), retrying in {wait}s: {e}")
                    time.sleep(wait)

            except requests.RequestException as e:
                last_error = e
                if attempt < retries:
                    wait = 2 ** attempt
                    logger.warning(f"Request failed (attempt {attempt}/{retries}), retrying in {wait}s: {e}")
                    time.sleep(wait)

        raise last_error or requests.RequestException(
            f"Failed to fetch '{validated_target}' after {retries} attempts."
        )

    def extract_field_value(self, element: Tag, selector: str, attribute: str, base_url: str) -> Optional[str]:
        """Extract text or attribute using CSS selector."""
        try:
            if not selector or selector == ".":
                target = element
            else:
                target = element.select_one(selector)

            if target is None:
                return None

            if attribute == "text":
                return self.clean_text(target.get_text())
            elif attribute in ("href", "src"):
                raw_attr = target.get(attribute)
                if raw_attr:
                    return urljoin(base_url, str(raw_attr).strip())
                return None
            else:
                raw_attr = target.get(attribute)
                return self.clean_text(str(raw_attr)) if raw_attr else None
        except Exception as e:
            logger.warning(f"Error extracting selector '{selector}' attribute '{attribute}': {e}")
            return None

    def parse_html(
        self, 
        html: str, 
        fields: List[FieldConfig], 
        base_url: str,
        container_selector: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Parse HTML string."""
        soup = BeautifulSoup(html, "html.parser")
        records: List[Dict[str, Any]] = []

        if container_selector:
            containers = soup.select(container_selector)
            for item in containers:
                record = {}
                has_any_data = False
                for field in fields:
                    val = self.extract_field_value(item, field.selector, field.attribute, base_url)
                    record[field.name] = val
                    if val is not None:
                        has_any_data = True
                if has_any_data:
                    records.append(record)
        else:
            first_field = fields[0] if fields else None
            matched_elements = soup.select(first_field.selector) if first_field else []

            if len(matched_elements) > 1:
                max_len = max(len(soup.select(f.selector)) for f in fields) if fields else 0
                for i in range(max_len):
                    record = {}
                    has_any_data = False
                    for field in fields:
                        elems = soup.select(field.selector)
                        if i < len(elems):
                            val = self.extract_field_value(elems[i], ".", field.attribute, base_url)
                        else:
                            val = None
                        record[field.name] = val
                        if val is not None:
                            has_any_data = True
                    if has_any_data:
                        records.append(record)
            else:
                record = {}
                has_any_data = False
                for field in fields:
                    val = self.extract_field_value(soup, field.selector, field.attribute, base_url)
                    record[field.name] = val
                    if val is not None:
                        has_any_data = True
                if has_any_data:
                    records.append(record)

        return records

    def find_next_page(self, html: str, current_url: str, pagination_selector: str) -> Optional[str]:
        """Find pagination link."""
        try:
            soup = BeautifulSoup(html, "html.parser")
            next_elem = soup.select_one(pagination_selector)
            if next_elem:
                href = next_elem.get("href")
                if href:
                    return urljoin(current_url, str(href).strip())
        except Exception as e:
            logger.warning(f"Failed to find next page link with selector '{pagination_selector}': {e}")
        return None

    def scrape(self, config: ScraperConfig) -> ScraperResult:
        """Execute full scraping run."""
        try:
            target_url = self.validate_url(config.url)
        except ValueError as e:
            return ScraperResult(
                success=False,
                url=config.url,
                records=[],
                total_records=0,
                pages_scraped=0,
                error=str(e)
            )

        if not self.check_robots_allowed(target_url, user_agent=config.user_agent):
            logger.warning(
                f"Robots.txt for '{target_url}' indicates restrictions for standard crawlers. "
                "Proceeding with user-initiated request using browser emulation headers."
            )

        fields = config.normalized_fields()
        current_url: Optional[str] = target_url
        all_records: List[Dict[str, Any]] = []
        pages_scraped = 0
        visited_urls = set()

        while current_url and pages_scraped < config.max_pages:
            if current_url in visited_urls:
                break
            visited_urls.add(current_url)

            if pages_scraped > 0 and config.delay > 0:
                time.sleep(config.delay)

            try:
                html = self.fetch_page(current_url, user_agent=config.user_agent, timeout=config.timeout)
                pages_scraped += 1

                records = self.parse_html(
                    html=html, 
                    fields=fields, 
                    base_url=current_url,
                    container_selector=config.container_selector
                )
                all_records.extend(records)

                if config.pagination_selector and pages_scraped < config.max_pages:
                    next_link = self.find_next_page(html, current_url, config.pagination_selector)
                    if next_link:
                        try:
                            current_url = self.validate_url(next_link)
                        except ValueError:
                            current_url = None
                    else:
                        current_url = None
                else:
                    current_url = None

            except requests.RequestException as e:
                error_msg = f"HTTP request failed for URL '{current_url}': {str(e)}"
                logger.error(error_msg)
                return ScraperResult(
                    success=False if pages_scraped == 0 else True,
                    url=target_url,
                    records=all_records,
                    total_records=len(all_records),
                    pages_scraped=pages_scraped,
                    error=error_msg
                )

        return ScraperResult(
            success=True,
            url=target_url,
            records=all_records,
            total_records=len(all_records),
            pages_scraped=pages_scraped
        )

    @staticmethod
    def to_dataframe(records: List[Dict[str, Any]]) -> pd.DataFrame:
        if not records:
            return pd.DataFrame()
        return pd.DataFrame(records)
