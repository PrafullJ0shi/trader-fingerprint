import duckdb
import pandas as pd
from fingerprint import extract


def make(path):
    rows = []
    t0 = pd.Timestamp("2026-10-20 10:00:00", tz="UTC")
    # wallet W opens a long and closes it 30 s later, wallet V never closes
    def row(addr, coin, side, d, px, sz, sp, pnl, ts, oid):
        return dict(coin=coin, dex="hyperliquid", asset_class="perp", base_symbol=coin, quote_symbol="USDC", price=px, size=sz,
                    side=side, timestamp=ts, direction=d, realized_pnl=pnl, tx_hash="0x0", order_id=oid, trade_id=oid,
                    fee=0.1, fee_token="USDC", address=addr, crossed=True, start_position=sp, client_order_id=None,
                    builder=None, builder_fee=None, deployer_fee=None, priority_gas=None, twap_id=None,
                    is_liquidation=False, liquidation_mark_px=None, liquidation_method=None)
    rows.append(row("W", "BTC", "buy", "Open Long", 100.0, 2.0, 0.0, 0.0, t0, 1))
    rows.append(row("W", "BTC", "sell", "Close Long", 110.0, 2.0, 2.0, 20.0, t0 + pd.Timedelta(seconds=30), 2))
    rows.append(row("V", "ETH", "sell", "Open Short", 50.0, 1.0, 0.0, 0.0, t0, 3))
    pd.DataFrame(rows).to_parquet(path)


def test_extract_one_day(tmp_path):
    src = tmp_path / "fills_2026-10-20.parquet"
    make(src)
    extract.run(src, tmp_path / "out")
    h = duckdb.sql(f"select * from read_parquet('{tmp_path}/out/holds_2026-10-20.parquet') order by address").df()
    v, w = h.iloc[0], h.iloc[1]
    assert w["address"] == "W" and w["n_closed"] == 1 and w["hold_lt1m"] == 1
    assert v["address"] == "V" and v["n_unclosed"] == 1
    wd = duckdb.sql(f"select * from read_parquet('{tmp_path}/out/wallet_day_2026-10-20.parquet') where address='W'").df().iloc[0]
    assert wd["n"] == 2 and wd["pnl"] == 20 and wd["h10"] == 2
