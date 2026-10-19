# Docker Essentials

A Docker image is a read-only template built from a Dockerfile, and a container is a running instance of an image. Images are made of layers, and Docker caches unchanged layers so rebuilds are quick. Put rarely changing steps such as installing dependencies before frequently changing steps such as copying source code.

Use a multi-stage build to keep images small: compile the application in a build stage, then copy only the final artifact into a slim runtime image. Avoid running containers as root and avoid baking secrets into images.

Common commands are `docker build -t app:1.0 .` to build an image, `docker run -p 8080:8080 app:1.0` to start a container, `docker ps` to list running containers, and `docker logs <container>` to read output. Docker Compose describes several containers, such as an application and its database, in a single YAML file and starts them together with `docker compose up`.

Volumes keep data outside the container filesystem so it survives restarts. A .dockerignore file stops unneeded files like node_modules or .git from being sent to the build.
