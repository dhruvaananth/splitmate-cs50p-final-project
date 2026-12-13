import pytest
from project import validate_expense, compute_net_balances, generate_settlements


def test_validate_expense():
    record = validate_expense("Hotel Room", "stay", "2400.50", "rahul", "rahul, aman, priya")
    assert record["title"] == "Hotel Room"
    assert record["category"] == "Stay"
    assert record["amount"] == 2400.50
    assert record["payer"] == "Rahul"
    assert record["members"] == ["Rahul", "Aman", "Priya"]

    # Duplicate names in shared list should be deduplicated automatically
    dedup = validate_expense("Snacks", "Food", "100", "Aman", "Aman, Aman, Priya")
    assert dedup["members"] == ["Aman", "Priya"]

    with pytest.raises(ValueError):
        validate_expense("", "Food", "200", "Rahul", "Rahul, Aman")
    with pytest.raises(ValueError):
        validate_expense("Lunch", "Gaming", "200", "Rahul", "Rahul, Aman")
    with pytest.raises(ValueError):
        validate_expense("Cab", "Travel", "-150", "Rahul", "Rahul")
    with pytest.raises(ValueError):
        validate_expense("Cab", "Travel", "250.999", "Rahul", "Rahul")
    with pytest.raises(ValueError):
        validate_expense("Cab", "Travel", "250", "Rahul123", "Rahul")


def test_compute_net_balances():
    sample_expenses = [
        {
            "title": "Dinner",
            "category": "Food",
            "amount": 900.00,
            "payer": "Rahul",
            "members": ["Rahul", "Aman", "Priya"],
        },
        {
            "title": "Auto",
            "category": "Travel",
            "amount": 300.00,
            "payer": "Aman",
            "members": ["Rahul", "Aman", "Priya"],
        },
    ]
    balances = compute_net_balances(sample_expenses)
    assert balances["Rahul"] == 500.00
    assert balances["Aman"] == -100.00
    assert balances["Priya"] == -400.00


def test_generate_settlements():
    balances = {"Rahul": 500.00, "Aman": -100.00, "Priya": -400.00}
    steps = generate_settlements(balances)
    assert "Priya pays Rahul Rs. 400.00" in steps
    assert "Aman pays Rahul Rs. 100.00" in steps
    assert len(steps) == 2

    settled = {"Rahul": 0.00, "Aman": 0.00}
    assert generate_settlements(settled) == []
