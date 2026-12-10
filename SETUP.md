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

