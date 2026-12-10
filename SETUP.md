# Project Setup

## SpecKit Initialisation and BDD Extension

Initialised the project using SpecKit with GitHub Copilot integration and installed the BDD extension to support behaviour-driven development (BDD) specifications.

```shell
specify init my-project --integration copilot

specify extension add bdd --from https://github.com/RSginer/spec-kit-bdd/archive/refs/tags/v1.0.3.zip
```

## Maven Wrapper Configuration

Configured the Maven Wrapper to standardise the Maven version across local development and CI/CD environments, eliminating the need for a globally installed Maven.

```shell
mvn wrapper:wrapper -Dmaven=3.10.2
```

## Maven Project Configuration

Created a dependency-free Java 25 project baseline using the Spring Boot parent:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>4.2.0</version>
        <relativePath/>
    </parent>

    <groupId>com.github.taj07carter</groupId>
    <artifactId>nhi-validator-java</artifactId>
    <version>1.0.0-SNAPSHOT</version>
    <packaging>jar</packaging>

    <name>NHI Validator Java</name>
    <description>A Java project demonstrating the implementation of an NHI validation service using SpecKit.</description>

    <properties>
        <java.version>25</java.version>
        <maven.compiler.showDeprecation>true</maven.compiler.showDeprecation>
        <maven.compiler.showWarnings>true</maven.compiler.showWarnings>
    </properties>
</project>
```

Validate the configuration:

```shell
./mvnw validate
```
