"""
Tests for the restocking order submission endpoint.
"""
import pytest


class TestRestockingOrderEndpoint:
    """Test suite for POST /api/restocking/orders."""

    def _sample_payload(self, warehouse="San Francisco"):
        return {
            "warehouse": warehouse,
            "items": [
                {"sku": "WDG-001", "name": "Industrial Widget Type A", "quantity": 10, "unit_cost": 45.0, "lead_time_days": 7},
                {"sku": "FLT-405", "name": "Oil Filter Cartridge", "quantity": 5, "unit_cost": 6.25, "lead_time_days": 5}
            ]
        }

    def test_create_restocking_order_happy_path(self, client):
        """Test submitting a valid restocking order."""
        response = client.post("/api/restocking/orders", json=self._sample_payload())
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RESTOCK-2025-")
        assert order["warehouse"] == "San Francisco"
        assert order["customer"] == "Internal Restocking"
        assert order["category"] is None

        expected_total = 10 * 45.0 + 5 * 6.25
        assert abs(order["total_value"] - expected_total) < 0.01

        assert len(order["items"]) == 2
        assert order["items"][0]["sku"] == "WDG-001"
        assert order["items"][0]["quantity"] == 10
        assert order["items"][0]["unit_price"] == 45.0

    def test_create_restocking_order_expected_delivery_uses_max_lead_time(self, client):
        """Test that expected_delivery reflects the slowest item's lead time."""
        response = client.post("/api/restocking/orders", json=self._sample_payload())
        order = response.json()

        order_date = order["order_date"][:10]
        expected_delivery = order["expected_delivery"][:10]
        assert order_date != expected_delivery

        from datetime import datetime
        delta_days = (datetime.fromisoformat(order["expected_delivery"]) - datetime.fromisoformat(order["order_date"])).days
        assert delta_days == 7  # max(7, 5)

    def test_create_restocking_order_empty_items_rejected(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"warehouse": "San Francisco", "items": []})
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data

    def test_create_restocking_order_all_warehouse_defaults(self, client):
        """Test that warehouse 'all' falls back to San Francisco."""
        response = client.post("/api/restocking/orders", json=self._sample_payload(warehouse="all"))
        order = response.json()
        assert order["warehouse"] == "San Francisco"

    def test_submitted_order_retrievable_via_orders_endpoint(self, client):
        """Test that a submitted restocking order shows up under GET /api/orders?status=Submitted."""
        create_response = client.post("/api/restocking/orders", json=self._sample_payload(warehouse="Tokyo"))
        created_order = create_response.json()

        response = client.get("/api/orders", params={"status": "Submitted"})
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        matching = [o for o in data if o["id"] == created_order["id"]]
        assert len(matching) == 1
        assert matching[0]["warehouse"] == "Tokyo"
        assert matching[0]["status"] == "Submitted"


class TestDemandForecastRestockingFields:
    """Test suite verifying demand forecasts carry the fields restocking needs."""

    def test_demand_forecasts_have_unit_cost_and_lead_time(self, client):
        """Test that /api/demand includes unit_cost and lead_time_days."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0

        for forecast in data:
            assert "unit_cost" in forecast
            assert "lead_time_days" in forecast
            assert isinstance(forecast["unit_cost"], (int, float))
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] > 0
