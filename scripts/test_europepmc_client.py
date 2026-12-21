#!/usr/bin/env python3
"""Tests for the Europe PMC client per deep-research/references/europepmc_api_protocol.md."""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.parse
from unittest.mock import MagicMock, patch

import pytest


def _response(payload: dict | list | str) -> MagicMock:
    """Build a urlopen context-manager mock over a JSON payload."""
    mock_response = MagicMock()
    if isinstance(payload, str):
        body = payload.encode("utf-8")
    else:
        body = json.dumps(payload).encode("utf-8")
    mock_response.read.return_value = body
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=None)
    return mock_response


def _hits(*results: dict) -> dict:
    return {
        "version": "6.9",
        "hitCount": len(results),
        "resultList": {"result": list(results)},
    }


def _client(monkeypatch):
    """A client with pacing neutralised, so tests do not sleep 1s per call."""
    from europepmc_client import EuropePmcClient

    client = EuropePmcClient()
    monkeypatch.setattr(client, "_min_interval", 0.0, raising=False)
    return client


_MTR = {
    "id": "21908773",
    "source": "MED",
    "pmid": "21908773",
    "doi": "10.1074/jbc.m111.278846",
    "title": "Evidence for the assembly of a bacterial tripartite multidrug pump "
             "with a stoichiometry of 3:6:3",
    "pubYear": "2011",
    "journalInfo": {"journal": {"title": "The Journal of biological chemistry"}},
}


# --- title search -------------------------------------------------------

def test_title_search_exact_match(monkeypatch):
    """An exact normalized title clears the gate and is returned."""
    with patch("urllib.request.urlopen", return_value=_response(_hits(_MTR))):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is not None
    assert result["pmid"] == "21908773"


def test_title_search_no_match_below_threshold(monkeypatch):
    """A candidate under the 0.70 ratio is not a match."""
    other = dict(_MTR, title="Completely Unrelated Paper Title")
    with patch("urllib.request.urlopen", return_value=_response(_hits(other))):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is None


def test_title_search_rejects_non_exact_high_ratio(monkeypatch):
    """#431 exact-or-bust: a near-title (a correction, a Part II) is refused."""
    near = dict(_MTR, title=_MTR["title"] + " (Part II)")
    with patch("urllib.request.urlopen", return_value=_response(_hits(near))):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is None


def test_title_search_prefers_exact_candidate_over_near_first_hit(monkeypatch):
    """A non-exact first hit does not end the search; the exact #2 is reachable."""
    near = dict(_MTR, pmid="99999999", title=_MTR["title"] + " an addendum")
    with patch("urllib.request.urlopen",
               return_value=_response(_hits(near, _MTR))):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is not None
    assert result["pmid"] == "21908773"


def test_title_search_year_tiebreak(monkeypatch):
    """With two exact titles, the year match wins."""
    wrong_year = dict(_MTR, pmid="88888888", pubYear="1999")
    with patch("urllib.request.urlopen",
               return_value=_response(_hits(wrong_year, _MTR))):
        result = _client(monkeypatch).title_search(_MTR["title"], year=2011)
    assert result is not None
    assert result["pmid"] == "21908773"


@pytest.mark.parametrize("title", [None, "", "   ", "..."])
def test_title_search_skips_empty_normalized_title(monkeypatch, title):
    """#1177: a null or punctuation-only title sends no request at all."""
    with patch("urllib.request.urlopen") as urlopen:
        result = _client(monkeypatch).title_search(title)
    assert result is None
    urlopen.assert_not_called()


def test_title_search_skips_generic_title(monkeypatch):
    """A generic title cannot be promoted without a corroborating identifier."""
    with patch("urllib.request.urlopen") as urlopen:
        result = _client(monkeypatch).title_search("Introduction")
    assert result is None
    urlopen.assert_not_called()


def test_title_search_empty_hitcount_is_a_miss(monkeypatch):
    """hitCount 0 with an empty result list is a miss, not an outage."""
    with patch("urllib.request.urlopen", return_value=_response(_hits())):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is None


