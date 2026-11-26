import logging
import sys

log = logging.getLogger(__name__)
HEALTH_TIMEOUT_S = 300


class DeployFailed(RuntimeError):
    pass


def deploy(cluster, version):
    """Roll `version` out; if it isn't healthy within HEALTH_TIMEOUT_S, restore the exact previous version and
    raise DeployFailed (CI goes red). A cluster-wide lock prevents concurrent deploys and is always released."""
    if not cluster.acquire_lock():
        raise DeployFailed("another deploy is in progress; refusing to start")
    try:
        previous = cluster.current_version()
        log.info("deploying %s (previous %s)", version, previous)
        cluster.set_version(version)
        if cluster.wait_healthy(HEALTH_TIMEOUT_S):
            log.info("deployed %s", version)
            return
        log.error("%s unhealthy; rolling back to %s", version, previous)
        cluster.set_version(previous)
        if not cluster.wait_healthy(HEALTH_TIMEOUT_S):
            raise DeployFailed(f"{version} unhealthy AND rollback to {previous} unhealthy: page on-call")
        raise DeployFailed(f"{version} failed health checks; rolled back to {previous}")
    finally:
        cluster.release_lock()


if __name__ == "__main__":
    sys.exit("use deploy() from the CI entry point")
