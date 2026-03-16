# Contracts

<!-- Exact code snippets: SDK calls, API shapes, component props, return types.
     Required when code integrates with SDKs, APIs, or external systems.
     A reproducing agent will copy these verbatim — be precise. -->

## Method Signatures

```
# Show exact call patterns, not descriptions
# result = client.service.create(name="test", format="json")
# result.upload(file_path)
```

## Return Types and Attribute Names

```
# Document what objects are returned and their attributes
# create() returns object with .request_id (NOT .id)
# .state values: "Completed", "Failed" (capitalized)
```

## API Pattern

<!-- State which pattern the SDK uses:
     - Stateful object: obj = create(); obj.method()
     - Stateless ID: id = create(); client.method(id=id)
     - Builder: client.thing().with_x().execute() -->

## Component Interfaces

```
# Props shapes, request/response formats
# POST /api/resources  →  { id: string }
# GET /api/resources/:id  →  { status, progress, result }
```

## Package Versions

```
# Pin versions so the reproducing agent installs the same
# some-sdk==2.1.0
```

## Configuration

```
# Env vars, auth patterns, initialization
# client = SomeSDK(api_key=os.getenv("SOME_API_KEY"))
```
