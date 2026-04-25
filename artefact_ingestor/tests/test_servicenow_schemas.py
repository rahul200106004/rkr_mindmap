import pytest
from datetime import datetime
from sources.servicenow.schemas import (
    KBArticleBaseInfo,
    KBArticleInfo,
    KBArticleBaseInfoResponse,
    KBArticleInfoResponse
)

def test_kb_article_base_info_valid_date_parsing():
    article = KBArticleBaseInfo(sys_id="123", sys_updated_on="2023-08-01 12:30:45")
    article.parse_dates()
    assert article.sys_updated_on_date == datetime(2023, 8, 1, 12, 30, 45)

def test_kb_article_base_info_invalid_date_parsing():
    article = KBArticleBaseInfo(sys_id="123", sys_updated_on="invalid-date")
    article.parse_dates()
    assert article.sys_updated_on_date is None

def test_kb_article_info_fields():
    article = KBArticleInfo(
        sys_id="abc123",
        text="This is a knowledge base article.",
        number="KB001",
        language="en",
        article_id="A123",
        short_description="Short description of the article"
    )
    assert article.sys_id == "abc123"
    assert article.text == "This is a knowledge base article."
    assert article.number == "KB001"
    assert article.language == "en"
    assert article.article_id == "A123"
    assert article.short_description == "Short description of the article"

def test_kb_article_base_info_response_parse_dates():
    articles = [
        KBArticleBaseInfo(sys_id="1", sys_updated_on="2023-01-01 10:00:00"),
        KBArticleBaseInfo(sys_id="2", sys_updated_on="invalid-date")
    ]
    response = KBArticleBaseInfoResponse(result=articles)
    response.parse_dates()
    assert response.result[0].sys_updated_on_date == datetime(2023, 1, 1, 10, 0, 0)
    assert response.result[1].sys_updated_on_date is None

def test_kb_article_info_response_fields():
    articles = [
        KBArticleInfo(sys_id="1", text="Text 1", number="KB001", language="en", article_id="A1", short_description="Desc 1"),
        KBArticleInfo(sys_id="2", text="Text 2", number="KB002", language="fr", article_id="A2", short_description="Desc 2")
    ]
    response = KBArticleInfoResponse(result=articles)
    assert len(response.result) == 2
    assert response.result[0].number == "KB001"
    assert response.result[1].language == "fr"

def test_kb_article_base_info_response_empty():
    response = KBArticleBaseInfoResponse(result=[])
    response.parse_dates()
    assert response.result == []

def test_kb_article_info_response_empty():
    response = KBArticleInfoResponse(result=[])
    assert response.result == []

def test_kb_article_info_partial_fields():
    article = KBArticleInfo(sys_id="abc123")
    assert article.sys_id == "abc123"
    assert article.text is None
    assert article.number is None
