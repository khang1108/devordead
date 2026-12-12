# DevOrDead sandbox toolchain + runtime: C++17 (GCC)
FROM alpine:3.20
RUN apk add --no-cache g++ musl-dev && find / -xdev -perm /6000 -type f -exec chmod a-s {} + 2>/dev/null || true
USER 65534:65534
