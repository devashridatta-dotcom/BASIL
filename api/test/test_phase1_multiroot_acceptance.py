"""Multi-root view, repair and export acceptance."""
from http import HTTPStatus

import pytest

from db.models.api import ApiModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.document import DocumentModel
from db.models.sw_requirement import SwRequirementModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.traceability_snippet import TraceabilitySnippetModel
from db.models.user import UserModel
from spdx_manager import SPDXManager, SPDXSnippet


def _context(client_db, user_authentication, tmp_path):
    auth = {"user-id": user_authentication.json["id"], "token": user_authentication.json["token"]}
    user = client_db.session.get(UserModel, auth["user-id"])
    component = ApiModel("railway-multiple-roots", "railway", "1", "", "test", "", "", 0, 0, "", user)
    requirement = SwRequirementModel("Maintain stopping margin", "Emergency braking supervision.", user)
    client_db.session.add_all([component, requirement])
    client_db.session.flush()
    roots, mappings, sources = [], [], []
    for index in range(2):
        source = tmp_path / f"root-{index}.txt"
        source.write_text("alpha beta gamma")
        document = DocumentModel(f"Railway source {index}", "Independent source", "file", "",
                                 str(source), "", 0, 1, user)
        client_db.session.add(document)
        client_db.session.flush()
        root = TraceabilityRootModel(api_id=component.id, work_item_type="document",
                                     work_item_id=document.id, work_item_version=1, order_index=index)
        client_db.session.add(root)
        client_db.session.flush()
        mapping = ApiSwRequirementModel(component, requirement, "alpha", 0, 100, user, root_id=root.id)
        client_db.session.add(mapping)
        client_db.session.add(TraceabilitySnippetModel(component.id, root.id, "beta", 6, user))
        roots.append(root)
        mappings.append(mapping)
        sources.append(source)
    client_db.session.commit()
    return auth, user, component, roots, mappings, sources


def test_dynamic_view_scopes_same_work_item_and_identical_text_to_each_root(
    client, client_db, user_authentication, tmp_path
):
    auth, _, component, roots, mappings, _ = _context(client_db, user_authentication, tmp_path)
    response = client.get("/mapping/root/dynamic-view", query_string={**auth, "api-id": component.id})
    assert response.status_code == HTTPStatus.OK
    assert len(response.json["root_views"]) == 2
    for index, view in enumerate(response.json["root_views"]):
        assert view["root"]["id"] == roots[index].id
        assert view["specification"] == "alpha beta gamma"
        snippets = view["sw_requirements"][0]["snippets"]
        assert [item["relation_id"] for item in snippets] == [mappings[index].id]
        assert {item["root_id"] for item in snippets} == {roots[index].id}
        assert any(section["snippets"] for section in view["sections"])
    selected = client.get("/mapping/root/dynamic-view", query_string={
        **auth, "api-id": component.id, "root-id": roots[1].id,
    })
    assert [view["root"]["id"] for view in selected.json["root_views"]] == [roots[1].id]


def test_repair_changes_only_selected_root_and_preserves_other_offsets(
    client, client_db, user_authentication, tmp_path
):
    auth, _, component, roots, mappings, sources = _context(client_db, user_authentication, tmp_path)
    sources[0].write_text("new alpha beta gamma")
    args = {**auth, "id": component.id, "root-id": roots[0].id}
    checked = client.get("/apis/check-specification", query_string=args)
    assert checked.status_code == HTTPStatus.OK
    assert [item["id"] for item in checked.json["sw-requirements"]["warning"]] == [mappings[0].id]
    assert client.get("/apis/fix-specification-warnings", query_string=args).status_code == HTTPStatus.OK
    client_db.session.expire_all()
    assert mappings[0].offset == 4
    assert mappings[1].offset == 0


def test_html_and_spdx_preserve_distinct_root_and_revision_context(
    client_db, user_authentication, tmp_path
):
    _, user, component, roots, _, sources = _context(client_db, user_authentication, tmp_path)
    html = component.to_html()
    assert "Railway source 0" in html and "Railway source 1" in html
    assert "revision 1" in html
    manager = SPDXManager(user=user, library_name="railway", apis=[component], dbi=client_db)
    snippets = [item for item in manager.sbom if isinstance(item, SPDXSnippet)]
    assert {snippet.from_file.spdx_id for snippet in snippets} == {
        f"spdx:file:basil:api:{component.id}:root:{root.id}" for root in roots
    }
    assert {snippet.name for snippet in snippets} == {str(source) for source in sources}


@pytest.mark.parametrize("item_type", [
    "document", "sw-requirement", "test-case", "test-specification", "justification",
])
def test_root_picker_search_is_authenticated_by_component_read_policy(
    client, client_db, user_authentication, tmp_path, item_type
):
    auth, _, component, _, _, _ = _context(client_db, user_authentication, tmp_path)
    response = client.get("/mapping/roots/work-items", query_string={
        **auth, "api-id": component.id, "work-item-type": item_type, "search": "Railway",
    })
    assert response.status_code == HTTPStatus.OK
    assert isinstance(response.json, list)
