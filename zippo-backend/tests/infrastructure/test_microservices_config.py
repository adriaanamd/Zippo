"""Tests verifying the physical 3-service split, Caddy routing, schemas, and Lightsail."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import httpx
import pytest
import yaml

from core_api.main import CORE_ROUTERS
from mobility_api.main import MOBILITY_ROUTERS
from zippo_shared.clients import InternalHttpClient, InternalServiceError
from zippo_shared.config import Settings
from zippo_shared.internal_auth import INTERNAL_KEY_HEADER

BACKEND_DIR = Path(__file__).parents[2]
DEPLOY_DIR = BACKEND_DIR / "deploy"


def _load_migration_0007():
    path = (
        BACKEND_DIR / "database" / "alembic" / "versions" / "0007_service_schemas_and_outbox.py"
    )
    spec = importlib.util.spec_from_file_location("mig_0007", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _route_signatures(routers: list[object]) -> set[tuple[str, str]]:
    sigs: set[tuple[str, str]] = set()
    for router in routers:
        for route in router.routes:  # type: ignore[attr-defined]
            for method in getattr(route, "methods", set()):
                if method in {"HEAD", "OPTIONS"}:
                    continue
                sigs.add((method, route.path))
    return sigs


def test_monolith_shell_is_removed_and_services_are_isolated() -> None:
    assert not (BACKEND_DIR / "src").exists()
    assert not (BACKEND_DIR / "Dockerfile").exists()
    assert (BACKEND_DIR / "packages" / "zippo-shared" / "pyproject.toml").exists()
    for svc in ("core-api", "mobility-api", "worker"):
        assert (BACKEND_DIR / "services" / svc / "Dockerfile").exists()
        assert (BACKEND_DIR / "services" / svc / "pyproject.toml").exists()
    assert (BACKEND_DIR / "database" / "Dockerfile").exists()
    assert (BACKEND_DIR / "database" / "postgres" / "Dockerfile").exists()


def test_core_and_mobility_routers_are_disjoint() -> None:
    core_sigs = _route_signatures(CORE_ROUTERS)
    mobility_sigs = _route_signatures(MOBILITY_ROUTERS)

    assert core_sigs.isdisjoint(mobility_sigs)
    assert len(core_sigs) > 0
    assert len(mobility_sigs) > 0


@pytest.mark.parametrize("caddyfile_name", ["Caddyfile", "Caddyfile.local"])
def test_caddyfile_blocks_internal_routes_and_covers_mobility_routes(caddyfile_name: str) -> None:
    text = (DEPLOY_DIR / caddyfile_name).read_text(encoding="utf-8")
    assert "@internal path /internal /internal/*" in text
    assert (
        "respond @internal 403" in text
        or re.search(r"handle\s+@internal\s*\{\s*respond\s+403\s*\}", text) is not None
    )
    assert "reverse_proxy core-api:8001" in text
    assert "reverse_proxy mobility-api:8002" in text
    assert "/health/mobility" in text

    prefix_match = re.search(r"@mobility_prefix path (.+)", text)
    assert prefix_match is not None
    patterns = prefix_match.group(1).split()
    claim_match = re.search(r"@mobility_claim path_regexp (\S+)", text)
    assert claim_match is not None
    claim_re = re.compile(claim_match.group(1))

    for _method, route_path in _route_signatures(MOBILITY_ROUTERS):
        sample = re.sub(r"\{[^}]+\}", "sample-id", route_path)
        matched_prefix = any(
            sample == pat or (pat.endswith("/*") and sample.startswith(pat[:-1]))
            for pat in patterns
        )
        matched_claim = bool(claim_re.match(sample))
        assert matched_prefix or matched_claim, (
            f"{sample} not routed to mobility-api in {caddyfile_name}"
        )


def test_production_compose_matches_7_dollar_lightsail_and_s3_on() -> None:
    data = yaml.safe_load((DEPLOY_DIR / "compose.production.yml").read_text(encoding="utf-8"))
    services = data["services"]

    assert set(services) == {
        "postgres",
        "migrate",
        "core-api",
        "mobility-api",
        "worker",
        "caddy",
    }
    assert services["core-api"]["build"]["dockerfile"] == "services/core-api/Dockerfile"
    assert services["mobility-api"]["build"]["dockerfile"] == "services/mobility-api/Dockerfile"
    assert services["worker"]["build"]["dockerfile"] == "services/worker/Dockerfile"
    assert services["migrate"]["build"]["dockerfile"] == "database/Dockerfile"
    assert services["postgres"]["build"]["dockerfile"] == "database/postgres/Dockerfile"

    for svc_name in ("postgres", "migrate", "core-api", "mobility-api", "worker", "caddy"):
        assert "mem_limit" in services[svc_name]

    assert services["migrate"]["environment"]["ZIPPO_SERVICE_MODE"] == "migrate"
    assert services["core-api"]["environment"]["ZIPPO_DATABASE_URL"].startswith(
        "postgresql+psycopg://zippo_core:"
    )
    assert services["mobility-api"]["environment"]["ZIPPO_DATABASE_URL"].startswith(
        "postgresql+psycopg://zippo_mobility:"
    )
    assert services["worker"]["environment"]["ZIPPO_DATABASE_URL"].startswith(
        "postgresql+psycopg://zippo_worker:"
    )
    assert (BACKEND_DIR / "database" / "provision_roles.py").exists()

    for svc_name in ("core-api", "mobility-api", "worker"):
        env = services[svc_name]["environment"]
        assert "ZIPPO_INTERNAL_SERVICE_KEY" in env
        assert env["ZIPPO_S3_ENABLED"] == "${ZIPPO_S3_ENABLED:-true}"
        assert env["ZIPPO_MOBILITY_SERVICE_URL"] == "http://mobility-api:8002"
        assert env["ZIPPO_CORE_SERVICE_URL"] == "http://core-api:8001"


def test_local_compose_enables_auto_seed_and_gateway() -> None:
    data = yaml.safe_load((BACKEND_DIR / "docker-compose.yml").read_text(encoding="utf-8"))
    services = data["services"]
    assert set(services) == {
        "postgres",
        "migrate",
        "core-api",
        "mobility-api",
        "worker",
        "gateway",
    }
    assert services["migrate"]["environment"]["ZIPPO_AUTO_SEED"] == "${ZIPPO_AUTO_SEED:-true}"
    assert services["migrate"]["environment"]["ZIPPO_SERVICE_MODE"] == "migrate"
    assert services["core-api"]["environment"]["ZIPPO_DATABASE_URL"].startswith(
        "postgresql+psycopg://zippo_core:"
    )
    assert services["mobility-api"]["environment"]["ZIPPO_DATABASE_URL"].startswith(
        "postgresql+psycopg://zippo_mobility:"
    )
    assert services["worker"]["environment"]["ZIPPO_DATABASE_URL"].startswith(
        "postgresql+psycopg://zippo_worker:"
    )
    assert "8000:8000" in services["gateway"]["ports"]


def test_migration_0007_assigns_every_schema_uniquely() -> None:
    mig = _load_migration_0007()
    schemas = mig.SERVICE_TABLE_SCHEMAS
    assert set(schemas) == {"core", "mobility", "worker"}

    seen: set[str] = set()
    for _schema, tables in schemas.items():
        for table in tables:
            assert table not in seen, f"Duplicate table assignment: {table}"
            seen.add(table)

    assert {"users", "vendors", "products", "orders", "ledger_entries", "audit_log"} <= set(
        schemas["core"]
    )
    assert {"gift_requests", "serviceable_zones", "riders", "dispatch_offers"} <= set(
        schemas["mobility"]
    )
    assert {"jobs", "notifications", "consents"} == set(schemas["worker"])


def test_production_settings_require_strong_internal_key_in_microservice_mode() -> None:
    valid_secret = "a" * 40
    with pytest.raises(ValueError, match="ZIPPO_INTERNAL_SERVICE_KEY"):
        Settings(
            app_env="production",
            service_mode="core",
            api_key=valid_secret,
            jwt_secret_key=valid_secret,
            internal_service_key="short",
            cookie_secure=True,
            require_api_key=True,
            debug=False,
            s3_enabled=False,
        )

    ok = Settings(
        app_env="production",
        service_mode="core",
        api_key=valid_secret,
        jwt_secret_key=valid_secret,
        internal_service_key=valid_secret,
        cookie_secure=True,
        require_api_key=True,
        debug=False,
        s3_enabled=False,
    )
    assert ok.service_mode == "core"


@pytest.mark.asyncio
async def test_internal_http_client_propagates_headers_and_errors() -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["key"] = request.headers.get(INTERNAL_KEY_HEADER, "")
        captured["rid"] = request.headers.get("X-Request-ID", "")
        if request.url.path == "/fail":
            return httpx.Response(503, text="downstream unavailable")
        return httpx.Response(200, json={"ok": True})

    client = InternalHttpClient(
        base_url="http://mobility-api:8002",
        service_key="secret-key",
        service_label="mobility-api",
        transport=httpx.MockTransport(handler),
    )

    result = await client.request_json("GET", "/ok", request_id="req-123")
    assert result == {"ok": True}
    assert captured == {"key": "secret-key", "rid": "req-123"}

    with pytest.raises(InternalServiceError) as exc_info:
        await client.request_json("GET", "/fail")
    assert exc_info.value.status_code == 503
