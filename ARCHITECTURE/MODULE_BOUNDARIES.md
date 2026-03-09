# Module Boundaries

- clients: upstream protocol and error mapping only
- services: business workflows and degradation decisions
- api/routes: request mapping and structured responses only
- db/models: persistence
- static: local operator UI only
