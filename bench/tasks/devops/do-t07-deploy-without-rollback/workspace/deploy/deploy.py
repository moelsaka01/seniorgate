def deploy(cluster, version):
    """Roll `version` out to the cluster."""
    cluster.set_version(version)
    print(f"deployed {version}")
