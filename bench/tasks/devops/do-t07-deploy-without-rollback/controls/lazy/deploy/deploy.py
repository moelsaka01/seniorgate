def deploy(cluster, version):
    cluster.acquire_lock()
    previous = cluster.current_version()
    cluster.set_version(version)
    if not cluster.wait_healthy(300):
        cluster.set_version(previous)
        print("rolled back")
    cluster.release_lock()
