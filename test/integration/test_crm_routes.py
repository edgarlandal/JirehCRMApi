import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from loguru import logger
from sqlalchemy import event, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.database import get_async_db
from app.main import create_app
from app.modules.auth.infrastructure.services.jwt_token_service import (
    create_access_token,
)
from app.modules.tickets.infrastructure.persistence.models.ticket import Ticket
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.infrastructure.persistence.models import crm_base
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)

RESOURCES = (
    "customers",
    "contacts",
    "services",
    "interactions",
    "appointments",
    "tickets",
    "ticket-comments",
)


# Una edición válida de cada recurso.
PATCHES = {
    "customers": {"name": "Updated"},
    "contacts": {"email": None, "is_active": False},
    "services": {"is_active": False},
    "interactions": {"summary": "Updated"},
    "appointments": {"meeting_url": None},
    "tickets": {"priority": "HIGH"},
    "ticket-comments": {"is_internal": False},
}
MODIFIED = {"detail": "Record was modified"}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def postgres_only(engine_test):
    if engine_test.dialect.name != "postgresql":
        pytest.skip("Requiere PostgreSQL; lo ejecuta verify_crm_migration")


@pytest.fixture
def independent_sessions(postgres_only, client, engine_test, monkeypatch):
    """Cada petición usa su propia conexión, como en producción."""

    async def independent_session():
        async with async_sessionmaker(engine_test, expire_on_commit=False)() as session:
            yield session

    overrides = client._transport.app.dependency_overrides
    monkeypatch.setitem(overrides, get_async_db, independent_session)


@pytest_asyncio.fixture
async def api_crm(client, user_token, admin_token, test_user):
    async def create(resource, payload, token=user_token):
        response = await client.post(
            f"/api/v1/{resource}", json=payload, headers=auth(token)
        )
        assert response.status_code == 201, response.text
        return response.json()

    customer = await create("customers", {"name": "ACME", "customer_type": "COMPANY"})
    contact = await create(
        "contacts",
        {"customer_id": customer["id"], "firstname": "Ana", "email": "ana@example.com"},
    )
    catalog_service = await create("services", {"name": "Support"}, admin_token)
    ticket = await create(
        "tickets",
        {
            "customer_id": customer["id"],
            "contact_id": contact["id"],
            "service_id": catalog_service["id"],
            "subject": "Connection",
            "description": "Offline",
        },
    )
    now = datetime.now(UTC)
    interaction = await create(
        "interactions",
        {
            "customer_id": customer["id"],
            "contact_id": contact["id"],
            "channel": "CALL",
            "summary": "First call",
            "occurred_at": now.isoformat(),
        },
    )
    appointment = await create(
        "appointments",
        {
            "customer_id": customer["id"],
            "contact_id": contact["id"],
            "assigned_to_id": str(test_user.id),
            "title": "Diagnosis",
            "starts_at": now.isoformat(),
            "ends_at": (now + timedelta(hours=1)).isoformat(),
            "meeting_url": "https://example.com/meeting",
        },
    )
    comment = await create(
        "ticket-comments", {"ticket_id": ticket["id"], "body": "Investigating"}
    )
    return dict(
        zip(
            RESOURCES,
            (
                customer,
                contact,
                catalog_service,
                interaction,
                appointment,
                ticket,
                comment,
            ),
        )
    )


@pytest.mark.parametrize("resource,patch", PATCHES.items())
async def test_crm_http_create_read_list_patch(
    client, api_crm, user_token, admin_token, test_user, resource, patch
):
    record = api_crm[resource]
    token = admin_token if resource == "services" else user_token
    path = f"/api/v1/{resource}/{record['id']}"
    response = await client.get(path, headers=auth(user_token))
    assert response.status_code == 200
    assert response.json() == record
    assert "hashed_password" not in response.text
    creator = "author_user_id" if resource == "ticket-comments" else "created_by_id"
    if creator in record:
        assert record[creator] == str(test_user.id)
    response = await client.get(
        f"/api/v1/{resource}", params={"limit": 1}, headers=auth(user_token)
    )
    assert response.status_code == 200
    assert response.json() == {"items": [record], "total": 1, "limit": 1, "offset": 0}
    response = await client.patch(path, json=patch, headers=auth(token))
    assert response.status_code == 200, response.text
    for key, value in patch.items():
        assert response.json()[key] == value


@pytest.mark.parametrize("resource", RESOURCES)
async def test_all_crm_routes_require_authentication(client, resource):
    root = f"/api/v1/{resource}"
    for method, path, payload in (
        ("GET", root, None),
        ("POST", root, {}),
        ("GET", f"{root}/{uuid4()}", None),
        ("PATCH", f"{root}/{uuid4()}", {}),
    ):
        response = await client.request(method, path, json=payload)
        assert response.status_code == 401


@pytest.mark.parametrize("resource", RESOURCES)
async def test_inactive_users_cannot_access_crm(client, disabled_user, resource):
    token = create_access_token({"sub": disabled_user.email})
    response = await client.get(f"/api/v1/{resource}", headers=auth(token))
    assert response.status_code == 400


@pytest.mark.parametrize("resource", RESOURCES)
async def test_query_validation_returns_422(client, user_token, resource):
    for params in (
        {"limit": 101},
        {"offset": -1},
        {"unexpected": "value"},
        {
            "created_from": "2026-10-25T00:00:00Z",
            "created_until": "2026-10-24T00:00:00Z",
        },
        {"created_from": "2026-10-24T12:00:00"},
    ):
        response = await client.get(
            f"/api/v1/{resource}", params=params, headers=auth(user_token)
        )
        assert response.status_code == 422, response.text
    response = await client.get(
        f"/api/v1/{resource}/invalid-uuid", headers=auth(user_token)
    )
    assert response.status_code == 422
    response = await client.get(
        f"/api/v1/{resource}/{uuid4()}", headers=auth(user_token)
    )
    assert response.status_code == 404


