"""Step 1: squeeze one daily fills parquet into small per-wallet tables.

Reads the parquet read-only through duckdb. Writes five small parquet files per day
into the work folder: wallet-day totals, wallet-day-coin totals, position episodes
(hold times), the two best orders of each wallet-day, and an hourly activity count.
"""
import sys
from pathlib import Path
import duckdb

MAJORS = ("BTC", "ETH")

DAY_SQL = """
create temp table f as
select address, coin, dex, asset_class, cast(price as double) px, cast(size as double) sz,
       side, epoch(timestamp) ts, direction, cast(realized_pnl as double) pnl,
       cast(fee as double) fee, order_id, trade_id, crossed,
       cast(start_position as double) sp, twap_id, is_liquidation
from read_parquet('{src}')
where address is not null;

create temp table w as
select address, '{day}' as day,
  count(*) n, sum(px*sz) notional,
  sum(case when px*sz < 100 then 1 else 0 end) s_lt100,
  sum(case when px*sz >= 100 and px*sz < 1000 then 1 else 0 end) s_100_1k,
  sum(case when px*sz >= 1000 and px*sz < 10000 then 1 else 0 end) s_1k_10k,
  sum(case when px*sz >= 10000 and px*sz < 100000 then 1 else 0 end) s_10k_100k,
  sum(case when px*sz >= 100000 then 1 else 0 end) s_ge100k,
  sum(ln(greatest(px*sz,0.01))) sum_logn, sum(ln(greatest(px*sz,0.01))*ln(greatest(px*sz,0.01))) sum_logn2,
  sum(case when direction in ('Open Long','Long > Short') then px*sz else 0 end) open_long_notional,
  sum(case when direction in ('Open Short','Short > Long') then px*sz else 0 end) open_short_notional,
  sum(case when crossed then 0 else 1 end) n_maker,
  count(distinct order_id) n_orders,
  sum(case when twap_id is not null then 1 else 0 end) n_twap,
  sum(pnl) pnl, sum(fee) fee,
  sum(case when direction like 'Close%' and pnl > 0 then 1 else 0 end) n_win,
  sum(case when direction like 'Close%' and pnl < 0 then 1 else 0 end) n_loss,
  sum(case when pnl > 0 then pnl else 0 end) gross_win,
  sum(case when pnl < 0 then -pnl else 0 end) gross_loss,
  sum(case when is_liquidation then 1 else 0 end) n_liq,
  count(distinct coin) n_coins,
  max(px*sz) max_fill_notional,
  {hours}
from f group by address;

create temp table c as
select address, '{day}' as day, coin, any_value(dex) dex, any_value(asset_class) asset_class,
       count(*) n, sum(px*sz) notional, sum(pnl) pnl
from f group by address, coin;

create temp table ev as
select address, coin, ts, trade_id,
  case when sp = 0 then 1 else 0 end is_open,
  case when abs(sp + (case when side='buy' then sz else -sz end)) < 1e-9 then 1 else 0 end is_zero
from f;

create temp table ep as
select address, coin, ep,
  min(case when is_open=1 then ts end) t_open,
  min(case when is_zero=1 then ts end) t_close
from (select *, sum(is_open) over (partition by address, coin order by ts, trade_id) ep from ev)
where ep > 0 group by address, coin, ep;

create temp table h as
select address, '{day}' as day,
  count(*) n_ep,
  sum(case when t_close is not null then 1 else 0 end) n_closed,
  sum(case when t_close is not null then ln(1 + greatest(t_close - t_open, 0)) else 0 end) sum_log_hold,
  sum(case when t_close is not null and t_close - t_open < 60 then 1 else 0 end) hold_lt1m,
  sum(case when t_close is not null and t_close - t_open >= 60 and t_close - t_open < 3600 then 1 else 0 end) hold_1m_1h,
  sum(case when t_close is not null and t_close - t_open >= 3600 then 1 else 0 end) hold_ge1h,
  sum(case when t_close is null then 1 else 0 end) n_unclosed
from ep group by address;

create temp table o as
select address, '{day}' as day, order_id, opnl from (
  select address, order_id, opnl, row_number() over (partition by address order by opnl desc) r
  from (select address, order_id, sum(pnl) opnl from f group by address, order_id)
) where r <= 2;

create temp table t as
select address, cast(floor(ts/3600) as bigint) hr, count(*) n from f group by address, hr;
"""


def run(src: Path, out: Path, threads=4, mem="6GB"):
    day = src.stem.split("_")[-1]
    out.mkdir(parents=True, exist_ok=True)
    if (out / f"hourly_{day}.parquet").exists():
        return day, "skip"
    con = duckdb.connect()
    con.execute(f"set threads={threads}; set memory_limit='{mem}'; set temp_directory='{out}/tmp'")
    hours = ", ".join(f"sum(case when hour(to_timestamp(ts)) = {h} then 1 else 0 end) h{h:02d}" for h in range(24))
    # hour() on a timestamp with tz depends on session tz; the session is pinned to UTC
    con.execute("set TimeZone='UTC'")
    for stmt in DAY_SQL.format(src=src, day=day, hours=hours).split(";\n\n"):
        con.execute(stmt)
    for t, name in (("w", "wallet_day"), ("c", "coin_day"), ("h", "holds"), ("o", "orders"), ("t", "hourly")):
        con.execute(f"copy {t} to '{out}/{name}_{day}.parquet' (format parquet)")
    return day, con.execute("select count(*) from w").fetchone()[0]


if __name__ == "__main__":
    src_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    for p in sorted(src_dir.glob("fills_2026-*.parquet")):
        print(*run(p, out), flush=True)
