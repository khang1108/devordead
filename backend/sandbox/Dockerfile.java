# DevOrDead sandbox toolchain + runtime: Java 17 (Temurin JDK)
FROM eclipse-temurin:17-jdk-alpine
RUN find / -xdev -perm /6000 -type f -exec chmod a-s {} + 2>/dev/null || true
USER 65534:65534