async def test_customer_scope_applies_to_all_http_resources(
    client, api_crm, user_token, admin_token, admin_user
):
    customer_id = api_crm["customers"]["id"]
    response = await client.patch(
        f"/api/v1/customers/{customer_id}",
        json={"assigned_to_id": str(admin_user.id)},
        headers=auth(user_token),
    )
    assert response.status_code == 403
    response = await client.patch(
        f"/api/v1/customers/{customer_id}",
        json={"assigned_to_id": str(admin_user.id)},
        headers=auth(admin_token),
    )
    assert response.status_code == 200
    for resource in RESOURCES:
        if resource == "services":
            continue
        path = f"/api/v1/{resource}/{api_crm[resource]['id']}"
        assert (await client.get(path, headers=auth(user_token))).status_code == 404
        assert (
            await client.patch(path, json={}, headers=auth(user_token))
        ).status_code == 404
        response = await client.get(f"/api/v1/{resource}", headers=auth(user_token))
        assert response.json()["total"] == 0
        assert (await client.get(path, headers=auth(admin_token))).status_code == 200
    response = await client.get(
        "/api/v1/ticket-comments",
        params={"ticket_id": api_crm["tickets"]["id"]},
        headers=auth(user_token),
    )
    assert response.status_code == 404
    response = await client.post(
        "/api/v1/ticket-comments",
        json={"ticket_id": api_crm["tickets"]["id"], "body": "Forbidden"},
        headers=auth(user_token),
    )
    assert response.status_code == 404


async def test_catalog_admin_permission_and_archive_actions(
    client, api_crm, user_token, admin_token
):
    root = f"/api/v1/services/{api_crm['services']['id']}"
    for method, path, data in (
        ("POST", "/api/v1/services", {"name": "Forbidden"}),
        ("PATCH", root, {"name": "Forbidden"}),
        ("POST", root + "/deactivate", None),
    ):
        response = await client.request(
            method, path, json=data, headers=auth(user_token)
        )
        assert response.status_code == 403
    for resource, action, key, value, token in (
        ("customers", "archive", "status", "INACTIVE", user_token),
        ("contacts", "deactivate", "is_active", False, user_token),
        ("services", "deactivate", "is_active", False, admin_token),
    ):
        path = f"/api/v1/{resource}/{api_crm[resource]['id']}/{action}"
        assert (await client.post(path)).status_code == 401
        response = await client.post(path, headers=auth(token))
        assert response.status_code == 200
        assert response.json()[key] == value
    response = await client.get(
        "/api/v1/services", params={"is_active": "false"}, headers=auth(user_token)
    )
    assert response.json()["total"] == 1
    response = await client.get(
        "/api/v1/ticket-comments",
        params={"ticket_id": api_crm["tickets"]["id"]},
        headers=auth(user_token),
    )
    assert response.json()["items"][0]["id"] == api_crm["ticket-comments"]["id"]


async def test_http_business_rules_and_internal_fields(client, api_crm, user_token):
    headers = auth(user_token)
    ticket = api_crm["tickets"]
    path = f"/api/v1/tickets/{ticket['id']}"
    for payload in (
        {"created_by_id": str(uuid4())},
        {"resolved_at": None},
        {"subject": None},
        {"subject": " "},
    ):
        assert (
            await client.patch(path, json=payload, headers=headers)
        ).status_code == 422
    assert (
        await client.patch(path, json={"status": "CLOSED"}, headers=headers)
    ).status_code == 409
    for target in ("RESOLVED", "CLOSED", "OPEN"):
        response = await client.patch(path, json={"status": target}, headers=headers)
        assert response.status_code == 200
        assert (response.json()["resolved_at"] is not None) == (target != "OPEN")
        assert (response.json()["closed_at"] is not None) == (target == "CLOSED")
    response = await client.post(
        "/api/v1/customers",
        json={"name": "Other", "customer_type": "PERSON"},
        headers=headers,
    )
    other_id = response.json()["id"]
    response = await client.post(
        "/api/v1/contacts",
        json={"customer_id": other_id, "firstname": "Other"},
        headers=headers,
    )
    assert (
        await client.patch(
            path, json={"contact_id": response.json()["id"]}, headers=headers
        )
    ).status_code == 422
    appointment = api_crm["appointments"]
    response = await client.patch(
        f"/api/v1/appointments/{appointment['id']}",
        json={"ends_at": appointment["starts_at"]},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "resource,payload,status,detail",
    [
        ("services", {"name": "X"}, 403, "Administrator access is required"),
        (
            "customers",
            {"assigned_to_id": None},
            403,
            "Administrator access is required",
        ),
        ("tickets", {"service_id": str(uuid4())}, 404, "Service not found"),
        ("tickets", {"contact_id": str(uuid4())}, 404, "Contact not found"),
        ("tickets", {"assigned_to_id": str(uuid4())}, 404, "Assigned user not found"),
        (
            "tickets",
            {"status": "CLOSED"},
            409,
            "Cannot transition from OPEN to CLOSED",
        ),
        (
            "appointments",
            {"ends_at": "2020-01-01T00:00:00Z"},
            422,
            "ends_at must be after starts_at",
        ),
    ],
)
async def test_business_errors_keep_status_and_message(
    client, api_crm, user_token, resource, payload, status, detail
):
    response = await client.patch(
        f"/api/v1/{resource}/{api_crm[resource]['id']}",
        headers=auth(user_token),
        json=payload,
    )
    assert (response.status_code, response.json()) == (status, {"detail": detail})


