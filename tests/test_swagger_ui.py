"""Swagger UI served from the contract, with bundled assets (ticket #19).

Course: Ch. 2 §2.8 (the published contract drives the client workflow). No
course example serves Swagger UI; assets are vendored so the demo works offline.
"""

from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import pytest

from clearfolio.app import create_app
from contract import CONTRACT_PATH

PAGE = "/docs"


class AssetCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("src"):
            self.urls.append(attrs["src"])
        elif tag == "link" and attrs.get("href"):
            self.urls.append(attrs["href"])
        elif tag in ("img", "source", "iframe") and attrs.get("src"):
            self.urls.append(attrs["src"])


@pytest.fixture
def client():
    return create_app().test_client()


def page_assets(client):
    response = client.get(PAGE)
    collector = AssetCollector()
    collector.feed(response.get_data(as_text=True))
    return [urljoin(PAGE, url) for url in collector.urls]


def test_swagger_ui_page_is_html_with_only_same_origin_urls(client):
    response = client.get(PAGE)
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    text = response.get_data(as_text=True)
    assert "http://" not in text and "https://" not in text and "//cdn" not in text
    raw = AssetCollector()
    raw.feed(text)
    assert raw.urls, "page references no assets"
    for url in raw.urls:
        parsed = urlparse(url)
        assert not parsed.scheme and not parsed.netloc, f"external asset: {url}"
        assert not url.startswith("//"), f"protocol-relative asset: {url}"


def test_openapi_document_is_byte_identical_to_the_contract(client):
    response = client.get("/openapi.yaml")
    assert response.status_code == 200
    assert response.get_data() == CONTRACT_PATH.read_bytes()


def test_page_loads_the_served_contract(client):
    text = client.get(PAGE).get_data(as_text=True)
    assert "/openapi.yaml" in text


def test_page_turns_off_the_online_validator_badge(client):
    # Swagger UI 4.x otherwise requests validator.swagger.io for non-localhost hosts.
    assert "validatorUrl: null" in client.get(PAGE).get_data(as_text=True)


def test_page_keeps_authorization_out_of_browser_storage(client):
    # persistAuthorization would copy the bearer token into localStorage (#22).
    text = client.get(PAGE).get_data(as_text=True)
    assert "persistAuthorization: false" in text
    assert "persistAuthorization: true" not in text


def test_every_referenced_asset_is_served(client):
    urls = page_assets(client)
    assert any(url.endswith(".js") for url in urls)
    assert any(url.endswith(".css") for url in urls)
    for url in urls:
        response = client.get(url)
        assert response.status_code == 200, url
        assert len(response.get_data()) > 0, url


def test_asset_route_does_not_escape_the_vendor_directory(client):
    assert client.get("/docs/assets/../../app.py").status_code == 404
    assert client.get("/docs/assets/%2e%2e/app.py").status_code == 404


def test_contract_declares_the_bearer_scheme_the_page_will_offer(client):
    text = client.get("/openapi.yaml").get_data(as_text=True)
    assert "bearerAuth" in text and "scheme: bearer" in text
