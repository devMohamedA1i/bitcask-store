# db-bitcask-store

Bitcask-style append-only log key-value store with an in-memory keydir (file/offset/length) and merge compaction. Built with Python for storage engines, SQLite internals, and caching, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Bitcask bets on append-only writes plus a RAM index. Every put/delete appends a framed record and updates the keydir; reads seek directly to the value bytes.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Put and get:

```bash
db-bitcask-store --db ./data put greeting hello --json && db-bitcask-store --db ./data get greeting --json
```

3. Merge-compact:

```bash
db-bitcask-store --db ./data merge --json
```

## Architecture

Records are length-prefixed JSON `[key, value]` (null value = tombstone). Startup replays files newest-position-wins into the keydir. Merge rewrites only live entries into a single fresh file.

## Usage

```python
from db_bitcask_store import BitcaskStore

store = BitcaskStore("./data")
store.put("k", "v")
print(store.get("k"))
```

CLI flags: required `--db DIR`, subcommands `put`, `get`, `delete`, `merge`, `keys`.

## License

Apache-2.0. See [LICENSE](LICENSE).
