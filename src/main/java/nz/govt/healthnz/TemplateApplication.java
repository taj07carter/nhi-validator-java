package nz.govt.healthnz;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/** Bootstraps and runs the Spring Boot application. */
@SpringBootApplication
public class TemplateApplication {

  /**
   * Starts the application with the supplied command-line arguments.
   *
   * @param args arguments passed to the application
   */
  public static void main(String[] args) {
    SpringApplication.run(TemplateApplication.class, args);
  }
}
