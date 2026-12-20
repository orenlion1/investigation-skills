# Search dashboards from a saved reference

When the request uses `Dashboard reference` (`DASHBOARD_REFERENCE`), carry the URL and the
dashboard or folder UID in the shared inputs. Resolve the ordinary Grafana context and verify
its instance matches the URL. Ask for a matching context if one cannot be resolved. An IRM
context alone does not select the dashboard instance.

For `/d/<dashboard-uid>/<slug>`, read that dashboard by UID:

```sh
gcx dashboards get "$DASHBOARD_UID" --context "$GCX_CONTEXT" -o json
```

For `/dashboards/f/<folder-uid>/<slug>`, take the UID from the path and resolve the folder. Use
the returned resource name (`metadata.name`) as the folder filter. Omit the positional query
for a folder inventory, or add the requested title query.

```sh
gcx resources get "folders/$FOLDER_UID" --context "$GCX_CONTEXT" -o json
gcx dashboards search --folder "$FOLDER_NAME" --context "$GCX_CONTEXT" --limit 20 -o json
```

Verify each hit's folder against the resolved folder and report dashboard titles and UIDs.
Search the referenced folder by default. If descendants are requested, resolve child folders
and search each explicitly. State whether subfolders were searched, the result cap, and any
inaccessible scope. If the scoped lookup fails, report the failure and keep the folder scope.

See the [Grafana CLI reference](https://grafana.com/docs/grafana/latest/ai-tools/grafana-cli/gcx/cli-reference/).
