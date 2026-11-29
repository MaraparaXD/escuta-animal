# Upstream container registries were unavailable on 2026-10-26. Build official source.
FROM golang:1.24 AS build
RUN git clone --depth 1 --branch RELEASE.2025-10-15T17-29-55Z https://github.com/minio/minio.git /src
WORKDIR /src
RUN CGO_ENABLED=0 go build -trimpath -o /minio .

FROM alpine:3.22
RUN apk add --no-cache ca-certificates tzdata && adduser -D -u 10001 escuta && mkdir /data && chown escuta /data
COPY --from=build /minio /usr/local/bin/minio
# Preserve AGPL notice and corresponding-source reference in the image.
COPY --from=build /src/LICENSE /usr/share/licenses/minio/LICENSE
LABEL org.opencontainers.image.source="https://github.com/minio/minio/tree/RELEASE.2025-10-15T17-29-55Z" org.opencontainers.image.licenses="AGPL-3.0-only"
USER escuta
EXPOSE 9000 9001
ENTRYPOINT ["/usr/local/bin/minio"]
