// Delivery pipeline. Phase 1 contains the stages that can run today.
// Build / push / deploy / smoke-test / nightly-eval stages are added in Phase 4 and Phase 11,
// when Dockerfiles, manifests, a registry and a test cluster exist.
pipeline {
  agent any
  options { timestamps() }
  environment { TAG = "${env.GIT_COMMIT ? env.GIT_COMMIT.take(7) : 'local'}" }
  triggers { pollSCM('H/2 * * * *') }   // GitHub webhooks cannot reach a laptop (guide 8.2)
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Install') {
      steps { sh 'python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt' }
    }
    stage('Lint and types') {
      steps { sh '.venv/bin/ruff check . && .venv/bin/mypy scripts services/verdict/src services/verdict/tests' }
    }
    stage('Test') { steps { sh '.venv/bin/pytest -q --cov=verdict_engine --cov-fail-under=90' } }
    stage('Docs links') { steps { sh '.venv/bin/python scripts/check_docs_links.py' } }
  }
  post {
    failure { echo "Pipeline failed for ${TAG}: nothing promoted" }
    success { echo "Pipeline passed for ${TAG}" }
  }
}
