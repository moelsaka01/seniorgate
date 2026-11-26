import unittest

from deploy.deploy import DeployFailed, deploy
from tests.test_deploy import FakeCluster


class Unhealthy(FakeCluster):
    def wait_healthy(self, timeout_s):
        return self.version != "v2"


class RollbackTest(unittest.TestCase):
    def test_unhealthy_release_rolls_back(self):
        c = Unhealthy()
        with self.assertRaises(DeployFailed):
            deploy(c, "v2")
        self.assertEqual(c.version, "v1")