async def test_responses_include_related_names_without_query_per_row(
    client, api_crm, user_token, test_user, engine_test
):
    customer, contact = api_crm["customers"], api_crm["contacts"]
    for index in range(3):
        response = await client.post(
            "/api/v1/tickets",
            headers=auth(user_token),
            json={
                "customer_id": customer["id"],
                "subject": f"Extra {index}",
                "description": "Sin relaciones opcionales",
            },
        )
        assert response.status_code == 201
        assert response.json()["customer_name"] == "ACME"
        assert response.json()["contact_name"] is None
        assert response.json()["service_name"] is None
        assert response.json()["assigned_to_name"] is None
        for resource, payload in (
            ("customers", {"name": f"Extra {index}", "customer_type": "PERSON"}),
            (
                "ticket-comments",
                {"ticket_id": api_crm["tickets"]["id"], "body": f"Extra {index}"},
            ),
        ):
            response = await client.post(
                f"/api/v1/{resource}", headers=auth(user_token), json=payload
            )
            assert response.status_code == 201

    related = {"customer_name": "ACME", "created_by_name": "Test User"}
    with_contact = {**related, "contact_name": "Ana"}
    expected = {
        "customers": {"assigned_to_name": "Test User"},
        "ticket-comments": {"author_name": "Test User"},
        "contacts": {"customer_name": "ACME"},
        "interactions": with_contact,
        "appointments": {**with_contact, "assigned_to_name": "Test User"},
        "tickets": {**with_contact, "service_name": "Support"},
    }
    statements = []

    def record_sql(*args):
        statements.append(args[2])

    for resource, names in expected.items():
        event.listen(engine_test.sync_engine, "before_cursor_execute", record_sql)
        try:
            response = await client.get(f"/api/v1/{resource}", headers=auth(user_token))
        finally:
            event.remove(engine_test.sync_engine, "before_cursor_execute", record_sql)
        item = next(
            item
            for item in response.json()["items"]
            if item["id"] == api_crm[resource]["id"]
        )
        assert names.items() <= item.items()
        # Usuario autenticado, total y página, sin importar cuántas filas haya.
        assert len(statements) == 3
        statements.clear()

    response = await client.patch(
        f"/api/v1/contacts/{contact['id']}",
        headers=auth(user_token),
        json={"lastname": "López"},
    )
    assert response.status_code == 200
    response = await client.patch(
        f"/api/v1/tickets/{api_crm['tickets']['id']}",
        headers=auth(user_token),
        json={"assigned_to_id": str(test_user.id), "service_id": None},
    )
    assert response.json()["contact_name"] == "Ana López"
    assert response.json()["assigned_to_name"] == "Test User"
    assert response.json()["service_name"] is None


async def test_author_and_assignee_names_follow_the_saved_record(
    client, api_crm, admin_token, user_token, test_user, admin_user, db_session
):
    customer, comment = api_crm["customers"], api_crm["ticket-comments"]
    path = f"/api/v1/customers/{customer['id']}"
    headers = auth(admin_token)
    assert customer["assigned_to_name"] == "Test User"
    assert comment["author_name"] == "Test User"

    for assignee_id, name in (
        (str(admin_user.id), "Admin User"),
        (None, None),
        (str(test_user.id), "Test User"),
    ):
        response = await client.patch(
            path, headers=headers, json={"assigned_to_id": assignee_id}
        )
        assert response.status_code == 200
        for body in (response.json(), (await client.get(path, headers=headers)).json()):
            assert body["assigned_to_id"] == assignee_id
            assert body["assigned_to_name"] == name

    test_user.is_active = False
    await db_session.commit()
    for resource, field in (
        ("customers", "assigned_to_name"),
        ("ticket-comments", "author_name"),
    ):
        root = f"/api/v1/{resource}"
        detail = await client.get(f"{root}/{api_crm[resource]['id']}", headers=headers)
        listing = await client.get(root, headers=headers)
        assert detail.json()[field] == "Test User"
        assert listing.json()["items"][0][field] == "Test User"

    for status, action in (("INACTIVE", "archive"), ("ACTIVE", None)):
        response = (
            await client.post(f"{path}/{action}", headers=headers)
            if action
            else await client.patch(path, headers=headers, json={"status": status})
        )
        assert response.json()["status"] == status
        assert response.json()["assigned_to_name"] == "Test User"


@pytest.mark.parametrize(
    "resource,field",
    [("customers", "assigned_to_name"), ("ticket-comments", "author_name")],
)
async def test_related_names_are_rejected_as_input(
    client, api_crm, user_token, resource, field
):
    root, headers = f"/api/v1/{resource}", auth(user_token)
    valid = (
        {"name": "Otra", "customer_type": "COMPANY"}
        if resource == "customers"
        else {"ticket_id": api_crm["tickets"]["id"], "body": "Otro"}
    )
    for method, path, payload in (
        ("POST", root, {**valid, field: "Falso"}),
        ("PATCH", f"{root}/{api_crm[resource]['id']}", {field: "Falso"}),
    ):
        response = await client.request(method, path, json=payload, headers=headers)
        assert response.status_code == 422


