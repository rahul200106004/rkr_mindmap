import os
import pytest
import logging
from common.configuration import get_env_variable 


def test_get_env_variable_exists(monkeypatch):
    monkeypatch.setenv("TEST_VAR", "test_value")
    assert get_env_variable("TEST_VAR") == "test_value"

def test_get_env_variable_missing(monkeypatch, caplog):
    caplog.set_level(logging.ERROR)
    monkeypatch.delenv("MISSING_VAR", raising=False)
    result = get_env_variable("MISSING_VAR")
    assert result is None
    assert "Environment variable MISSING_VAR not set" in caplog.text
