package nz.govt.healthnz;

import static org.assertj.core.api.Assertions.assertThat;

import com.zaxxer.hikari.HikariDataSource;
import javax.sql.DataSource;
import org.assertj.core.api.InstanceOfAssertFactories;
import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.health.actuate.endpoint.CompositeHealthDescriptor;
import org.springframework.boot.health.actuate.endpoint.HealthEndpoint;
import org.springframework.boot.health.contributor.Status;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;

@SpringBootTest(webEnvironment = WebEnvironment.NONE)
@Testcontainers
class DatabaseConfigurationIT {

  private static final DockerImageName POSTGRES_IMAGE =
      DockerImageName.parse(
              "postgres:19.0-alpine3.25"
                  + "@sha256:5ff02674c0b20dbb699e58729e56619dec69c9f3f691f303b629c0326f552c89")
          .asCompatibleSubstituteFor("postgres");

  @Container static final PostgreSQLContainer POSTGRES = new PostgreSQLContainer(POSTGRES_IMAGE);

  @DynamicPropertySource
  static void databaseProperties(DynamicPropertyRegistry registry) {
    registry.add("DATABASE_URL", POSTGRES::getJdbcUrl);
    registry.add("DATABASE_USERNAME", POSTGRES::getUsername);
    registry.add("DATABASE_PASSWORD", POSTGRES::getPassword);
    registry.add("DATABASE_SSL_MODE", () -> "disable");
    registry.add("DATABASE_MAX_POOL_SIZE", () -> "4");
    registry.add("DATABASE_MIN_IDLE", () -> "1");
    registry.add("DATABASE_CONNECTION_TIMEOUT_MS", () -> "2000");
    registry.add("DATABASE_CONNECT_RETRIES", () -> "2");
  }

  @Autowired private DataSource dataSource;
  @Autowired private Flyway flyway;
  @Autowired private HealthEndpoint healthEndpoint;
  @Autowired private JdbcTemplate jdbcTemplate;

  @Test
  void bindsTheConfiguredHikariPool() {
    assertThat(dataSource)
        .asInstanceOf(InstanceOfAssertFactories.type(HikariDataSource.class))
        .extracting(
            HikariDataSource::getMaximumPoolSize,
            HikariDataSource::getMinimumIdle,
            HikariDataSource::getConnectionTimeout)
        .containsExactly(4, 1, 2000L);
  }

  @Test
  void appliesFlywayMigrations() {
    assertThat(flyway.info().applied()).hasSize(1);
  }

  @Test
  void connectsToTheMigratedSchema() {
    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM database_configuration_probe", Integer.class))
        .isZero();
  }

  @Test
  void reportsDatabaseReadinessAsUp() {
    CompositeHealthDescriptor readiness =
        (CompositeHealthDescriptor) healthEndpoint.healthForPath("readiness");

    assertThat(readiness.getComponents().get("db").getStatus()).isEqualTo(Status.UP);
  }
}
