// The only CI of this repository and its required check: copied agent
// standards, secret scan, `make ci` (workflow YAML parse, unit and workflow
// integration tests, every pre-commit hook) and SonarQube analysis, which is
// internal and reached only from Jenkins.
@Library('jenkins-library') _

pipeline {
  // Isolated agents only: no fallback to the controller's built-in node.
  agent { label 'ci-standard' }
  options {
    disableConcurrentBuilds(abortPrevious: true)
    // Bounds the wait for a free agent and the run itself.
    timeout(time: 45, unit: 'MINUTES')
  }
  environment {
    // Pinned by digest: when updating, change the tag and the digest
    // together.
    PYTHON_IMAGE = 'python:3.13-bookworm@sha256:cc55e4ded9c95f6ce2133b3d096db43f214d280c2a8af65d83e246c8fa7d168c'
  }
  stages {
    stage('Copied agent standards') {
      steps { copiedAgentStandardsCheck() }
    }

    stage('Secret scan') {
      steps { secretScan() }
    }

    stage('CI') {
      steps {
        // `make ci` in a container that has Python 3.13, git and make; the
        // Makefile pins PyYAML and pre-commit. --user keeps the files it writes
        // owned by the agent user.
        sh """#!/usr/bin/env bash
          set -euo pipefail
          docker run --rm --user "\$(id -u):\$(id -g)" -e HOME=/tmp \\
            -v "\$WORKSPACE:/workspace" -w /workspace "\$PYTHON_IMAGE" sh -lc '
            export PATH="\$HOME/.local/bin:\$PATH"
            git config --global --add safe.directory "*"
            make deps ci
          '
        """
      }
    }

    stage('SonarQube analysis') {
      steps { sonarQubeScan() }
    }
  }
}
