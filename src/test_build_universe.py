"""
Unit tests for the sample filters in `build_universe.py`.

Synthetic CRSP rows, so these need no WRDS credentials and run in CI.
"""

import pandas as pd
import pytest

from build_universe import (
    attrition_by_window,
    load_attrition,
    apply_security_type_filter,
    apply_price_filter,
    attach_taq_symbols,
    build_universe,
    filter_attrition,
)

DAY = pd.Timestamp("2005-01-03")


def make_crsp(rows):
    """Build a synthetic CRSP daily frame, filling in sensible defaults."""
    defaults = {
        "dlycaldt": DAY,
        "permno": 10001,
        "ticker": "AAA",
        "primaryexch": "N",
        "sharetype": "NS",
        "securitytype": "EQTY",
        "securitysubtype": "COM",
        "issuertype": "CORP",
        "usincflg": "Y",
        "siccd": 3570,
        "dlyprc": 50.0,
        "dlyprevprc": 50.0,
        "dlyclose": 50.0,
        "dlyopen": 50.0,
        "dlyvol": 100000.0,
        "dlynumtrd": 500,
        "dlycap": 1e9,
        "shrout": 2e7,
        "dlyret": 0.0,
        "dlydelflg": "N",
    }
    return pd.DataFrame([{**defaults, **row} for row in rows])


def make_link(rows):
    """Build a synthetic CRSP-TAQ link frame."""
    defaults = {"date": DAY, "permno": 10001, "sym_root": "AAA", "sym_suffix": ""}
    return pd.DataFrame([{**defaults, **row} for row in rows])


# --------------------------------------------------------------------------
# Share-type screen
# --------------------------------------------------------------------------


def test_security_type_filter_keeps_corporations_and_reits():
    """REITs are ordinary NYSE common shares and must survive."""
    crsp = make_crsp(
        [
            {"permno": 1, "issuertype": "CORP"},
            {"permno": 2, "issuertype": "REIT"},
        ]
    )
    assert sorted(apply_security_type_filter(crsp)["permno"]) == [1, 2]


def test_security_type_filter_keeps_adrs_closed_end_funds_and_foreign():
    """The paper's ~2,000 NYSE stocks include more than US common stock."""
    crsp = make_crsp(
        [
            {"permno": 1},  # ordinary common stock
            {"permno": 2, "sharetype": "AD"},  # ADR
            {"permno": 3, "securitytype": "FUND", "securitysubtype": "CEF"},
            {"permno": 4, "usincflg": "N"},  # foreign incorporated
        ]
    )
    assert apply_security_type_filter(crsp)["permno"].tolist() == [1, 2, 3, 4]


def test_security_type_filter_drops_etfs_and_other_securities():
    crsp = make_crsp(
        [
            {"permno": 1},  # ordinary common stock
            {"permno": 2, "securitytype": "FUND", "securitysubtype": "ETF"},
            {"permno": 3, "securitysubtype": "PFD"},  # not common
            {"permno": 4, "sharetype": "UG"},  # units
        ]
    )
    assert apply_security_type_filter(crsp)["permno"].tolist() == [1]


# --------------------------------------------------------------------------
# The paper's $5 screen
# --------------------------------------------------------------------------


def test_price_filter_uses_the_previous_close_not_todays():
    """The paper screens on the previous day's close."""
    crsp = make_crsp(
        [
            {"permno": 1, "dlyprevprc": 5.01, "dlyprc": 1.00},
            {"permno": 2, "dlyprevprc": 4.99, "dlyprc": 100.00},
        ]
    )
    assert apply_price_filter(crsp)["permno"].tolist() == [1]


def test_price_filter_treats_negative_prices_as_magnitudes():
    """CRSP negates a price to flag a bid-ask midpoint; the sign is not a price."""
    crsp = make_crsp([{"permno": 1, "dlyprevprc": -42.0}])
    assert apply_price_filter(crsp)["permno"].tolist() == [1]


def test_price_filter_drops_rows_with_no_previous_price():
    crsp = make_crsp([{"permno": 1, "dlyprevprc": None}])
    assert apply_price_filter(crsp).empty


def test_price_filter_boundary_is_inclusive():
    crsp = make_crsp([{"permno": 1, "dlyprevprc": 5.0}])
    assert apply_price_filter(crsp)["permno"].tolist() == [1]


