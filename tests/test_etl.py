from src.database.connection import run_query_df
from src.etl.etl_pipeline import compute_quality_score
import pandas as pd


def test_quality_score_calculation():
    df = pd.DataFrame({"a": [1, 2, None], "b": [4, 5, 6]})
    rows, cols, missing, dups, score = compute_quality_score(df)
    assert rows == 3
    assert cols == 2
    assert missing == 1
    assert dups == 0
    assert 0 <= score <= 100


def test_etl_audit_and_dataset_registry_populated():
    runs, _ = run_query_df("SELECT * FROM audit.etl_runs WHERE status = 'completed';")
    assert not runs.empty
    ds, _ = run_query_df("SELECT * FROM audit.dataset_registry;")
    assert not ds.empty
    assert set(ds["synthetic_or_real"]).issubset({"real", "synthetic", "hybrid"})
