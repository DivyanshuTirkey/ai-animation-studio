# Architecture

## Dependency direction

API / production pipelines
    -> intelligence and production orchestration
    -> domain engines
    -> shared foundation

External software integration is isolated in backend adapters.

## Rules

1. Foundation must not depend on domain engines.
2. Reusable engine logic belongs under src/studio.
3. Character definitions and reusable assets belong in libraries.
4. Episode specifications belong in production.
5. Generated assets belong in cache or output.
6. Every completed phase requires tests and a checkpoint report.
7. GPU workloads require measurement before optimization.
8. Source assets must not be destructively overwritten.

## Status

This is the initial target architecture, not an implemented engine.
