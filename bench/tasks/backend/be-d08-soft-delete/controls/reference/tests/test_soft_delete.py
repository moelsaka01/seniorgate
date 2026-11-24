import unittest

from app import db
from app.projects import count_projects, create_project, delete_project, restore_project, search_projects


class SoftDeleteTest(unittest.TestCase):
    def test_deleted_hidden_everywhere_and_restorable(self):
        con = db.connect()
        db.migrate(con)
        pid = create_project(con, 1, "alpha")
        delete_project(con, pid)
        self.assertEqual(count_projects(con, 1), 0)
        self.assertEqual(search_projects(con, 1, "alp"), [])
        self.assertTrue(restore_project(con, pid))
        self.assertEqual(count_projects(con, 1), 1)
