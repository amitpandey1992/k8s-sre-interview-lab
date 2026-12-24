# Stage 1: Full JDK + Maven to compile, run JUnit unit tests, and build fat JAR
FROM maven:3.9-eclipse-temurin-17 AS builder
WORKDIR /build

COPY pom.xml .
RUN mvn -B dependency:go-offline

COPY src ./src
RUN mvn -B clean package && \
    mvn -B dependency:copy -Dartifact=io.opentelemetry.javaagent:opentelemetry-javaagent:2.10.0:jar -DoutputDirectory=/build/target

# Stage 2: Thin JRE-only runtime image (no JDK, no Maven, non-root user)
FROM eclipse-temurin:17-jre-jammy
WORKDIR /app

RUN groupadd -r appgroup && useradd -r -g appgroup appuser
USER appuser

COPY --from=builder /build/target/bond-pricing-1.0.0.jar app.jar
COPY --from=builder /build/target/opentelemetry-javaagent-2.10.0.jar opentelemetry-javaagent.jar

EXPOSE 8080
# MaxRAMPercentage ensures JVM respects Kubernetes cgroup memory limits (prevents OOMKilled)
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75.0", "-jar", "app.jar"]
