# CI/CD with Jenkins and GitHub Actions

Continuous integration means every code change is built and tested automatically. Continuous delivery extends this so every passing build can be released to production with one approval, and continuous deployment releases it automatically.

A Jenkins pipeline is defined in a Jenkinsfile stored in the repository. A declarative pipeline has stages such as Build, Test, and Deploy, and each stage contains steps. Jenkins agents run the stages, and credentials are kept in the Jenkins credential store instead of in the Jenkinsfile.

GitHub Actions uses YAML workflow files in `.github/workflows`. A workflow is triggered by events such as push or pull_request and contains jobs that run on runners. Secrets are stored in repository settings and read with the `secrets` context.

Good pipelines fail fast: run quick unit tests first, then slower integration tests. Cache dependencies to save time, build the Docker image once, and promote the same image through environments. A failed deployment should be easy to roll back to the last good version.
