import pytest
from unittest.mock import MagicMock, patch
import sys
import os
import requests

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from scraper.engine import ScrapeHubEngine
from scraper.models import ScraperConfig, FieldConfig

SAMPLE_SINGLE_HTML = """
<!DOCTYPE html>
<html>
<head><title>Test Store</title></head>
<body>
    <div class="product-detail">
        <h1 class="product-title">  Super   Gadget  100 </h1>
        <span class="price">$99.99</span>
        <a class="buy-link" href="/checkout/item-100">Buy Now</a>
        <p class="description">An amazing gadget with&nbsp;great features.</p>
    </div>
</body>
</html>
"""

SAMPLE_LIST_HTML_PAGE1 = """
<!DOCTYPE html>
<html>
<body>
    <div class="products">
        <div class="card">
            <h3 class="name">Product Alpha</h3>
            <span class="cost">$10</span>
            <a class="link" href="/products/alpha">Details</a>
        </div>
        <div class="card">
            <h3 class="name">Product Beta</h3>
            <span class="cost">$20</span>
            <a class="link" href="/products/beta">Details</a>
        </div>
    </div>
    <a class="next-page" href="https://example.com/products?page=2">Next Page</a>
</body>
</html>
"""

SAMPLE_LIST_HTML_PAGE2 = """
<!DOCTYPE html>
<html>
<body>
    <div class="products">
        <div class="card">
            <h3 class="name">Product Gamma</h3>
            <span class="cost">$30</span>
            <a class="link" href="/products/gamma">Details</a>
        </div>
    </div>
</body>
</html>
"""

def test_validate_url():
    engine = ScrapeHubEngine()
    assert engine.validate_url("https://example.com") == "https://example.com"
    assert engine.validate_url("example.com/test") == "https://example.com/test"
    
    with pytest.raises(ValueError):
        engine.validate_url("not_a_url")
    with pytest.raises(ValueError):
        engine.validate_url("")

def test_ssrf_blocking_localhost_and_private_ips():
    """Verify that localhost, loopback, file://, and private IP targets are blocked."""
    engine = ScrapeHubEngine()

    # Non-http/https schemes
    with pytest.raises(ValueError):
        engine.validate_url("file:///etc/passwd")

    # Localhost hostname
    with pytest.raises(ValueError):
        engine.validate_url("http://localhost:8000/api")

    # Loopback IP
    with pytest.raises(ValueError):
        engine.validate_url("http://127.0.0.1/admin")

    # Private IP 10.0.0.1
    with pytest.raises(ValueError):
        engine.validate_url("http://10.0.0.1/secret")

    # Cloud Metadata IP 169.254.169.254
    with pytest.raises(ValueError):
        engine.validate_url("http://169.254.169.254/latest/meta-data/")

def test_clean_text():
    engine = ScrapeHubEngine()
    assert engine.clean_text("   Hello \n World\xa0 ") == "Hello World"
    assert engine.clean_text("") is None
    assert engine.clean_text(None) is None

def test_parse_single_page_html():
    engine = ScrapeHubEngine()
    fields = [
        FieldConfig(name="title", selector=".product-title", attribute="text"),
        FieldConfig(name="price", selector=".price", attribute="text"),
        FieldConfig(name="link", selector=".buy-link", attribute="href"),
        FieldConfig(name="desc", selector=".description", attribute="text"),
        FieldConfig(name="missing", selector=".nonexistent", attribute="text"),
    ]
    
    records = engine.parse_html(
        html=SAMPLE_SINGLE_HTML,
        fields=fields,
        base_url="https://example.com"
    )
    
    assert len(records) == 1
    rec = records[0]
    assert rec["title"] == "Super Gadget 100"
    assert rec["price"] == "$99.99"
    assert rec["link"] == "https://example.com/checkout/item-100"
    assert rec["desc"] == "An amazing gadget with great features."
    assert rec["missing"] is None

def test_parse_container_list_html():
    engine = ScrapeHubEngine()
    fields = [
        FieldConfig(name="name", selector=".name", attribute="text"),
        FieldConfig(name="cost", selector=".cost", attribute="text"),
        FieldConfig(name="link", selector=".link", attribute="href"),
    ]
    
    records = engine.parse_html(
        html=SAMPLE_LIST_HTML_PAGE1,
        fields=fields,
        base_url="https://example.com/catalog",
        container_selector=".card"
    )
    
    assert len(records) == 2
    assert records[0]["name"] == "Product Alpha"
    assert records[0]["cost"] == "$10"
    assert records[0]["link"] == "https://example.com/products/alpha"
    assert records[1]["name"] == "Product Beta"
    assert records[1]["cost"] == "$20"

def test_pagination_link_extraction():
    engine = ScrapeHubEngine()
    next_url = engine.find_next_page(
        html=SAMPLE_LIST_HTML_PAGE1,
        current_url="https://example.com/products?page=1",
        pagination_selector="a.next-page"
    )
    assert next_url == "https://example.com/products?page=2"

def test_full_scrape_with_pagination_mock():
    engine = ScrapeHubEngine()
    
    def mock_get(url, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()
        if "page=2" in url:
            mock_resp.text = SAMPLE_LIST_HTML_PAGE2
        else:
            mock_resp.text = SAMPLE_LIST_HTML_PAGE1
        return mock_resp

    engine.session.get = MagicMock(side_effect=mock_get)

    config = ScraperConfig(
        url="https://example.com/products?page=1",
        fields={
            "name": ".name",
            "cost": ".cost"
        },
        container_selector=".card",
        pagination_selector="a.next-page",
        max_pages=2,
        delay=0.0
    )

    result = engine.scrape(config)
    assert result.success is True
    assert result.total_records == 3
    assert result.pages_scraped == 2
    assert result.records[0]["name"] == "Product Alpha"
    assert result.records[2]["name"] == "Product Gamma"

def test_to_dataframe():
    records = [
        {"title": "Book 1", "price": "$10"},
        {"title": "Book 2", "price": "$15"},
    ]
    df = ScrapeHubEngine.to_dataframe(records)
    assert not df.empty
    assert len(df) == 2
    assert list(df.columns) == ["title", "price"]
