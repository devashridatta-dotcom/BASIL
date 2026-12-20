from http import HTTPStatus

import pytest

from db.models.user import UserModel
from db.models.api import ApiModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.sw_requirement import SwRequirementModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.sw_requirement_sw_requirement import SwRequirementSwRequirementModel
from db.models.safety_assertion import (
    SafetyAssertionHistoryModel,
    SafetyAssertionModel,
    SafetyAssertionWorkItemModel,
)

_URL = "/safety-assertions"


def _auth(user_authentication):
    return {
        "user-id": user_authentication.json["id"],
        "token": user_authentication.json["token"],
    }


def test_create_and_version_safety_assertion(client, client_db, user_authentication):
    payload = {
        **_auth(user_authentication),
        "classification": "ASIL-D",
        "rationale": "The braking monitor shall detect loss of sensor input.",
    }
    response = client.post(_URL, json=payload)
    assert response.status_code == HTTPStatus.CREATED
    assertion_id = response.json["id"]
    assert response.json["version"] == 1

    revised = {
        **_auth(user_authentication),
        "id": assertion_id,
        "classification": "ASIL-D",
        "rationale": "The braking monitor shall detect and report loss of sensor input.",
    }
    response = client.put(_URL, json=revised)
    assert response.status_code == HTTPStatus.OK
    assert response.json["version"] == 2

    history = client_db.session.query(SafetyAssertionHistoryModel).filter(
        SafetyAssertionHistoryModel.assertion_id == assertion_id
    ).order_by(SafetyAssertionHistoryModel.version).all()
    assert [row.version for row in history] == [1, 2]
    assert history[0].rationale != history[1].rationale

    response = client.get(
        f"{_URL}/{assertion_id}/history",
        query_string=_auth(user_authentication),
    )
    assert response.status_code == HTTPStatus.OK
    assert [row["version"] for row in response.json] == [2, 1]
    assert response.json[0]["rationale"] == revised["rationale"]


def test_associate_assertion_with_work_item_and_query_usage(
    client, client_db, user_authentication
):
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]
    ).one()
    assertion = SafetyAssertionModel("QM", "The watchdog remains active.", user)
    work_item = SwRequirementModel("Watchdog requirement", "The watchdog remains active.", user)
    api = ApiModel("safety-usage-api", "test-library", "1.0", "",
                   "test-category", "", "", 0, 0, "", user)
    client_db.session.add_all([assertion, work_item, api])
    client_db.session.commit()
    root = TraceabilityRootModel(
        api_id=api.id, work_item_type="sw_requirement",
        work_item_id=work_item.id, work_item_version=None, order_index=0,
    )
    client_db.session.add(root)
    client_db.session.commit()

    response = client.post(
        f"{_URL}/{assertion.id}/work-items",
        json={
            **_auth(user_authentication),
            "work_item_type": "sw-requirement",
            "work_item_id": work_item.id,
            "work_item_version": "1",
            "safety_assertion_version": 1,
        },
    )
    assert response.status_code == HTTPStatus.CREATED
    assert response.json["safety_assertion_version"] == 1

    response = client.get(
        f"{_URL}/{assertion.id}/work-items",
        query_string=_auth(user_authentication),
    )
    assert response.status_code == HTTPStatus.OK
    assert len(response.json) == 1
    assert response.json[0]["work_item_id"] == work_item.id

    assert client_db.session.query(SafetyAssertionWorkItemModel).filter_by(
        safety_assertion_id=assertion.id
    ).count() == 1

    response = client.get(
        "/safety-assertions/usage",
        query_string={**_auth(user_authentication), "api-id": api.id},
    )
    assert response.status_code == HTTPStatus.OK
    assert len(response.json) == 1
    assert response.json[0]["assertion_classification"] == "QM"


@pytest.mark.parametrize("classification,rationale", [
    (None, "Statement"), ([], "Statement"), ({}, "Statement"),
    ("QM", None), ("QM", []), ("", "Statement"), ("QM", ""),
    ("X" * 65, "Statement"),
])
def test_assertion_rejects_invalid_fields(
    client, user_authentication, classification, rationale
):
    response = client.post(_URL, json={
        **_auth(user_authentication), "classification": classification, "rationale": rationale,
    })
    assert response.status_code == HTTPStatus.BAD_REQUEST


