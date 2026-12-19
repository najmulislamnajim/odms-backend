"""Unit tests for the DA customer search service. No database needed."""
import asyncio
from datetime import date
from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.modules.customer import repository as customer_repo
from app.modules.customer import service as customer_service
from app.modules.customer.schemas import DaCustomerSearchResult

TODAY = date(2026, 12, 19)

ROW = {
    "customer_id": "C001",
    "shop_name": "Rahim Pharmacy",
    "customer_name": None,
    "address": "Mirpur 10",
    "mobile_no": "01700000000",
    "route_code": "R01",
    "is_delivery_pending": True,
    "is_collection_pending": False,
    "has_due": True,
    "has_location": False,
}


@pytest.fixture
def repo_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """Replace the repository query with a fake and record what the service sent it."""
    calls: list[dict] = []

    async def fake_search(db, **kwargs):
        calls.append(kwargs)
        return [ROW]

    monkeypatch.setattr(customer_repo, "search_customers_for_da", fake_search)
    return calls


def _search(term: str) -> list[DaCustomerSearchResult]:
    # The fake repository never touches the session, so None is enough here
    db = cast(AsyncSession, None)
    return asyncio.run(
        customer_service.search_customers_for_da(db, "DA01", "D01", term, 20, today=TODAY)
    )


def test_maps_rows_to_schema(repo_calls: list[dict]):
    result = _search("rahim")

    assert len(result) == 1
    customer = result[0]
    assert isinstance(customer, DaCustomerSearchResult)
    assert customer.shop_name == "Rahim Pharmacy"
    assert customer.is_delivery_pending is True
    assert customer.has_location is False


def test_strips_term_and_passes_da_scope(repo_calls: list[dict]):
    _search("  rahim  ")

    assert repo_calls == [
        {
            "da_code": "DA01",
            "depot_code": "D01",
            "term": "rahim",
            "today": TODAY,
            "limit": 20,
        }
    ]


@pytest.mark.parametrize("term", ["", "   ", " a "])
def test_rejects_too_short_term(repo_calls: list[dict], term: str):
    with pytest.raises(BadRequestError):
        _search(term)

    # The database is never queried for a bad term
    assert repo_calls == []