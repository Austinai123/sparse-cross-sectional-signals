"""Measure daily cross-stock predictive influence."""
import numpy as np
import pandas as pd

FORECAST_KEY = ["date", "symbol", "minute"]


def daily_influence(forecasts, selected, candidates):
    """Calculate selection frequency for each candidate stock.

    Finite forecasts of other stocks are opportunities, including
    forecasts that select no predictors. Missing forecasts and own
    forecasts are excluded. Multiple lags of one predictor count once.

    n_target_opportunities counts distinct other targets with at least
    one finite forecast; n_targets_selected counts those reached.
    Influence is missing when there are no forecast opportunities.
    """
    symbols = pd.Index(candidates, name="symbol")
    if symbols.hasnans or not symbols.is_unique:
        raise ValueError("candidate symbols must be unique and non-missing")

    fc = forecasts[FORECAST_KEY + ["forecast"]].copy()
    sel = selected[FORECAST_KEY + ["predictor", "lag"]].copy()

    if fc.empty or fc["date"].nunique() != 1:
        raise ValueError("forecasts must contain one trading day")
    if fc[FORECAST_KEY].isna().any().any() or sel.isna().any().any():
        raise ValueError("forecast and selection keys must be non-missing")
    if fc.duplicated(FORECAST_KEY).any():
        raise ValueError("duplicate forecast keys")
    if not fc["symbol"].isin(symbols).all() or not sel["predictor"].isin(symbols).all():
        raise ValueError("forecast target or predictor is not a candidate")
    if sel.duplicated().any():
        raise ValueError("duplicate predictor-lag selection")
    if not sel["lag"].isin([1, 2, 3]).all():
        raise ValueError("invalid predictor lag")

    if "n_selected" in forecasts:
        expected = forecasts.set_index(FORECAST_KEY)["n_selected"]
        actual = sel.groupby(FORECAST_KEY).size().reindex(
            expected.index, fill_value=0
        )
        if not actual.eq(expected).all():
            raise ValueError("selection counts disagree with forecast file")

    valid = fc.loc[np.isfinite(fc["forecast"]), FORECAST_KEY]

    matched = sel.merge(valid, on=FORECAST_KEY, how="left",
                        indicator=True, validate="many_to_one")
    if not matched["_merge"].eq("both").all():
        raise ValueError("selection without a valid forecast")

    # Exclude self-predictions and count each stock only once per forecast.
    cross = sel.loc[sel["symbol"] != sel["predictor"]]
    cross = cross.drop(columns="lag").drop_duplicates()

    counts = cross.groupby("predictor").size().reindex(symbols, fill_value=0)
    targets = cross.groupby("predictor")["symbol"].nunique().reindex(
        symbols, fill_value=0
    )
    own = valid.groupby("symbol").size().reindex(symbols, fill_value=0)
    opportunities = len(valid) - own
    target_opportunities = valid["symbol"].nunique() - own.gt(0).astype(int)

    return pd.DataFrame({
        "date": fc["date"].iloc[0],
        "symbol": symbols,
        "n_selected": counts.to_numpy(),
        "n_opportunities": opportunities.to_numpy(),
        "n_targets_selected": targets.to_numpy(),
        "n_target_opportunities": target_opportunities.to_numpy(),
        "influence": counts.to_numpy() /
        opportunities.where(opportunities > 0).to_numpy(),
    })