def test_revision_links_remain_pinned_and_can_be_removed(
    client, client_db, user_authentication
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    component = ApiModel("railway-pinned-assertion", "railway", "1.0", "",
                         "test", "", "", 0, 0, "", user)
    client_db.session.add(component)
    client_db.session.commit()
    created = client.post(_URL, json={
        **auth, "classification": "SIL-4", "rationale": "Braking supervision is safety relevant.",
    })
    assert created.status_code == HTTPStatus.CREATED
    assertion_id = created.json["id"]
    url = f"{_URL}/{assertion_id}/work-items"
    payload = {
        **auth, "work_item_type": "api", "work_item_id": component.id,
        "work_item_version": "1", "safety_assertion_version": 1,
    }
    linked = client.post(url, json=payload)
    assert linked.status_code == HTTPStatus.CREATED
    link_id = linked.json["id"]
    assert client.post(url, json=payload).status_code == HTTPStatus.CONFLICT
    assert client.post(url, json={
        **payload, "work_item_version": "01",
    }).status_code == HTTPStatus.CONFLICT
    assert client.post(url, json={
        **payload, "safety_assertion_version": "invalid",
    }).status_code == HTTPStatus.BAD_REQUEST
    assert client.delete(_URL, json={
        **auth, "id": assertion_id,
    }).status_code == HTTPStatus.CONFLICT
    assert client.put(_URL, json={
        **auth, "id": assertion_id, "classification": "QM",
        "rationale": "Revised determination pending railway review.",
    }).status_code == HTTPStatus.OK

    usage = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": component.id,
    })
    assert usage.status_code == HTTPStatus.OK
    rows = [row for row in usage.json if row["id"] == link_id]
    assert len(rows) == 1
    assert rows[0]["safety_assertion_version"] == 1
    assert rows[0]["assertion_classification"] == "SIL-4"
    assert rows[0]["assertion_rationale"] == "Braking supervision is safety relevant."

    # Reposting unchanged values must not manufacture another assertion revision.
    unchanged = client.put(_URL, json={
        **auth, "id": assertion_id, "classification": "QM",
        "rationale": "Revised determination pending railway review.",
    })
    assert unchanged.status_code == HTTPStatus.OK
    assert unchanged.json["version"] == 2
    assert client.delete(url, json={
        **auth, "id": link_id,
    }).status_code == HTTPStatus.OK
    assert client.get(url, query_string=auth).json == []
    assert client.get(f"{_URL}/{assertion_id}/history", query_string=auth).status_code == HTTPStatus.OK
    assert client.delete(_URL, json={
        **auth, "id": assertion_id,
    }).status_code == HTTPStatus.OK
    assert client.get(_URL, query_string={
        **auth, "id": assertion_id,
    }).status_code == HTTPStatus.NOT_FOUND


def test_assertion_mutations_require_authentication_and_write_role(
    client, user_authentication, guest_authentication
):
    assert client.post(_URL, json={
        "classification": "QM", "rationale": "Unauthorized",
    }).status_code == HTTPStatus.UNAUTHORIZED
    assert client.post(_URL, json={
        **_auth(guest_authentication), "classification": "QM", "rationale": "Guest",
    }).status_code == HTTPStatus.FORBIDDEN
    created = client.post(_URL, json={
        **_auth(user_authentication), "classification": "QM", "rationale": "Authorized",
    })
    assert created.status_code == HTTPStatus.CREATED
    assertion_id = created.json["id"]
    for method in (client.put, client.delete):
        assert method(_URL, json={
            **_auth(guest_authentication), "id": assertion_id, "rationale": "Changed",
        }).status_code == HTTPStatus.FORBIDDEN
    assert client.delete(f"{_URL}/{assertion_id}/work-items", json={
        **_auth(guest_authentication), "id": 1,
    }).status_code == HTTPStatus.FORBIDDEN


def test_usage_includes_deeply_nested_work_items_and_excludes_other_components(
    client, client_db, user_authentication
):
    auth = _auth(user_authentication)
    user = client_db.session.query(UserModel).filter_by(id=auth["user-id"]).one()
    component = ApiModel("railway-nested-usage", "railway", "1.0", "",
                         "test", "", "", 0, 0, "", user)
    other = ApiModel("unrelated-usage", "railway", "1.0", "",
                     "test", "", "", 0, 0, "", user)
    requirements = [
        SwRequirementModel(f"Nested braking requirement {index}", "Railway test.", user)
        for index in range(3)
    ]
    assertion = SafetyAssertionModel("SIL-4", "Braking sensor integrity is maintained.", user)
    client_db.session.add_all([component, other, assertion, *requirements])
    client_db.session.flush()
    direct = ApiSwRequirementModel(component, requirements[0], "", 0, 100, user)
    client_db.session.add(direct)
    client_db.session.flush()
    child = SwRequirementSwRequirementModel(direct, None, requirements[1], 100, user)
    client_db.session.add(child)
    client_db.session.flush()
    grandchild = SwRequirementSwRequirementModel(None, child, requirements[2], 100, user)
    client_db.session.add(grandchild)
    client_db.session.commit()
    linked = client.post(f"{_URL}/{assertion.id}/work-items", json={
        **auth, "work_item_type": "sw-requirement",
        "work_item_id": requirements[2].id, "work_item_version": "1",
    })
    assert linked.status_code == HTTPStatus.CREATED
    visible = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": component.id,
    })
    assert visible.status_code == HTTPStatus.OK
    assert linked.json["id"] in {row["id"] for row in visible.json}
    unrelated = client.get("/safety-assertions/usage", query_string={
        **auth, "api-id": other.id,
    })
    assert unrelated.status_code == HTTPStatus.OK
    assert unrelated.json == []
