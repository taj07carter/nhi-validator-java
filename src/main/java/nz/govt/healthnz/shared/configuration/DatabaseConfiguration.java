package nz.govt.healthnz.shared.configuration;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.springframework.beans.factory.config.BeanFactoryPostProcessor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.env.Environment;
import org.springframework.util.StringUtils;

@Configuration(proxyBeanMethods = false)
class DatabaseConfiguration {

  private static final Set<String> POSTGRESQL_SSL_MODES =
      Set.of("disable", "allow", "prefer", "require", "verify-ca", "verify-full");

  @Bean
  static BeanFactoryPostProcessor databaseConfigurationValidator(Environment environment) {
    return ignored -> validate(environment);
  }

  private static void validate(Environment environment) {
    List<String> errors = new ArrayList<>();

    String url = environment.getProperty("DATABASE_URL");
    if (!StringUtils.hasText(url)) {
      errors.add("DATABASE_URL is required");
    } else if (!url.startsWith("jdbc:postgresql://")) {
      errors.add("DATABASE_URL must be a jdbc:postgresql:// URL");
    } else {
      if (containsEmbeddedCredentials(url)) {
        errors.add("DATABASE_URL must not contain embedded credentials");
      }
      if (containsQueryParameter(url, "sslmode")) {
        errors.add("DATABASE_URL must use DATABASE_SSL_MODE for TLS configuration");
      }
    }

    if (!StringUtils.hasText(environment.getProperty("DATABASE_USERNAME"))) {
      errors.add("DATABASE_USERNAME is required");
    }

    if (!StringUtils.hasText(environment.getProperty("DATABASE_PASSWORD"))
        && !StringUtils.hasText(environment.getProperty("database-password"))) {
      errors.add("DATABASE_PASSWORD or a mounted database-password secret is required");
    }

    String sslMode = environment.getProperty("DATABASE_SSL_MODE");
    if (!StringUtils.hasText(sslMode)) {
      errors.add("DATABASE_SSL_MODE is required");
    } else if (!POSTGRESQL_SSL_MODES.contains(sslMode)) {
      errors.add("DATABASE_SSL_MODE must be a supported PostgreSQL JDBC sslmode");
    }

    Integer maximumPoolSize =
        positiveInteger(
            environment,
            "spring.datasource.hikari.maximum-pool-size",
            "DATABASE_MAX_POOL_SIZE",
            errors);
    Integer minimumIdle =
        nonNegativeInteger(
            environment, "spring.datasource.hikari.minimum-idle", "DATABASE_MIN_IDLE", errors);

    if (maximumPoolSize != null && minimumIdle != null && minimumIdle > maximumPoolSize) {
      errors.add("DATABASE_MIN_IDLE must not exceed DATABASE_MAX_POOL_SIZE");
    }

    positiveInteger(
        environment,
        "spring.datasource.hikari.connection-timeout",
        "DATABASE_CONNECTION_TIMEOUT_MS",
        errors);
    positiveInteger(
        environment,
        "spring.datasource.hikari.validation-timeout",
        "DATABASE_VALIDATION_TIMEOUT_MS",
        errors);
    nonNegativeInteger(
        environment, "spring.datasource.hikari.idle-timeout", "DATABASE_IDLE_TIMEOUT_MS", errors);
    nonNegativeInteger(
        environment, "spring.datasource.hikari.max-lifetime", "DATABASE_MAX_LIFETIME_MS", errors);
    nonNegativeInteger(
        environment,
        "spring.datasource.hikari.keepalive-time",
        "DATABASE_KEEPALIVE_TIME_MS",
        errors);
    positiveInteger(
        environment,
        "spring.datasource.hikari.data-source-properties.connectTimeout",
        "DATABASE_CONNECT_TIMEOUT_SECONDS",
        errors);
    positiveInteger(
        environment,
        "spring.datasource.hikari.data-source-properties.socketTimeout",
        "DATABASE_SOCKET_TIMEOUT_SECONDS",
        errors);
    nonNegativeInteger(
        environment, "spring.flyway.connect-retries", "DATABASE_CONNECT_RETRIES", errors);
    positiveInteger(
        environment,
        "spring.jpa.properties.hibernate.jdbc.batch_size",
        "DATABASE_BATCH_SIZE",
        errors);

    if (!errors.isEmpty()) {
      throw new IllegalStateException(
          "Invalid database configuration: " + String.join("; ", errors));
    }
  }

  private static boolean containsEmbeddedCredentials(String url) {
    String normalizedUrl = url.toLowerCase(Locale.ROOT);
    int authorityStart = "jdbc:postgresql://".length();
    int authorityEnd = normalizedUrl.indexOf('/', authorityStart);
    String authority =
        authorityEnd < 0
            ? normalizedUrl.substring(authorityStart)
            : normalizedUrl.substring(authorityStart, authorityEnd);

    return authority.contains("@")
        || containsQueryParameter(url, "user")
        || containsQueryParameter(url, "password");
  }

  private static boolean containsQueryParameter(String url, String parameter) {
    String normalizedUrl = url.toLowerCase(Locale.ROOT);
    String normalizedParameter = parameter.toLowerCase(Locale.ROOT);
    return normalizedUrl.contains("?" + normalizedParameter + "=")
        || normalizedUrl.contains("&" + normalizedParameter + "=");
  }

  private static Integer positiveInteger(
      Environment environment, String property, String setting, List<String> errors) {
    Integer value = integer(environment, property, setting, errors);
    if (value != null && value < 1) {
      errors.add(setting + " must be greater than zero");
      return null;
    }
    return value;
  }

  private static Integer nonNegativeInteger(
      Environment environment, String property, String setting, List<String> errors) {
    Integer value = integer(environment, property, setting, errors);
    if (value != null && value < 0) {
      errors.add(setting + " must not be negative");
      return null;
    }
    return value;
  }

  private static Integer integer(
      Environment environment, String property, String setting, List<String> errors) {
    String rawValue = environment.getProperty(property);
    if (!StringUtils.hasText(rawValue)) {
      errors.add(setting + " is required");
      return null;
    }

    try {
      return Integer.valueOf(rawValue);
    } catch (NumberFormatException exception) {
      errors.add(setting + " must be an integer");
      return null;
    }
  }
}
