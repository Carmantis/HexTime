"""Reports limited to the projects the user picked.

The Reports view asks which projects a PDF covers. Picking all of them is the
same report as picking none at all; picking some leaves the others out of the
totals, the project lines and the entry list alike.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Project, User
from app.reports.data import build_period_report, build_team_report
from app.reports.pdf import _context, _picked_projects, render_period_pdf, render_team_pdf
from app.services import entries, reports
from app.services.reports import GroupBy, ProjectFilter
from tests.test_team_reports import END, OCTOBER, START, Cast, sign_in
from tests.test_team_reports import cast as cast  # the fixture, shared

HELSINKI = "Europe/Helsinki"
OCT_1 = datetime(2026, 9, 30, 21, tzinfo=UTC)
NOV_1 = datetime(2026, 10, 31, 22, tzinfo=UTC)
EXPORT = "/api/v1/exports/pdf"


def book(db: Session, user: User, day: int, minutes: int, project: Project | None) -> None:
    start = datetime(2026, 10, day, 6, tzinfo=UTC)
    entries.create_entry(
        db,
        user=user,
        started_at=start,
        ended_at=start + timedelta(minutes=minutes),
        project_id=project.id if project else None,
        billable=True,
    )


def second_project(db: Session, user: User) -> Project:
    row = Project(name="Shop", owner_user_id=user.id, hourly_rate_cents=6000)
    db.add(row)
    db.commit()
    return row


def three_kinds(db: Session, user: User, project: Project) -> Project:
    """Website 2 h, Shop 1 h and half an hour without a project."""
    shop = second_project(db, user)
    book(db, user, 5, 120, project)
    book(db, user, 6, 60, shop)
    book(db, user, 7, 30, None)
    return shop


def period(db: Session, user: User, picked: ProjectFilter | None):
    return build_period_report(
        db, user=user, starts_from=OCT_1, starts_before=NOV_1, tz=HELSINKI, projects=picked
    )


# ---------------------------------------------------------------------------
# The numbers
# ---------------------------------------------------------------------------


def test_picked_projects_are_all_the_report_has(db: Session, user: User, project: Project) -> None:
    shop = three_kinds(db, user, project)

    built = period(db, user, ProjectFilter(ids=frozenset({shop.id})))

    assert built.filtered
    assert built.totals.total_seconds == 3600
    assert [line.name for line in built.projects] == ["Shop"]
    assert [line.project for line in built.entries] == ["Shop"]


def test_time_without_a_project_can_be_picked(db: Session, user: User, project: Project) -> None:
    three_kinds(db, user, project)

    built = period(db, user, ProjectFilter(ids=frozenset({project.id}), no_project=True))

    assert built.totals.total_seconds == 150 * 60
    assert [line.name for line in built.projects] == ["Website", None]
    assert [line.project for line in built.entries] == ["Website", None]


def test_picking_everything_is_the_whole_report(db: Session, user: User, project: Project) -> None:
    shop = three_kinds(db, user, project)

    everything = period(
        db, user, ProjectFilter(ids=frozenset({project.id, shop.id}), no_project=True)
    )
    whole = period(db, user, None)

    assert not whole.filtered
    assert everything.totals == whole.totals
    assert everything.projects == whole.projects
    assert everything.entries == whole.entries


def test_the_totals_match_a_filtered_summary(db: Session, user: User, project: Project) -> None:
    shop = three_kinds(db, user, project)
    picked = ProjectFilter(ids=frozenset({shop.id}), no_project=True)

    built = period(db, user, picked)
    summary = reports.summarize(
        db,
        user=user,
        starts_from=OCT_1,
        starts_before=NOV_1,
        group_by=GroupBy.PROJECT,
        tz=HELSINKI,
        projects=picked,
    )

    assert built.totals.total_seconds == summary.total_seconds == 90 * 60
    assert built.totals.billable_amount_cents == summary.billable_amount_cents


def test_someone_elses_project_adds_nothing(
    db: Session, user: User, other_user: User, project: Project
) -> None:
    theirs = second_project(db, other_user)
    book(db, other_user, 5, 60, theirs)
    book(db, user, 6, 60, project)

    built = period(db, user, ProjectFilter(ids=frozenset({theirs.id})))

    assert built.totals.total_seconds == 0
    assert built.entries == []


def test_my_hours_in_the_team_can_be_limited(db: Session, cast: Cast) -> None:
    built = build_period_report(
        db,
        user=cast.mikko,
        team_id=cast.team.id,
        starts_from=START,
        starts_before=END,
        tz="UTC",
        # His own project is not the team's: picking it still adds nothing.
        projects=ProjectFilter(ids=frozenset({cast.shop.id, cast.mikkos_own.id})),
    )

    assert built.totals.total_seconds == 2 * 3600
    assert [line.project for line in built.entries] == ["Shop"]


def test_the_team_report_can_be_limited(db: Session, cast: Cast) -> None:
    built = build_team_report(
        db,
        user=cast.mikko,
        team_id=cast.team.id,
        starts_from=START,
        starts_before=END,
        tz="UTC",
        projects=ProjectFilter(ids=frozenset({cast.site.id})),
    )

    assert built.filtered
    assert built.totals.total_seconds == 7 * 3600
    assert [line.name for line in built.projects] == ["Site"]
    assert [(m.name, m.total_seconds // 3600) for m in built.members] == [
        ("Mikko", 4),
        ("Liisa", 3),
    ]
    assert [part.project.name for part in built.breakdown] == ["Site"]


def test_an_unfiltered_team_report_says_so(db: Session, cast: Cast) -> None:
    built = build_team_report(
        db, user=cast.mikko, team_id=cast.team.id, starts_from=START, starts_before=END, tz="UTC"
    )

    assert not built.filtered
    assert [line.name for line in built.projects] == ["Site", "Shop"]


# ---------------------------------------------------------------------------
# The PDF
# ---------------------------------------------------------------------------


def test_the_header_names_the_picked_projects(db: Session, user: User, project: Project) -> None:
    three_kinds(db, user, project)
    built = period(db, user, ProjectFilter(ids=frozenset({project.id}), no_project=True))

    assert _picked_projects(_context("fi", "EUR"), built.projects) == [
        "Rajattu projekteihin: Website, Ei projektia"
    ]
    assert render_period_pdf(built, "fi").startswith(b"%PDF-")


def test_a_filtered_team_pdf_renders(db: Session, cast: Cast) -> None:
    built = build_team_report(
        db,
        user=cast.liisa,
        team_id=cast.team.id,
        starts_from=START,
        starts_before=END,
        tz="UTC",
        projects=ProjectFilter(ids=frozenset({cast.shop.id})),
    )

    assert render_team_pdf(built, "en").startswith(b"%PDF-")


# ---------------------------------------------------------------------------
# The route
# ---------------------------------------------------------------------------


def test_the_route_takes_repeated_projects(
    api_client: TestClient, db: Session, user: User, project: Project
) -> None:
    three_kinds(db, user, project)
    params = {**{"from": OCT_1.isoformat(), "to": NOV_1.isoformat(), "tz": HELSINKI}}

    response = api_client.get(
        EXPORT, params=[*params.items(), ("project", str(project.id)), ("project", "none")]
    )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")
    assert 'filename="hextime-2026-10-01-2026-10-31.pdf"' in response.headers["content-disposition"]


def test_the_route_refuses_a_malformed_project(api_client: TestClient) -> None:
    params = {"from": OCT_1.isoformat(), "to": NOV_1.isoformat(), "project": "not-an-id"}

    response = api_client.get(EXPORT, params=params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_failed"


def test_the_route_caps_the_number_of_projects(api_client: TestClient) -> None:
    params = [("from", OCT_1.isoformat()), ("to", NOV_1.isoformat())]
    params += [("project", str(uuid4())) for _ in range(501)]

    response = api_client.get(EXPORT, params=params)

    assert response.status_code == 422


def test_the_team_route_takes_projects(server: TestClient, cast: Cast) -> None:
    client = sign_in(server, "liisa@example.org")

    response = client.get(
        EXPORT,
        params=[
            *OCTOBER.items(),
            ("scope", "team"),
            ("id", str(cast.team.id)),
            ("project", str(cast.site.id)),
        ],
    )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_an_outsider_learns_nothing_from_picking_projects(
    server: TestClient,
    cast: Cast,
) -> None:
    client = sign_in(server, "anna@example.org")

    response = client.get(
        EXPORT,
        params=[
            *OCTOBER.items(),
            ("scope", "team"),
            ("id", str(cast.team.id)),
            ("project", str(cast.site.id)),
        ],
    )

    assert response.status_code == 404
