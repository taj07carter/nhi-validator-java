package nz.govt.healthnz;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.ConfigDataApplicationContextInitializer;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

class DatabaseConfigurationTest {

  private final ApplicationContextRunner contextRunner =
      new ApplicationContextRunner()
          .withInitializer(new ConfigDataApplicationContextInitializer())
          .withUserConfiguration(TemplateApplication.class)
          .withPropertyValues("spring.main.web-application-type=none");

  @Test
  void reportsEveryMissingRequiredDatabaseSettingByName() {
    AtomicReference<Throwable> startupFailure = new AtomicReference<>();
    contextRunner.run(context -> startupFailure.set(context.getStartupFailure()));

    assertThat(startupFailure.get())
        .isNotNull()
        .hasStackTraceContaining("DATABASE_URL")
        .hasStackTraceContaining("DATABASE_USERNAME")
        .hasStackTraceContaining("DATABASE_PASSWORD")
        .hasStackTraceContaining("DATABASE_SSL_MODE");
  }

  @Test
  void reportsInvalidDatabaseEndpointsAndPoolSettingsByName() {
    AtomicReference<Throwable> invalidConfigurationFailure = new AtomicReference<>();
    contextRunner
        .withPropertyValues(
            "DATABASE_URL=https://database.example.test/service",
            "DATABASE_USERNAME=validator",
            "DATABASE_PASSWORD=not-a-production-secret",
            "DATABASE_SSL_MODE=preferred",
            "DATABASE_MAX_POOL_SIZE=1",
            "DATABASE_MIN_IDLE=2")
        .run(context -> invalidConfigurationFailure.set(context.getStartupFailure()));

    assertThat(invalidConfigurationFailure.get())
        .isNotNull()
        .hasStackTraceContaining("DATABASE_URL")
        .hasStackTraceContaining("DATABASE_SSL_MODE")
        .hasStackTraceContaining("DATABASE_MIN_IDLE must not exceed DATABASE_MAX_POOL_SIZE");
  }

  @Test
  void rejectsEmbeddedDatabaseCredentials() {
    AtomicReference<Throwable> embeddedCredentialsFailure = new AtomicReference<>();
    contextRunner
        .withPropertyValues(
            "DATABASE_URL=jdbc:postgresql://database.example.test/service?user=validator",
            "DATABASE_USERNAME=validator",
            "DATABASE_PASSWORD=not-a-production-secret",
            "DATABASE_SSL_MODE=verify-full")
        .run(context -> embeddedCredentialsFailure.set(context.getStartupFailure()));

    assertThat(embeddedCredentialsFailure.get())
        .isNotNull()
        .hasStackTraceContaining("DATABASE_URL must not contain embedded credentials");
  }

  @Test
  void rejectsTlsConfigurationInTheDatabaseUrl() {
    AtomicReference<Throwable> embeddedTlsFailure = new AtomicReference<>();
    contextRunner
        .withPropertyValues(
            "DATABASE_URL=jdbc:postgresql://database.example.test/service?sslmode=disable",
            "DATABASE_USERNAME=validator",
            "DATABASE_PASSWORD=not-a-production-secret",
            "DATABASE_SSL_MODE=verify-full")
        .run(context -> embeddedTlsFailure.set(context.getStartupFailure()));

    assertThat(embeddedTlsFailure.get())
        .isNotNull()
        .hasStackTraceContaining("DATABASE_URL must use DATABASE_SSL_MODE for TLS configuration");
  }
}
