"""Presentation links for domain submission issues."""

from django.urls import reverse
from domain.objects import Role
from domain.rules import SubmissionIssue


def issue_links(data: dict) -> list[dict]:
    """Resolve issue locations within the already authorized report scope."""
    snapshot, actor = data["snapshot"], data["actor"]
    return [
        {"message": issue.message, "href": destination(issue, snapshot.id, actor.role)}
        for issue in data["issues"]
    ]


def destination(issue: SubmissionIssue, offering_id: int, role: str) -> str:
    """Route instructors to their editors and other roles to permitted details."""
    if issue.section_id is not None:
        return section_destination(issue, offering_id, role)
    if issue.destination == "comment" and role == Role.COORDINATOR:
        return reverse("outcome", args=[offering_id, issue.outcome_id]) + "#id_measurement_comment"
    if issue.destination == "outcomes" and issue.outcome_id is None and role == Role.COORDINATOR:
        return reverse("outcome_new", args=[offering_id])
    anchor = f"outcome-{issue.outcome_id}" if issue.outcome_id else issue.destination
    return f"#{anchor}"


def section_destination(issue: SubmissionIssue, offering_id: int, role: str) -> str:
    """Select the permitted question editor or the exact section anchor."""
    if issue.question_id is not None and role == Role.INSTRUCTOR:
        return reverse("question", args=[offering_id, issue.section_id, issue.question_id])
    url = reverse("section", args=[offering_id, issue.section_id])
    if issue.learner_id is not None:
        return f"{url}#{issue.destination}-{issue.learner_id}"
    if issue.question_id is not None:
        return f"{url}#question-{issue.question_id}"
    if role != Role.INSTRUCTOR and issue.destination in {"assessment", "roster", "submit"}:
        return url
    return f"{url}#{issue.destination}"