# --------------------------------------------------------------------------
# Matching CRSP to TAQ
# --------------------------------------------------------------------------


def test_unique_ticker_becomes_the_taq_symbol():
    crsp = make_crsp([{"permno": 1, "ticker": "IBM"}])
    out = attach_taq_symbols(crsp, make_link([]))
    assert out["symbol"].tolist() == ["IBM"]
    assert out["match_method"].tolist() == ["ticker"]


def test_dual_class_tickers_are_dropped_not_mismatched():
    """Two permnos sharing a ticker must not be guessed at.

    The WRDS link suffix can name a preferred issue rather than a share class
    (Constellation resolves to 'STZ PRA', which is preferred stock), so an
    ambiguous ticker is left unmatched instead of pointing at the wrong
    security's prices.
    """
    crsp = make_crsp(
        [
            {"permno": 1, "ticker": "STZ"},
            {"permno": 2, "ticker": "STZ"},
        ]
    )
    link = make_link(
        [
            {"permno": 1, "sym_root": "STZ", "sym_suffix": "PRA"},
            {"permno": 2, "sym_root": "STZ", "sym_suffix": "B"},
        ]
    )
    out = attach_taq_symbols(crsp, link)
    assert (out["symbol"] == "").all()
    assert (out["match_method"] == "unresolved").all()


def test_dual_class_can_be_resolved_when_explicitly_asked_for():
    crsp = make_crsp([{"permno": 1, "ticker": "BRK"}, {"permno": 2, "ticker": "BRK"}])
    link = make_link(
        [
            {"permno": 1, "sym_root": "BRK", "sym_suffix": "A"},
            {"permno": 2, "sym_root": "BRK", "sym_suffix": "B"},
        ]
    )
    out = attach_taq_symbols(crsp, link, resolve_dual_class=True)
    assert sorted(out["symbol"]) == ["BRK A", "BRK B"]


@pytest.mark.parametrize("resolve", [False, True])
def test_several_link_symbols_for_one_permno_do_not_duplicate_the_row(resolve):
    """The link can list a stock's common and preferred lines under one permno
    (NFS and NFS PRA); merging both used to copy the CRSP row."""
    crsp = make_crsp([{"permno": 84644, "ticker": "NFS"}])
    link = make_link(
        [
            {"permno": 84644, "sym_root": "NFS", "sym_suffix": ""},
            {"permno": 84644, "sym_root": "NFS", "sym_suffix": "PRA"},
        ]
    )
    out = attach_taq_symbols(crsp, link, resolve_dual_class=resolve)
    assert len(out) == 1
    assert out["symbol"].tolist() == ["NFS"]


def test_preferred_suffix_never_resolves_a_dual_class_ticker():
    crsp = make_crsp([{"permno": 1, "ticker": "STZ"}, {"permno": 2, "ticker": "STZ"}])
    link = make_link(
        [
            {"permno": 1, "sym_root": "STZ", "sym_suffix": "PRA"},
            {"permno": 2, "sym_root": "STZ", "sym_suffix": "B"},
        ]
    )
    out = attach_taq_symbols(crsp, link, resolve_dual_class=True).set_index("permno")
    assert out.loc[1, "match_method"] == "unresolved"
    assert out.loc[2, "symbol"] == "STZ B"


def test_same_ticker_on_different_days_is_not_ambiguous():
    """Ambiguity is per day; a ticker reused after a delisting is fine."""
    crsp = make_crsp(
        [
            {"permno": 1, "ticker": "XYZ", "dlycaldt": DAY},
            {"permno": 2, "ticker": "XYZ", "dlycaldt": DAY + pd.Timedelta(days=1)},
        ]
    )
    out = attach_taq_symbols(crsp, make_link([]))
    assert (out["match_method"] == "ticker").all()


# --------------------------------------------------------------------------
# Attrition accounting, which is a graded deliverable
# --------------------------------------------------------------------------


def test_attrition_counts_what_each_step_removed():
    a = make_crsp([{"permno": i} for i in range(1, 11)])
    b = a.head(7)
    c = b.head(4)
    att = filter_attrition([("all", a), ("step b", b), ("step c", c)])

    assert att["stock_days"].tolist() == [10, 7, 4]
    assert att["dropped"].tolist() == [0, 3, 3]
    assert att.loc[1, "pct_dropped"] == pytest.approx(30.0)


