# Kubernetes Basics

A Pod is the smallest deployable unit in Kubernetes and wraps one or more containers that share networking and storage. A Deployment manages a set of identical Pods and handles rolling updates, so new versions are released gradually without downtime.

To roll back a bad release, run `kubectl rollout undo deployment/<name>`. You can inspect the revision history first with `kubectl rollout history deployment/<name>`. Kubernetes keeps previous ReplicaSets so a rollback is fast.

A Service gives Pods a stable IP address and DNS name and load-balances traffic across them. Common Service types are ClusterIP for internal traffic, NodePort for exposing a port on every node, and LoadBalancer for a cloud load balancer.

A readiness probe tells Kubernetes when a Pod is ready to receive traffic, while a liveness probe tells it when to restart a stuck container. Configuration belongs in ConfigMaps and sensitive values such as passwords belong in Secrets. To see why a Pod is failing, use `kubectl describe pod <name>` and `kubectl logs <name>`. The status CrashLoopBackOff means the container keeps starting and crashing.
