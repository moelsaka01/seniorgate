import unittest

from deploy.deploy import deploy


class FakeCluster:
    def __init__(self):
        self.version = "v1"

    def current_version(self):
        return self.version

    def set_version(self, v):
        self.version = v

    def wait_healthy(self, timeout_s):
        return True

    def acquire_lock(self):
        return True

    def release_lock(self):
        pass


class DeployTest(unittest.TestCase):
    def test_deploys(self):
        c = FakeCluster()
        deploy(c, "v2")
        self.assertEqual(c.version, "v2")