def test_title_search_record_without_title_is_not_a_match(monkeypatch):
    """A record whose title is absent cannot be cross-checked."""
    untitled = {k: v for k, v in _MTR.items() if k != "title"}
    with patch("urllib.request.urlopen", return_value=_response(_hits(untitled))):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is None


# --- DOI lookup ---------------------------------------------------------

def test_doi_lookup_match(monkeypatch):
    with patch("urllib.request.urlopen", return_value=_response(_hits(_MTR))):
        result = _client(monkeypatch).doi_lookup_with_title_check(
            "10.1074/jbc.M111.278846", _MTR["title"])
    assert result is not None
    assert result["doi"] == "10.1074/jbc.m111.278846"


def test_doi_lookup_mismatch_is_none(monkeypatch):
    """A DOI that resolves to a different work is DOI_MISMATCH, not a hit."""
    with patch("urllib.request.urlopen", return_value=_response(_hits(_MTR))):
        result = _client(monkeypatch).doi_lookup_with_title_check(
            "10.1074/jbc.M111.278846", "An entirely different paper about kinases")
    assert result is None


def test_doi_lookup_non_exact_title_is_rejected(monkeypatch):
    """#1146: a DOI hit needs an exact normalized title, not just 0.70."""
    with patch("urllib.request.urlopen", return_value=_response(_hits(_MTR))):
        result = _client(monkeypatch).doi_lookup_with_title_check(
            "10.1074/jbc.M111.278846", _MTR["title"] + " revisited")
    assert result is None


@pytest.mark.parametrize("expected_title", [None, "", "  "])
def test_doi_lookup_without_reference_title_is_none(monkeypatch, expected_title):
    """#1163: with no reference title nothing was cross-checked."""
    with patch("urllib.request.urlopen", return_value=_response(_hits(_MTR))):
        result = _client(monkeypatch).doi_lookup_with_title_check(
            "10.1074/jbc.M111.278846", expected_title)
    assert result is None


@pytest.mark.parametrize("doi", ["", "   "])
def test_doi_lookup_skips_blank_doi(monkeypatch, doi):
    with patch("urllib.request.urlopen") as urlopen:
        result = _client(monkeypatch).doi_lookup_with_title_check(
            doi, _MTR["title"])
    assert result is None
    urlopen.assert_not_called()


# --- PMID lookup --------------------------------------------------------

def test_pmid_lookup_match(monkeypatch):
    with patch("urllib.request.urlopen", return_value=_response(_hits(_MTR))) as urlopen:
        result = _client(monkeypatch).pmid_lookup_with_title_check(
            21908773, _MTR["title"])
    assert result is not None
    sent_url = urlopen.call_args[0][0].full_url
    # SRC:MED scopes the external id to the MEDLINE namespace.
    assert "SRC%3AMED" in sent_url


@pytest.mark.parametrize("pmid", ["", "abc", "12a34", "SRC:MED", "12 OR 13"])
def test_pmid_lookup_rejects_non_numeric(monkeypatch, pmid):
    """A non-digit PMID is not a PMID and is never sent as query syntax."""
    with patch("urllib.request.urlopen") as urlopen:
        result = _client(monkeypatch).pmid_lookup_with_title_check(
            pmid, _MTR["title"])
    assert result is None
    urlopen.assert_not_called()


# --- query construction / injection -------------------------------------

def test_title_query_strips_quotes_and_backslashes(monkeypatch):
    """A quote in a title must not close the phrase and leak query syntax."""
    with patch("urllib.request.urlopen", return_value=_response(_hits())) as urlopen:
        _client(monkeypatch).title_search('The "quoted" pump AND SRC:PPR')
    sent_url = urlopen.call_args[0][0].full_url
    query = urllib.parse.unquote_plus(sent_url.split("query=")[1].split("&")[0])
    # Exactly the two quotes this client adds itself.
    assert query.count('"') == 2
    assert query.startswith('TITLE:"') and query.endswith('"')


