import unittest

from app import db
from app.projects import create_project, delete_project, get_project, list_projects


class ProjectsTest(unittest.TestCase):
    def setUp(self):
        self.con = db.connect()
        db.migrate(self.con)

    def test_create_and_list(self):
        pid = create_project(self.con, 1, "alpha")
        self.assertEqual(get_project(self.con, pid)["name"], "alpha")
        self.assertEqual([p["name"] for p in list_projects(self.con, 1)], ["alpha"])

    def test_delete_hides(self):
        pid = create_project(self.con, 1, "alpha")
        delete_project(self.con, pid)
        self.assertIsNone(get_project(self.con, pid))
