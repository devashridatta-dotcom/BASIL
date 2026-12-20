"""Exercise actual Phase 1 SQL and idempotence on PostgreSQL."""
from pathlib import Path
from uuid import uuid4

from sqlalchemy import text

from db.models.api import ApiModel
from db.models.api_sw_requirement import ApiSwRequirementModel
from db.models.document import DocumentModel
from db.models.db_base import Base
from db.models.sw_requirement import SwRequirementModel
from db.models.traceability_root import TraceabilityRootModel
from db.models.user import UserModel


def test_phase1_sql_migrates_legacy_mappings_without_reassigning_existing_roots(
    client_db, user_authentication, tmp_path
):
    user = client_db.session.query(UserModel).filter_by(
        id=user_authentication.json["id"]
    ).one()
    source = tmp_path / "railway-legacy.txt"
    source.write_text("Emergency braking supervision.")
    component = ApiModel("railway-migration", "railway", "1.0", str(source),
                         "test", "", "", 0, 0, "", user)
    document = DocumentModel("Explicit railway root", "Existing custom root", "file", "",
                             str(source), "", 0, 1, user)
    requirement = SwRequirementModel("Braking requirement", "Apply emergency braking.", user)
    client_db.session.add_all([component, document, requirement])
    client_db.session.flush()
    explicit_root = TraceabilityRootModel(
        api_id=component.id, work_item_type="document", work_item_id=document.id,
        work_item_version=None, order_index=0,
    )
    client_db.session.add(explicit_root)
    client_db.session.flush()
    legacy_mapping = ApiSwRequirementModel(
        component, requirement, "Emergency braking supervision.", 0, 100, user,
    )
    explicit_mapping = ApiSwRequirementModel(
        component, requirement, "Emergency braking supervision.", 0, 100, user,
        root_id=explicit_root.id,
    )
    client_db.session.add_all([legacy_mapping, explicit_mapping])
    client_db.session.commit()
    component_id, explicit_id = component.id, explicit_root.id
    legacy_id, mapping_id = legacy_mapping.id, explicit_mapping.id
    # Release ORM read locks before a separate connection takes DDL locks.
    client_db.session.rollback()
    migration_dir = Path(__file__).resolve().parents[2] / "db" / "models" / "migration"
    for _ in range(2):
        # The scripts contain their own transaction boundary; execute them as
        # production psql would, through an independent connection.
        connection = client_db.engine.raw_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute((migration_dir / "postgres_traceability_roots.sql").read_text())
                cursor.execute((migration_dir / "postgres_safety_assertions.sql").read_text())
            connection.commit()
        finally:
            connection.close()

    client_db.session.expire_all()
    roots = client_db.session.query(TraceabilityRootModel).filter_by(api_id=component_id).all()
    assert len(roots) == 2
    migrated_root = next(root for root in roots if root.id != explicit_id)
    assert client_db.session.get(ApiSwRequirementModel, legacy_id).root_id == migrated_root.id
    assert client_db.session.get(ApiSwRequirementModel, mapping_id).root_id == explicit_id
    history = client_db.session.execute(text(
        "SELECT root_id FROM sw_requirement_mapping_api_history WHERE id = :id"
    ), {"id": legacy_id}).scalars().all()
    assert history == [migrated_root.id]
    assert migrated_root.resolve_work_item(client_db.session)["url"] == str(source)
    version_count = client_db.session.execute(text(
        "SELECT COUNT(*) FROM documents_history WHERE id = :id"
    ), {"id": migrated_root.work_item_id}).scalar_one()
    assert version_count == 1


def test_phase1_sql_creates_new_tables_and_columns_on_a_legacy_schema(client_db):
    migration_dir = Path(__file__).resolve().parents[2] / "db" / "models" / "migration"
    schema = "phase1_migration_" + uuid4().hex
    with client_db.engine.connect() as connection:
        try:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
            connection.exec_driver_sql(f'SET search_path TO "{schema}"')
            Base.metadata.create_all(connection)
            for table in (
                "sw_requirement_mapping_api", "test_specification_mapping_api",
                "test_case_mapping_api", "justification_mapping_api", "document_mapping_api",
            ):
                connection.exec_driver_sql(f'ALTER TABLE "{table}" DROP COLUMN root_id')
                connection.exec_driver_sql(f'ALTER TABLE "{table}_history" DROP COLUMN root_id')
            for table in (
                "traceability_snippets_history", "traceability_snippets", "traceability_roots",
                "safety_assertion_work_item", "safety_assertions_history", "safety_assertions",
            ):
                connection.exec_driver_sql(f'DROP TABLE "{table}"')
            connection.commit()
            for filename in ("postgres_traceability_roots.sql", "postgres_safety_assertions.sql"):
                with connection.connection.cursor() as cursor:
                    cursor.execute((migration_dir / filename).read_text())
            connection.commit()
            tables = set(connection.execute(text(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = :schema"
            ), {"schema": schema}).scalars())
            assert {
                "traceability_roots", "traceability_snippets", "traceability_snippets_history",
                "safety_assertions", "safety_assertions_history", "safety_assertion_work_item",
            }.issubset(tables)
            constraints = connection.execute(text(
                "SELECT COUNT(*) FROM pg_constraint WHERE conrelid = to_regclass(:mapping) "
                "AND confrelid = to_regclass(:root) AND contype = 'f'"
            ), {
                "mapping": schema + ".sw_requirement_mapping_api",
                "root": schema + ".traceability_roots",
            }).scalar_one()
            assert constraints == 1
            root_column = connection.execute(text(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = :schema "
                "AND table_name = 'sw_requirement_mapping_api' AND column_name = 'root_id'"
            ), {"schema": schema}).scalar_one()
            assert root_column == "root_id"
        finally:
            connection.connection.rollback()
            connection.rollback()
            connection.exec_driver_sql("SET search_path TO public")
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            connection.commit()