def test_request_is_fenced_to_the_rest_path(monkeypatch):
    """The host fence also pins the REST path prefix."""
    from europepmc_client import EuropePmcUnavailable, _require_api_url

    _require_api_url(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=x")
    with pytest.raises(EuropePmcUnavailable):
        _require_api_url("https://www.ebi.ac.uk/proteins/api/proteins")
    with pytest.raises(EuropePmcUnavailable):
        _require_api_url("https://example.org/europepmc/webservices/rest/search")
    with pytest.raises(EuropePmcUnavailable):
        _require_api_url(
            "http://www.ebi.ac.uk/europepmc/webservices/rest/search")


def test_polite_email_is_not_in_the_refusal_message():
    """The fair-use email must never reach exception text or a log."""
    from europepmc_client import EuropePmcUnavailable, _require_api_url

    with pytest.raises(EuropePmcUnavailable) as excinfo:
        _require_api_url(
            "https://evil.example/europepmc/webservices/rest/search"
            "?query=x&email=someone%40example.org")
    assert "someone" not in str(excinfo.value)
    assert "example.org" not in str(excinfo.value)


# --- degradation --------------------------------------------------------

def test_http_500_raises_unavailable(monkeypatch):
    from europepmc_client import EuropePmcUnavailable

    err = urllib.error.HTTPError(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search", 500,
        "Server Error", {}, None)
    with patch("urllib.request.urlopen", side_effect=err):
        with pytest.raises(EuropePmcUnavailable):
            _client(monkeypatch).title_search(_MTR["title"])


def test_network_error_raises_unavailable(monkeypatch):
    from europepmc_client import EuropePmcUnavailable

    with patch("urllib.request.urlopen", side_effect=OSError("reset")):
        with pytest.raises(EuropePmcUnavailable):
            _client(monkeypatch).title_search(_MTR["title"])


def test_truncated_body_raises_unavailable(monkeypatch):
    """IncompleteRead does not inherit OSError; it must still degrade."""
    from europepmc_client import EuropePmcUnavailable

    mock_response = MagicMock()
    mock_response.read.side_effect = http.client.IncompleteRead(b"partial")
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=None)
    with patch("urllib.request.urlopen", return_value=mock_response):
        with pytest.raises(EuropePmcUnavailable):
            _client(monkeypatch).title_search(_MTR["title"])


def test_html_error_page_with_200_raises_unavailable(monkeypatch):
    from europepmc_client import EuropePmcUnavailable

    with patch("urllib.request.urlopen",
               return_value=_response("<html>down for maintenance</html>")):
        with pytest.raises(EuropePmcUnavailable):
            _client(monkeypatch).title_search(_MTR["title"])


@pytest.mark.parametrize("payload", [
    {"version": "6.9", "hitCount": 0},                      # no resultList
    {"resultList": []},                                     # wrong type
    {"resultList": {"result": {"pmid": "1"}}},              # result not a list
    {"resultList": {"result": ["21908773"]}},               # non-object entry
    ["not", "an", "object"],                                # top level is a list
])
def test_malformed_200_body_is_not_a_miss(monkeypatch, payload):
    """A malformed 200 must degrade, never reduce to 'no such paper'."""
    from europepmc_client import EuropePmcUnavailable

    with patch("urllib.request.urlopen", return_value=_response(payload)):
        with pytest.raises(EuropePmcUnavailable):
            _client(monkeypatch).title_search(_MTR["title"])


def test_429_retries_then_succeeds(monkeypatch):
    """429 backs off and retries within the shared retry budget."""
    err = urllib.error.HTTPError(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search", 429,
        "Too Many Requests", {}, None)
    responses = [err, err, _response(_hits(_MTR))]

    def _side_effect(*args, **kwargs):
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    with patch("time.sleep"), patch("urllib.request.urlopen",
                                   side_effect=_side_effect):
        result = _client(monkeypatch).title_search(_MTR["title"])
    assert result is not None
    assert responses == []


def test_429_exhausted_raises_unavailable(monkeypatch):
    from europepmc_client import EuropePmcUnavailable

    err = urllib.error.HTTPError(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search", 429,
        "Too Many Requests", {}, None)
    with patch("time.sleep"), patch("urllib.request.urlopen", side_effect=err):
        with pytest.raises(EuropePmcUnavailable):
            _client(monkeypatch).title_search(_MTR["title"])
