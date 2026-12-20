from http import HTTPStatus

from db.models.user import UserModel
from db.models.api import ApiModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.sw_requirement import SwRequirementModel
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
