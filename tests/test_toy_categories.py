import pytest

from scripts import add_toy_categories as script
from test_seed import FakeTables, RecordingConnection
from mercadolab import cli

def test_add_categories_preserves_existing_data_and_is_repeatable(monkeypatch):
    tables = FakeTables(categories={3: "Sets y ediciones especiales", 40: "Peluches"})
    connection = RecordingConnection()
    connection.execute = tables.execute
    monkeypatch.setattr(script, "get_db", lambda: connection)
    monkeypatch.setattr(cli, "query", tables.query)
    monkeypatch.setattr(cli, "insert", tables.insert)
    assert script.add_categories() == 2
    assert script.add_categories() == 0
    assert tables.categories == {
        3: "Sets y ediciones especiales",
        40: "Peluches",
        41: "Figuras de acción",
        42: "Vehículos a escala",
    }
    assert tables.users == {} and tables.products == {}
    assert connection.calls == ["commit", "commit"]

def test_add_categories_rolls_back_on_failure(monkeypatch):
    connection = RecordingConnection()
    connection.execute = lambda *args: None
    monkeypatch.setattr(script, "get_db", lambda: connection)

    def fail(name):
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(script, "ensure_category", fail)
    with pytest.raises(RuntimeError, match="synthetic failure"):
        script.add_categories()
    assert connection.calls == ["rollback"]
