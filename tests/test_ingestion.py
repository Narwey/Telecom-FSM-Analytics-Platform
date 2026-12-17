from unittest.mock import MagicMock, patch
import pytest
from telecom_fsm.ingestion import ingest


def test_mismatched_insert_rolls_back_before_checkpoint():
    connection = MagicMock()
    cursor = connection.__enter__.return_value.execute
    low, lock, high, prior, total, insert = [MagicMock() for _ in range(6)]
    low.fetchone.return_value = (10,)
    high.fetchone.return_value = (15,)
    prior.fetchone.return_value = None
    total.fetchone.return_value = (5,)
    insert.rowcount = 4
    cursor.side_effect = [low, lock, high, prior, total, insert]
    with patch("telecom_fsm.ingestion.psycopg.connect", return_value=connection):
        with pytest.raises(RuntimeError, match="diverged"):
            ingest("retry-test")
    assert connection.__exit__.call_args.args[0] is RuntimeError
    assert not any("update audit.checkpoint" in str(call) for call in cursor.call_args_list)
