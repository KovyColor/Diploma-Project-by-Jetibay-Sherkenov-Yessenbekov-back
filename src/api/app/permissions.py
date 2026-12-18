"""FR-15: the role model of docs/06 §1 as data.

One entry per endpoint, keyed by the endpoint function's name. The single
``authorize`` dependency (app/auth.py) looks the endpoint up here, and the
permission-matrix test (IT-04) iterates over the same table, so the code and
the test cannot drift apart. An endpoint missing from the table is refused
for every role (fail closed), and the test fails.
"""

from typing import Literal

Role = Literal["administrator", "member", "viewer", "auditor"]
ROLES: tuple[Role, ...] = ("administrator", "member", "viewer", "auditor")

ADMIN: Role = "administrator"
MEMBER: Role = "member"
VIEWER: Role = "viewer"
AUDITOR: Role = "auditor"

# Endpoints reachable without a session.
PUBLIC: frozenset[str] = frozenset({"healthz", "readyz", "login"})

PERMISSIONS: dict[str, frozenset[Role]] = {
    # API-02 auth
    "logout": frozenset(ROLES),
    "me": frozenset(ROLES),
    # API-04 meetings. The Administrator sees the list (to manage and delete
    # meetings later, FR-17) but not the content; the Auditor sees neither.
    "list_meetings": frozenset({ADMIN, MEMBER, VIEWER}),
    "create_meeting": frozenset({MEMBER}),
    "get_meeting": frozenset({MEMBER, VIEWER}),
    "meeting_events": frozenset({MEMBER, VIEWER}),
    # API-13 diagnostics: job and model-run status is an Administrator task.
    "diagnostics": frozenset({ADMIN}),
    # API-03 users and roles
    "list_users": frozenset({ADMIN}),
    "create_user": frozenset({ADMIN}),
    "update_user": frozenset({ADMIN}),
    # API-12 audit log viewer (FR-18)
    "list_audit": frozenset({ADMIN, AUDITOR}),
}
