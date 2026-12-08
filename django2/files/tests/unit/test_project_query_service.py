from django.contrib.auth import get_user_model
from django.test import TestCase

from files.models import ProjectMembership
from files.services.project_query_service import (
    ProjectQueryError,
    ProjectQueryNotFound,
    get_project_detail,
    query_core_audit_events,
    query_project_members,
    query_user_projects,
    user_has_any_project_role,
)
from files.services.project_service import add_project_member, create_project


class ProjectQueryServiceTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.owner = user_model.objects.create_user(username="query-owner")
        self.viewer = user_model.objects.create_user(username="query-viewer")
        self.outsider = user_model.objects.create_user(username="query-outsider")
        self.inactive = user_model.objects.create_user(
            username="query-inactive", is_active=False
        )
        self.project = create_project(creator=self.owner, project_code="QUERY_PROJECT")
        add_project_member(
            project=self.project,
            actor=self.owner,
            user=self.viewer,
            role=ProjectMembership.ROLE_VIEWER,
        )
        create_project(creator=self.outsider, project_code="OUTSIDER_PROJECT")

    def test_project_page_filters_before_pagination_and_annotates_role(self):
        with self.assertNumQueries(2):
            page = query_user_projects(user=self.viewer, limit=20, offset=0)
        self.assertEqual(page.total, 1)
        self.assertEqual(page.items[0].project_code, "QUERY_PROJECT")
        self.assertEqual(page.items[0].current_user_role, "viewer")

    def test_project_detail_hides_existing_nonmember_like_missing(self):
        with self.assertRaises(ProjectQueryNotFound):
            get_project_detail(project_code="OUTSIDER_PROJECT", user=self.viewer)
        with self.assertRaises(ProjectQueryNotFound):
            get_project_detail(project_code="MISSING_PROJECT", user=self.viewer)

    def test_member_and_audit_pages_have_bounded_query_counts(self):
        with self.assertNumQueries(3):
            member_page = query_project_members(
                project=self.project, user=self.viewer, limit=20, offset=0
            )
        self.assertEqual(member_page.total, 2)
        self.assertEqual({item.user.username for item in member_page.items}, {
            "query-owner",
            "query-viewer",
        })

        with self.assertNumQueries(3):
            audit_page = query_core_audit_events(
                project=self.project,
                user=self.viewer,
                event_type="membership_added",
                limit=20,
                offset=0,
            )
        self.assertEqual(audit_page.total, 2)
        self.assertTrue(all(item.event_type == "membership_added" for item in audit_page.items))

    def test_invalid_page_and_inactive_user_fail_closed(self):
        for values in (
            {"limit": 0, "offset": 0},
            {"limit": 201, "offset": 0},
            {"limit": 20, "offset": -1},
            {"limit": True, "offset": 0},
        ):
            with self.subTest(values=values), self.assertRaises(ProjectQueryError):
                query_user_projects(user=self.owner, **values)
        with self.assertRaises(ProjectQueryError):
            query_user_projects(user=self.inactive)

    def test_role_capability_uses_membership_as_source(self):
        self.assertTrue(
            user_has_any_project_role(user=self.owner, roles=("owner", "manager"))
        )
        self.assertFalse(
            user_has_any_project_role(user=self.viewer, roles=("owner", "manager"))
        )
