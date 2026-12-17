import json

from db_bitcask_store import BitcaskStore
from db_bitcask_store.cli import main


def test_put_get_delete_replay(tmp_path):
    store = BitcaskStore(tmp_path / "db")
    store.put("a", "1")
    store.put("b", "2")
    store.put("a", "overwritten")
    assert store.get("a") == "overwritten"
    reopened = BitcaskStore(tmp_path / "db")
    assert reopened.get("a") == "overwritten"
    reopened.delete("a")
    assert BitcaskStore(tmp_path / "db").get("a") is None
    assert len(reopened) == 1


def test_merge_compacts(tmp_path):
    store = BitcaskStore(tmp_path / "db2")
    for i in range(5):
        store.put("k", f"v{i}")
    store.put("other", "x")
    result = store.merge()
    assert result == {"entries": 2, "files": 1}
    assert store.get("k") == "v4"


def test_cli(tmp_path, capsys):
    db = str(tmp_path / "cli")
    assert main(["--db", db, "put", "k", "v", "--json"]) == 0
    capsys.readouterr()
    assert main(["--db", db, "get", "k", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["value"] == "v"