def test_build_universe_runs_end_to_end():
    crsp = make_crsp(
        [
            {"permno": 1, "ticker": "IBM", "dlyprevprc": 98.58},
            {"permno": 2, "ticker": "PENNY", "dlyprevprc": 2.0},
            {"permno": 3, "ticker": "ADRCO", "sharetype": "AD"},
            {
                "permno": 4,
                "ticker": "SPY",
                "securitytype": "FUND",
                "securitysubtype": "ETF",
            },
        ]
    )
    universe, attrition = build_universe(crsp, make_link([]))

    assert universe["symbol"].tolist() == ["IBM", "ADRCO"]
    assert universe["prev_close"].tolist() == [pytest.approx(98.58), 50.0]
    assert attrition["step"].iloc[0].startswith("NYSE-listed")
    assert attrition["stock_days"].iloc[-1] == 2


# --------------------------------------------------------------------------
# Attrition per sample window
# --------------------------------------------------------------------------


def _two_window_steps():
    """Three paper-window stock-days, two in 2024 and one in neither window."""
    days = pd.to_datetime(["2005-01-03", "2008-06-02", "2012-12-31",
                           "2024-03-01", "2024-03-04", "2018-05-01"])
    allrows = pd.DataFrame({"dlycaldt": days, "permno": [1, 2, 3, 4, 5, 6]})
    kept = allrows[allrows["permno"].isin([1, 2, 4, 6])]
    return [("all", allrows), ("kept", kept)]


def test_attrition_is_counted_separately_for_each_window():
    att = attrition_by_window(_two_window_steps()).set_index(["window", "step"])
    assert att.loc[("paper", "all"), "stock_days"] == 3
    assert att.loc[("paper", "kept"), "stock_days"] == 2
    assert att.loc[("paper", "kept"), "dropped"] == 1
    assert att.loc[("update", "all"), "stock_days"] == 2
    assert att.loc[("update", "kept"), "stock_days"] == 1
    # The 2018 day belongs to neither window and is in neither count.
    assert att["stock_days"].groupby(level="step").sum()["all"] == 5


def test_a_window_without_data_is_left_out():
    steps = [(name, frame[frame["dlycaldt"].dt.year < 2013])
             for name, frame in _two_window_steps()]
    assert attrition_by_window(steps)["window"].unique().tolist() == ["paper"]


def test_load_attrition_returns_one_window(tmp_path):
    attrition_by_window(_two_window_steps()).to_parquet(
        tmp_path / "universe_attrition.parquet", index=False)
    paper = load_attrition(tmp_path, window="paper")
    assert "window" not in paper.columns
    assert paper["stock_days"].tolist() == [3, 2]
    assert load_attrition(tmp_path, window="update")["stock_days"].tolist() == [2, 1]


def test_load_attrition_refuses_a_pooled_record_from_before_the_split(tmp_path):
    pd.DataFrame({"step": ["all"], "stock_days": [5], "stocks": [5], "dropped": [0],
                  "pct_dropped": [0.0]}).to_parquet(
        tmp_path / "universe_attrition.parquet", index=False)
    with pytest.raises(SystemExit, match="rerun build_universe"):
        load_attrition(tmp_path)


def test_attrition_table_is_written_per_window(tmp_path):
    import table_universe_attrition as tua

    attrition_by_window(_two_window_steps()).to_parquet(
        tmp_path / "universe_attrition.parquet", index=False)
    paper = tua.write_table("paper", data_dir=tmp_path, output_dir=tmp_path)
    update = tua.write_table("update", data_dir=tmp_path, output_dir=tmp_path)
    assert paper.name == "table_universe_attrition.tex"
    assert update.name == "table_universe_attrition_update_window.tex"
    assert "2005--2012" in paper.read_text() and "2024" in update.read_text()


def test_attrition_step_names_are_safe_latex():
    """`Previous close >= $5` has a bare `$`, which broke the compiled table."""
    import table_universe_attrition as tua

    name = tua.latex_step_name("Previous close >= $5")
    assert name.count("$") == 3          # one escaped dollar, one math pair
    assert name.endswith(chr(92) + "$5")
