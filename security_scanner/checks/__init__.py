from .docker_compose import check_docker_compose
from .hardening import check_hardening
from .n8n_workflow import check_n8n_workflow
from .python_code import check_python_file
from .secrets import check_secrets

ALL_CHECKS = [
    check_docker_compose,
    check_n8n_workflow,
    check_python_file,
    check_secrets,
    check_hardening,
]

__all__ = [
    "check_docker_compose",
    "check_n8n_workflow",
    "check_python_file",
    "check_secrets",
    "check_hardening",
    "ALL_CHECKS",
]
