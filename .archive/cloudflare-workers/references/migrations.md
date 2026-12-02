# Cloudflare Workers Migration Reference

## Migration Tags

Each deployment can have multiple migration tags. Tags must be unique.

```toml
[[migrations]]
tag = "v1"
new_classes = ["MyDO"]

[[migrations]]
tag = "v2"
new_sqlite_classes = ["MyDO"]  # Cannot use if v1 already created MyDO

[[migrations]]
tag = "v3"
renamed_classes = [{ from = "MyDO", to = "MyAgent" }]
```

## Common Errors

### Error 10097: "must create a namespace using new_sqlite_classes"
- **Cause**: Using `new_classes` on free plan
- **Fix**: Use `new_sqlite_classes` instead

### Error 10074: "Cannot apply new-sqlite-class migration to class that is already depended on"
- **Cause**: Trying to create sqlite DO with same name as existing non-sqlite DO
- **Fix**: Use `renamed_classes` migration to rename the class

### Error 10064: "New version does not export class which is depended on by existing Durable Objects"
- **Cause**: Renamed class but forgot to export the new name
- **Fix**: Export the new class name from your Worker

## Wrangler Config

```toml
[durable_objects]
bindings = [
  { name = "MY_DO", class_name = "MyAgent" }
]

[[migrations]]
tag = "v1"
new_sqlite_classes = ["MyAgent"]
```
