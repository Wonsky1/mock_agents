from __future__ import annotations

from workplace_agent.schemas.email import SearchEmailRequest, SendEmailRequest


async def test_send_and_search(mocks) -> None:
    await mocks.email.send_email(
        SendEmailRequest(
            to=["bob@example.com"],
            subject="Status update",
            body="All deployments green.",
        ),
        sender="alice@example.com",
    )

    results = await mocks.email.search_email(SearchEmailRequest(query="deployments"))
    assert results.emails
    assert results.emails[0].subject == "Status update"
    assert results.emails[0].sender == "alice@example.com"


async def test_search_empty_initially(mocks) -> None:
    res = await mocks.email.search_email(SearchEmailRequest(query="anything"))
    assert res.emails == []


async def test_counters_increment(mocks) -> None:
    await mocks.email.send_email(
        SendEmailRequest(to=["x@e.com"], subject="a", body="b"),
        sender="alice@example.com",
    )
    await mocks.email.send_email(
        SendEmailRequest(to=["y@e.com"], subject="c", body="d"),
        sender="alice@example.com",
    )
    # query must be non-empty; search each term explicitly
    res_a = await mocks.email.search_email(SearchEmailRequest(query="a"))
    res_c = await mocks.email.search_email(SearchEmailRequest(query="c"))
    ids = sorted({e.id for e in (*res_a.emails, *res_c.emails)})
    assert ids == ["eml_000001", "eml_000002"]