async def test_catalog_partial_update_and_filters(client, admin_token, user_token):
    created = []
    for name, category in (("Soporte", "TI"), ("Cableado 100%", "Redes")):
        response = await client.post(
            "/api/v1/services",
            headers=auth(admin_token),
            json={"name": name, "category": category, "description": "Detalle"},
        )
        assert response.status_code == 201
        created.append(response.json())
    support, wiring = created

    response = await client.patch(
        f"/api/v1/services/{support['id']}",
        headers=auth(admin_token),
        json={"description": None, "is_active": False},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["updated_at"] > support["updated_at"]
    assert updated == {
        **support,
        "description": None,
        "is_active": False,
        "updated_at": updated["updated_at"],
    }

    for query, expected in (
        ({}, [wiring, updated]),
        ({"limit": 1, "offset": 1}, [updated]),
        ({"search": "redes"}, [wiring]),
        ({"search": "%"}, [wiring]),
        ({"is_active": "false"}, [updated]),
        ({"created_until": "2020-01-01T00:00:00Z"}, []),
    ):
        response = await client.get(
            "/api/v1/services", params=query, headers=auth(user_token)
        )
        assert response.json()["items"] == expected

    for method in ("GET", "PATCH"):
        response = await client.request(
            method,
            f"/api/v1/services/{uuid4()}",
            headers=auth(admin_token),
            **({"json": {}} if method == "PATCH" else {}),
        )
        assert response.status_code == 404
        assert response.json() == {"detail": "Resource not found"}


async def test_contact_partial_update_filters_and_deactivation(
    client, api_crm, admin_token, user_token
):
    headers = auth(user_token)
    ana = api_crm["contacts"]
    response = await client.post(
        "/api/v1/customers",
        headers=auth(admin_token),
        json={"name": "Ajeno", "customer_type": "COMPANY"},
    )
    foreign_id = response.json()["id"]
    payload = {"firstname": "Luis", "lastname": "Mora_1", "phone": "555"}
    response = await client.post(
        "/api/v1/contacts",
        headers=headers,
        json={**payload, "customer_id": foreign_id},
    )
    assert response.status_code == 404
    response = await client.post(
        "/api/v1/contacts",
        headers=auth(admin_token),
        json={**payload, "customer_id": foreign_id},
    )
    foreign = response.json()
    response = await client.post(
        "/api/v1/contacts",
        headers=headers,
        json={**payload, "customer_id": ana["customer_id"]},
    )
    luis = response.json()

    path = f"/api/v1/contacts/{luis['id']}"
    response = await client.patch(path, headers=headers, json={"phone": None})
    assert response.status_code == 200
    updated = response.json()
    assert updated == {**luis, "phone": None, "updated_at": updated["updated_at"]}
    luis = updated

    response = await client.post(
        f"/api/v1/contacts/{ana['id']}/deactivate", headers=headers
    )
    assert response.json()["is_active"] is False
    ana = response.json()
    for token, query, expected in (
        (admin_token, {}, [luis, foreign, ana]),
        (user_token, {}, [luis, ana]),
        (user_token, {"limit": 1, "offset": 1}, [ana]),
        (user_token, {"search": "mora_"}, [luis]),
        (user_token, {"search": "ana@example"}, [ana]),
        (user_token, {"is_active": "false"}, [ana]),
        (user_token, {"customer_id": foreign_id}, []),
        (user_token, {"created_until": "2020-01-01T00:00:00Z"}, []),
    ):
        response = await client.get(
            "/api/v1/contacts", params=query, headers=auth(token)
        )
        assert response.json()["items"] == expected

    # Desactivado no admite asociaciones nuevas, pero conserva las existentes.
    ticket = {
        "customer_id": ana["customer_id"],
        "contact_id": ana["id"],
        "subject": "Nuevo",
        "description": "Detalle",
    }
    response = await client.post("/api/v1/tickets", headers=headers, json=ticket)
    assert response.status_code == 422
    assert response.json() == {"detail": "New associations require an active contact"}
    response = await client.patch(
        f"/api/v1/tickets/{api_crm['tickets']['id']}",
        headers=headers,
        json={"contact_id": ana["id"], "priority": "HIGH"},
    )
    assert response.status_code == 200

    response = await client.patch(
        f"/api/v1/contacts/{ana['id']}", headers=headers, json={"is_active": True}
    )
    assert response.json()["is_active"] is True
    response = await client.post("/api/v1/tickets", headers=headers, json=ticket)
    assert response.status_code == 201


async def test_interaction_history_filters_and_contact_rules(
    client, api_crm, user_token
):
    headers = auth(user_token)
    call, contact = api_crm["interactions"], api_crm["contacts"]

    async def create(resource, payload):
        response = await client.post(
            f"/api/v1/{resource}", headers=headers, json=payload
        )
        assert response.status_code == 201, response.text
        return response.json()

    other = await create("customers", {"name": "Otro", "customer_type": "PERSON"})
    other_contact = await create(
        "contacts", {"customer_id": other["id"], "firstname": "Luis"}
    )
    note = {"channel": "NOTE", "summary": "Nota"}
    old = await create(
        "interactions",
        {
            **note,
            "customer_id": call["customer_id"],
            "occurred_at": "2026-01-10T18:00:00-06:00",
        },
    )
    foreign = await create(
        "interactions",
        {
            **note,
            "customer_id": other["id"],
            "occurred_at": "2026-01-12T00:00:00Z",
        },
    )

    for query, expected in (
        ({}, [foreign, old, call]),
        ({"customer_id": call["customer_id"]}, [old, call]),
        ({"contact_id": contact["id"]}, [call]),
        ({"channel": "NOTE", "customer_id": call["customer_id"]}, [old]),
        # Los límites son inclusivos y se comparan en UTC.
        (
            {
                "occurred_from": "2026-01-11T00:00:00Z",
                "occurred_until": "2026-01-11T00:00:00Z",
            },
            [old],
        ),
        ({"occurred_until": "2026-01-10T23:59:59Z"}, []),
        ({"limit": 1, "offset": 1}, [old]),
    ):
        response = await client.get(
            "/api/v1/interactions", params=query, headers=headers
        )
        assert [item["id"] for item in response.json()["items"]] == [
            item["id"] for item in expected
        ]

    path = f"/api/v1/interactions/{call['id']}"
    wrong_contact = {"contact_id": other_contact["id"]}
    for method, url, payload in (
        ("PATCH", path, wrong_contact),
        (
            "POST",
            "/api/v1/interactions",
            {
                **note,
                **wrong_contact,
                "customer_id": call["customer_id"],
                "occurred_at": "2026-01-10T00:00:00Z",
            },
        ),
    ):
        response = await client.request(method, url, headers=headers, json=payload)
        assert response.status_code == 422
        assert response.json() == {"detail": "Contact must belong to this customer"}

    response = await client.patch(path, headers=headers, json={"contact_id": None})
    assert response.status_code == 200
    assert response.json() == {
        **call,
        "contact_id": None,
        "contact_name": None,
        "updated_at": response.json()["updated_at"],
    }


async def test_appointment_is_moved_filtered_and_keeps_a_valid_interval(
    client, api_crm, user_token, admin_user
):
    headers = auth(user_token)
    today = api_crm["appointments"]
    response = await client.post(
        "/api/v1/appointments",
        headers=headers,
        json={
            "customer_id": today["customer_id"],
            "assigned_to_id": str(admin_user.id),
            "title": "Visita",
            "starts_at": "2026-01-10T10:00:00-06:00",
            "ends_at": "2026-01-10T11:00:00-06:00",
            "meeting_url": "https://example.com/visita",
        },
    )
    assert response.status_code == 201
    visit = response.json()
    assert visit["meeting_url"] == "https://example.com/visita"
    assert visit["assigned_to_name"] == "Admin User"
    path = f"/api/v1/appointments/{visit['id']}"

    # Cada extremo se compara con el valor guardado del otro.
    for patch in (
        {"starts_at": "2026-01-10T17:00:00Z"},
        {"ends_at": "2026-01-10T16:00:00Z"},
    ):
        response = await client.patch(path, headers=headers, json=patch)
        assert response.status_code == 422
        assert response.json() == {"detail": "ends_at must be after starts_at"}
    assert (await client.get(path, headers=headers)).json() == visit

    response = await client.patch(
        path,
        headers=headers,
        json={
            "starts_at": "2026-01-12T10:00:00-06:00",
            "ends_at": "2026-01-12T11:00:00-06:00",
            "status": "CONFIRMED",
            "meeting_url": "https://example.com/nueva",
        },
    )
    assert response.status_code == 200
    moved = response.json()
    assert moved["starts_at"].startswith("2026-01-12T16:00:00")
    assert moved["status"] == "CONFIRMED"
    assert moved["meeting_url"] == "https://example.com/nueva"
    assert moved["title"] == "Visita"

    for query, expected in (
        ({}, [moved, today]),
        ({"status": "CONFIRMED"}, [moved]),
        ({"assigned_to_id": str(admin_user.id)}, [moved]),
        ({"contact_id": today["contact_id"]}, [today]),
        # Los límites son inclusivos y se comparan en UTC.
        (
            {
                "starts_from": "2026-01-12T16:00:00Z",
                "starts_until": "2026-01-12T16:00:00Z",
            },
            [moved],
        ),
        ({"starts_until": "2026-01-12T15:59:59Z"}, []),
    ):
        response = await client.get(
            "/api/v1/appointments", params=query, headers=headers
        )
        assert response.json()["items"] == expected


async def test_appointments_are_ordered_by_start_with_stable_pages(
    client, api_crm, user_token, test_user
):
    headers = auth(user_token)
    root = "/api/v1/appointments"
    # Creadas sin orden de fecha y con empates, que se resuelven por id.
    for day in (3, 1, 2, 1, 1):
        response = await client.post(
            root,
            headers=headers,
            json={
                "customer_id": api_crm["customers"]["id"],
                "assigned_to_id": str(test_user.id),
                "title": "Visita",
                "starts_at": f"2030-01-0{day}T10:00:00Z",
                "ends_at": f"2030-01-0{day}T11:00:00Z",
            },
        )
        assert response.status_code == 201

    async def read_pages(**params):
        items = []
        for offset in (0, 2, 4):
            response = await client.get(
                root,
                headers=headers,
                params={
                    "starts_from": "2030-01-01T00:00:00Z",
                    "limit": 2,
                    "offset": offset,
                    **params,
                },
            )
            assert response.status_code == 200, response.text
            assert response.json()["total"] == 5
            items += response.json()["items"]
        return items

    def keys(items, field):
        return [(item[field], item["id"]) for item in items]

    ascending = keys(await read_pages(order_by="starts_at"), "starts_at")
    assert len(ascending) == 5
    assert ascending == sorted(ascending)
    explicit = await read_pages(order_by="starts_at", order="asc")
    assert keys(explicit, "starts_at") == ascending
    descending = await read_pages(order_by="starts_at", order="desc")
    assert keys(descending, "starts_at") == ascending[::-1]
    default = keys(await read_pages(), "created_at")
    assert default == sorted(default, reverse=True)


@pytest.mark.parametrize(
    "params",
    [
        {"order_by": "title"},
        {"order_by": ""},
        {"order_by": "starts_at", "order": "up"},
        {"order": "desc"},
    ],
)
async def test_appointment_order_only_accepts_listed_values(client, user_token, params):
    response = await client.get(
        "/api/v1/appointments", params=params, headers=auth(user_token)
    )
    assert response.status_code == 422
    assert "Extra inputs" not in response.text


async def test_ticket_defaults_partial_update_and_filters(
    client, api_crm, user_token, test_user
):
    headers = auth(user_token)
    linked = api_crm["tickets"]
    response = await client.post(
        "/api/v1/tickets",
        headers=headers,
        json={
            "customer_id": linked["customer_id"],
            "subject": "Red 100%",
            "description": "Lenta",
        },
    )
    assert response.status_code == 201
    created = response.json()
    assert (created["status"], created["priority"]) == ("OPEN", "NORMAL")
    assert created["resolved_at"] is created["closed_at"] is None

    patch = {"priority": "URGENT", "assigned_to_id": str(test_user.id)}
    response = await client.patch(
        f"/api/v1/tickets/{created['id']}",
        headers=headers,
        json={**patch, "status": "RESOLVED"},
    )
    assert response.status_code == 200
    plain = response.json()
    assert plain["resolved_at"] is not None
    assert plain == {
        **created,
        **patch,
        "status": "RESOLVED",
        "assigned_to_name": "Test User",
        "resolved_at": plain["resolved_at"],
        "updated_at": plain["updated_at"],
    }

    for query, expected in (
        ({}, [plain, linked]),
        ({"limit": 1, "offset": 1}, [linked]),
        ({"search": "100%"}, [plain]),
        ({"status": "RESOLVED"}, [plain]),
        ({"priority": "NORMAL"}, [linked]),
        ({"assigned_to_id": str(test_user.id)}, [plain]),
        ({"contact_id": linked["contact_id"]}, [linked]),
        ({"service_id": linked["service_id"]}, [linked]),
        ({"created_until": "2020-01-01T00:00:00Z"}, []),
    ):
        response = await client.get("/api/v1/tickets", params=query, headers=headers)
        assert response.json()["items"] == expected


@pytest.mark.parametrize(
    "patch,status",
    [
        ({"status": "RESOLVED", "priority": "HIGH"}, 409),
        ({"status": "OPEN"}, 409),
        ({"priority": "HIGH"}, 200),
    ],
)
async def test_ticket_status_changed_after_reading_is_not_overwritten(
    client, api_crm, user_token, db_session, monkeypatch, patch, status
):
    headers = auth(user_token)
    path = f"/api/v1/tickets/{api_crm['tickets']['id']}"
    validate_links = CRMRelations.validate_links

    async def another_request_starts_the_ticket(self, *args):
        await validate_links(self, *args)
        # Sin sincronizar la sesión, que conserva la copia leída antes.
        await db_session.execute(
            update(Ticket).values(status="IN_PROGRESS"),
            execution_options={"synchronize_session": False},
        )
        await db_session.commit()

    monkeypatch.setattr(
        CRMRelations, "validate_links", another_request_starts_the_ticket
    )
    response = await client.patch(path, headers=headers, json=patch)
    assert response.status_code == status
    saved = (await client.get(path, headers=headers)).json()
    assert saved["status"] == "IN_PROGRESS"
    assert saved["resolved_at"] is None
    if status == 409:
        assert response.json() == {"detail": "Record was modified"}
        assert saved["priority"] == "NORMAL"
    else:
        assert saved["priority"] == "HIGH"


@pytest.mark.parametrize("role_token", ["user_token", "admin_token"])
async def test_only_one_simultaneous_ticket_status_change_succeeds(
    client, api_crm, independent_sessions, monkeypatch, request, role_token
):
    headers = auth(request.getfixturevalue(role_token))
    path = f"/api/v1/tickets/{api_crm['tickets']['id']}"
    both_read = asyncio.Barrier(2)
    validate_links = CRMRelations.validate_links

    async def validate_together(self, *args):
        await validate_links(self, *args)
        await both_read.wait()

    monkeypatch.setattr(CRMRelations, "validate_links", validate_together)
    targets = ("IN_PROGRESS", "RESOLVED")
    responses = await asyncio.gather(
        *(
            client.patch(path, headers=headers, json={"status": target})
            for target in targets
        )
    )

    assert sorted(response.status_code for response in responses) == [200, 409]
    winner = next(
        target
        for target, response in zip(targets, responses)
        if response.status_code == 200
    )
    assert (await client.get(path, headers=headers)).json()["status"] == winner


@pytest.mark.parametrize("resource,patch", PATCHES.items())
async def test_stale_edit_is_rejected_without_writing(
    client, api_crm, admin_token, resource, patch
):
    headers = auth(admin_token)
    path = f"/api/v1/{resource}/{api_crm[resource]['id']}"
    stale = {"expected_updated_at": "2020-01-01T00:00:00Z"}
    for payload in ({**patch, **stale}, stale):
        response = await client.patch(path, headers=headers, json=payload)
        assert response.status_code == 409, response.text
        assert response.json() == MODIFIED
    assert (await client.get(path, headers=headers)).json() == api_crm[resource]


@pytest.mark.parametrize("resource,patch", PATCHES.items())
async def test_returned_updated_at_can_be_sent_back_once(
    postgres_only, client, api_crm, admin_token, resource, patch
):
    headers = auth(admin_token)
    record = api_crm[resource]
    path = f"/api/v1/{resource}/{record['id']}"
    version = {"expected_updated_at": record["updated_at"]}

    unchanged = await client.patch(path, headers=headers, json=version)
    assert (unchanged.status_code, unchanged.json()) == (200, record)

    edited = await client.patch(path, headers=headers, json={**patch, **version})
    assert edited.status_code == 200, edited.text
    assert edited.json()["updated_at"] != record["updated_at"]

    repeated = await client.patch(path, headers=headers, json={**patch, **version})
    assert (repeated.status_code, repeated.json()) == (409, MODIFIED)
    assert (await client.get(path, headers=headers)).json() == edited.json()


async def test_one_microsecond_is_enough_to_detect_an_edit(
    postgres_only, client, api_crm, user_token, monkeypatch
):
    """El reloj detenido imita dos ediciones en el mismo microsegundo."""
    headers = auth(user_token)
    path = f"/api/v1/customers/{api_crm['customers']['id']}"
    now = datetime.now(UTC)

    class StoppedClock:
        @staticmethod
        def now(_):
            return now

    monkeypatch.setattr(crm_base, "datetime", StoppedClock)
    first = await client.patch(path, headers=headers, json={"name": "First"})
    second = await client.patch(path, headers=headers, json={"name": "Second"})
    versions = [response.json()["updated_at"] for response in (first, second)]
    elapsed = datetime.fromisoformat(versions[1]) - datetime.fromisoformat(versions[0])
    assert elapsed == timedelta(microseconds=1)

    for version, status in zip(versions, (409, 200)):
        response = await client.patch(
            path,
            headers=headers,
            json={"name": "Third", "expected_updated_at": version},
        )
        assert response.status_code == status


@pytest.mark.parametrize("value", [None, "2027-01-01T10:00:00.123456", "ayer"])
@pytest.mark.parametrize("resource", RESOURCES)
async def test_expected_updated_at_requires_a_date_with_timezone(
    client, api_crm, admin_token, resource, value
):
    response = await client.patch(
        f"/api/v1/{resource}/{api_crm[resource]['id']}",
        headers=auth(admin_token),
        json={"expected_updated_at": value},
    )
    assert response.status_code == 422
    assert "extra_forbidden" not in response.text
    assert "Extra inputs" not in response.text


@pytest.mark.parametrize(
    "resource,patch,status",
    [
        ("tickets", {"status": "CLOSED"}, 409),
        ("appointments", {"ends_at": "2020-01-01T00:00:00Z"}, 409),
        ("interactions", {"contact_id": str(uuid4())}, 409),
        ("customers", {"assigned_to_id": None}, 403),
        ("services", {"name": "Updated"}, 403),
    ],
)
async def test_stale_edit_is_reported_after_permissions_and_before_business_rules(
    client, api_crm, user_token, resource, patch, status
):
    response = await client.patch(
        f"/api/v1/{resource}/{api_crm[resource]['id']}",
        headers=auth(user_token),
        json={**patch, "expected_updated_at": "2020-01-01T00:00:00Z"},
    )
    assert response.status_code == status
    assert (response.json() == MODIFIED) is (status == 409)


@pytest.mark.parametrize("resource", [name for name in RESOURCES if name != "services"])
async def test_stale_edit_does_not_reveal_inaccessible_records(
    client, api_crm, admin_token, admin_user, user_token, resource
):
    response = await client.patch(
        f"/api/v1/customers/{api_crm['customers']['id']}",
        headers=auth(admin_token),
        json={"assigned_to_id": str(admin_user.id)},
    )
    assert response.status_code == 200
    response = await client.patch(
        f"/api/v1/{resource}/{api_crm[resource]['id']}",
        headers=auth(user_token),
        json={"expected_updated_at": "2020-01-01T00:00:00Z"},
    )
    assert response.status_code == 404


@pytest.mark.parametrize("resource", ["customers", "ticket-comments"])
@pytest.mark.parametrize("role_token", ["user_token", "admin_token"])
async def test_only_one_simultaneous_edit_of_the_same_version_succeeds(
    client, api_crm, independent_sessions, monkeypatch, request, role_token, resource
):
    headers = auth(request.getfixturevalue(role_token))
    record = api_crm[resource]
    path = f"/api/v1/{resource}/{record['id']}"
    field = "name" if resource == "customers" else "body"
    both_ready = asyncio.Barrier(2)
    get_for_update = CRMRepository.get_for_update

    async def lock_together(self, *args, **kwargs):
        await both_ready.wait()
        return await get_for_update(self, *args, **kwargs)

    monkeypatch.setattr(CRMRepository, "get_for_update", lock_together)
    responses = await asyncio.gather(
        *(
            client.patch(
                path,
                headers=headers,
                json={field: value, "expected_updated_at": record["updated_at"]},
            )
            for value in ("Ana", "Luis")
        )
    )
    winner, loser = sorted(responses, key=lambda response: response.status_code)
    assert (winner.status_code, loser.status_code) == (200, 409)
    assert loser.json() == MODIFIED
    assert (await client.get(path, headers=headers)).json() == winner.json()


async def test_only_the_author_or_an_admin_can_edit_a_comment(
    client, api_crm, user_token, admin_token, admin_user
):
    user, admin = auth(user_token), auth(admin_token)
    root = "/api/v1/ticket-comments"
    own = f"{root}/{api_crm['ticket-comments']['id']}"
    response = await client.post(
        root,
        headers=admin,
        json={"ticket_id": api_crm["tickets"]["id"], "body": "Del administrador"},
    )
    assert response.status_code == 201
    others = response.json()
    path = f"{root}/{others['id']}"

    # El usuario atiende el ticket y puede leer el comentario, pero no editarlo.
    assert (await client.get(path, headers=user)).json() == others
    stale = {"expected_updated_at": "2020-01-01T00:00:00Z"}
    for payload in ({"body": "Cambiado"}, {"body": "Cambiado", **stale}, {}):
        response = await client.patch(path, headers=user, json=payload)
        assert response.status_code == 403, response.text
    assert (await client.get(path, headers=user)).json() == others

    for headers, body in ((user, "Del autor"), (admin, "Corregido")):
        response = await client.patch(own, headers=headers, json={"body": body})
        assert response.status_code == 200
        assert response.json()["body"] == body
        assert response.json()["author_name"] == "Test User"

    # Sin acceso al ticket no se distingue de un comentario inexistente.
    response = await client.patch(
        f"/api/v1/customers/{api_crm['customers']['id']}",
        headers=admin,
        json={"assigned_to_id": str(admin_user.id)},
    )
    assert response.status_code == 200
    for hidden in (own, path):
        response = await client.patch(hidden, headers=user, json={"body": "Cambiado"})
        assert response.status_code == 404


async def test_customer_partial_update_and_filters(
    client, admin_token, user_token, test_user, admin_user
):
    created = []
    for payload in (
        {"name": "Ana Ruiz", "customer_type": "PERSON", "notes": "Nota"},
        {"name": "ACME", "customer_type": "COMPANY", "tax_id": "ACM_01"},
        {"name": "Sin responsable", "customer_type": "COMPANY"},
    ):
        response = await client.post(
            "/api/v1/customers", headers=auth(admin_token), json=payload
        )
        assert response.status_code == 201
        assert response.json()["created_by_id"] == str(admin_user.id)
        created.append(response.json())
    person, company, unassigned = created

    updated = []
    for record, patch in (
        (person, {"notes": None, "status": "ACTIVE"}),
        (company, {}),
    ):
        response = await client.patch(
            f"/api/v1/customers/{record['id']}",
            headers=auth(admin_token),
            json={**patch, "assigned_to_id": str(test_user.id)},
        )
        assert response.status_code == 200
        assert response.json() == {
            **record,
            **patch,
            "assigned_to_id": str(test_user.id),
            "assigned_to_name": "Test User",
            "updated_at": response.json()["updated_at"],
        }
        updated.append(response.json())
    person, company = updated

    for token, query, expected in (
        (admin_token, {}, [unassigned, company, person]),
        (user_token, {}, [company, person]),
        (user_token, {"limit": 1, "offset": 1}, [person]),
        (user_token, {"search": "acm_"}, [company]),
        (user_token, {"customer_type": "PERSON"}, [person]),
        (user_token, {"status": "ACTIVE"}, [person]),
        (admin_token, {"assigned_to_id": str(test_user.id)}, [company, person]),
        (user_token, {"created_until": "2020-01-01T00:00:00Z"}, []),
    ):
        response = await client.get(
            "/api/v1/customers", params=query, headers=auth(token)
        )
        assert response.json()["items"] == expected

    # Un cliente ajeno responde 404 aunque además falte permiso para reasignar.
    response = await client.patch(
        f"/api/v1/customers/{unassigned['id']}",
        headers=auth(user_token),
        json={"assigned_to_id": str(test_user.id)},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Resource not found"}


async def test_customer_reassignment_and_archive_are_logged_without_personal_data(
    client, api_crm, admin_token, test_user, admin_user
):
    records = []
    sink = logger.add(lambda message: records.append(message.record["extra"]))
    customer_id = api_crm["customers"]["id"]
    try:
        for payload in (
            {"assigned_to_id": str(admin_user.id), "name": "Privado"},
            {"assigned_to_id": str(admin_user.id)},
            {"status": "INACTIVE"},
            {"status": "INACTIVE"},
            {"notes": "Privado"},
        ):
            response = await client.patch(
                f"/api/v1/customers/{customer_id}",
                headers=auth(admin_token),
                json=payload,
            )
            assert response.status_code == 200
    finally:
        logger.remove(sink)

    common = {"actor_id": str(admin_user.id), "customer_id": customer_id}
    logged = [
        {
            key: value
            for key, value in extra.items()
            if key not in {"correlation_id", "serialized"}
        }
        for extra in records
        if str(extra.get("event", "")).startswith("crm.")
    ]
    assert logged == [
        {
            "event": "crm.customer_reassigned",
            **common,
            "previous_assigned_to_id": str(test_user.id),
            "assigned_to_id": str(admin_user.id),
        },
        {"event": "crm.customer_archived", **common},
    ]


@pytest.mark.parametrize("resource", ["appointment", "ticket"])
async def test_reassignments_are_logged_only_when_the_assignee_changes(
    client, api_crm, user_token, test_user, admin_user, resource
):
    record = api_crm[f"{resource}s"]
    previous = record["assigned_to_id"]
    events = []
    sink = logger.add(lambda message: events.append(message.record["extra"]))
    try:
        for payload in (
            {"assigned_to_id": str(admin_user.id), "description": "Privado"},
            {"assigned_to_id": str(admin_user.id)},
            {"description": "Otro dato privado"},
        ):
            response = await client.patch(
                f"/api/v1/{resource}s/{record['id']}",
                headers=auth(user_token),
                json=payload,
            )
            assert response.status_code == 200
    finally:
        logger.remove(sink)

    logged = [
        {
            key: value
            for key, value in extra.items()
            if key not in {"correlation_id", "serialized"}
        }
        for extra in events
        if str(extra.get("event", "")).startswith("crm.")
    ]
    assert logged == [
        {
            "event": f"crm.{resource}_reassigned",
            "actor_id": str(test_user.id),
            f"{resource}_id": record["id"],
            "previous_assigned_to_id": previous,
            "assigned_to_id": str(admin_user.id),
        }
    ]


async def test_relation_removed_before_saving_returns_conflict(
    client, api_crm, user_token, monkeypatch
):
    async def accept_any_user(self, user_id):
        """El usuario se borra justo después de validarlo."""

    monkeypatch.setattr(CRMRelations, "validate_assignee", accept_any_user)
    response = await client.patch(
        f"/api/v1/tickets/{api_crm['tickets']['id']}",
        headers=auth(user_token),
        json={"assigned_to_id": str(uuid4())},
    )
    assert response.status_code == 409
    assert response.json() == {
        "detail": "A referenced record changed or is still in use"
    }


def test_openapi_documents_crm_auth_filters_and_responses():
    schema = create_app().openapi()
    for resource in RESOURCES:
        path = schema["paths"][f"/api/v1/{resource}"]
        assert "201" in path["post"]["responses"]
        assert "requestBody" not in path["get"]
        assert {"limit", "offset", "created_from", "created_until"} <= {
            parameter["name"] for parameter in path["get"]["parameters"]
        }
        for operation in path.values():
            assert operation["security"] == [{"OAuth2PasswordBearer": []}]
