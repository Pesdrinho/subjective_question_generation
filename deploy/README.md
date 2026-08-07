# Production deployment

The API listens on port `8888` inside the container. The reverse proxy must use
`gerador-questoes-subjective-api:8888` as its upstream; it must not use
`127.0.0.1` or the former port `8080` when the proxy itself runs in a container.

## Portainer stack

Set `PROXY_NETWORK_NAME` to the existing Docker network shared by the proxy and
the API. The stack pulls `prfernandes/subjective-question-generation` from
Docker Hub and does not expose the API port on the public host.

For an immutable deployment or rollback, set `IMAGE_TAG` to one of the
`sha-<commit>` tags published by the release workflow. The default is `latest`.

## Traefik

The Compose file contains the complete Traefik configuration. It explicitly
selects `JoaoMarceloNet`, routes the production hostname through `websecure`,
uses `letsencryptresolver`, and forwards traffic to the container's internal
port `8888`.

Traefik actively checks `/ready` every ten seconds. A container with missing
configuration is removed from load-balancer rotation until it becomes ready.

The defaults match the current production environment. They can be overridden
with `TRAEFIK_HOSTNAME`, `TRAEFIK_ENTRYPOINT`, `TRAEFIK_CERT_RESOLVER`, and
`PROXY_NETWORK_NAME` in Portainer.

## GitHub environment

Create a GitHub environment named `production` and configure these secrets:

- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`
- `PORTAINER_STACK_WEBHOOK_URL`
- `PRODUCTION_READINESS_URL`, with the public HTTPS URL ending in `/ready`

The deployment workflow fails if the readiness endpoint does not report
`{"status": "ready"}` after the Portainer webhook is triggered.
