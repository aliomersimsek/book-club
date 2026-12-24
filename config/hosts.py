VERCEL_HOST_VARIABLES = ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")


def vercel_hosts(environ):
    """Domain names Vercel reports for this deployment (no scheme), without duplicates."""
    hosts = (environ.get(name, "").strip() for name in VERCEL_HOST_VARIABLES)
    return list(dict.fromkeys(host for host in hosts if host))
