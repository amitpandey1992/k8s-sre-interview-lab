# Stage 1: Full JDK + Maven to compile, run JUnit unit tests, and build fat JAR
FROM maven:3.9-eclipse-temurin-17 AS builder
WORKDIR /build

COPY pom.xml .
RUN mvn -B dependency:go-offline

COPY src ./src
RUN mvn -B clean package

# Stage 2: Thin JRE-only runtime image (no JDK, no Maven, non-root user)
FROM eclipse-temurin:17-jre-alpine
WORKDIR /app

RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser

COPY --from=builder /build/target/bond-pricing-1.0.0.jar app.jar

EXPOSE 8080
# MaxRAMPercentage ensures JVM respects Kubernetes cgroup memory limits (prevents OOMKilled)
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75.0", "-jar", "app.jar"]
