import ast
from pathlib import Path


def _dashboard_nodes(source: str) -> list[ast.AsyncFunctionDef]:
    tree = ast.parse(source)
    return [
        node
        for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "dashboard"
    ]


def test_app_entrypoint_is_thin_wrapper():
    app_source = Path("app.py").read_text()

    assert "from application import app" in app_source
    assert "def startup_template_self_check" not in app_source
    assert "Template startup self-check found failures but strict mode is disabled" not in app_source
    assert "Template syntax error during startup check" not in app_source
    assert len(app_source.splitlines()) <= 20


def test_application_keeps_startup_check_logic_out_of_entrypoint():
    app_impl_source = Path("application.py").read_text()
    assert "Template startup self-check found failures but strict mode is disabled" not in app_impl_source
    assert "Template syntax error during startup check" not in app_impl_source
    assert "def startup_template_self_check" in app_impl_source
    assert "run_startup_template_self_check" in app_impl_source


def test_main_entrypoint_has_safe_fallback_loader():
    main_source = Path("main.py").read_text()

    assert 'importlib.import_module("application")' in main_source
    assert "def _fallback_startup_app" in main_source
    assert "run_server.py --auto-recover" in main_source
    assert len(main_source.splitlines()) <= 50


def test_run_server_entrypoint_starts_application():
    run_server_source = Path("run_server.py").read_text()

    assert "application:app" in run_server_source
    assert "--auto-recover" in run_server_source
    assert "def _ensure_repair_script_usable" in run_server_source


def test_scripts_run_server_entrypoint_runs_preflight():
    run_server_source = Path("scripts/run_server.py").read_text()

    assert "scripts" in run_server_source
    assert "verify_runtime.py" in run_server_source
    assert "main:app" in run_server_source
    assert "sys.path.insert(0, str(ROOT))" in run_server_source


def test_dashboard_signature_guard():
    candidates = [
        Path("application.py"),
        Path("codexsiem/_routes_part2.py"),
        Path("codexsiem/_routes_src.py"),
    ]
    dashboard_nodes: list[ast.AsyncFunctionDef] = []
    for path in candidates:
        if path.exists():
            dashboard_nodes = _dashboard_nodes(path.read_text())
            if dashboard_nodes:
                break

    assert len(dashboard_nodes) == 1
    arg_names = [arg.arg for arg in dashboard_nodes[0].args.args]
    for required in ("request", "q", "error", "info"):
        assert required in arg_names


def test_app_does_not_inline_startup_template_check_logic():
    app_source = Path("app.py").read_text()

    assert "Template startup self-check found failures but strict mode is disabled" not in app_source
    assert "Template syntax error during startup check" not in app_source
    assert "def startup_template_self_check" not in app_source
