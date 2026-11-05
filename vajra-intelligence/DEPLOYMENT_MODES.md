# Deployment Modes

| Mode | Backend | Dashboard | Protected services |
|---|---|---|---|
| Native | `uvicorn` on 8100 | Vite on 5173 | Started independently |
| Docker | `vajra-intelligence` on 8100 | nginx on 4173 | Started independently or absent |

Both modes use the same API and application sources. Neither launches the other. Container source URLs must target an approved reachable address; `localhost` inside a container is not the Windows host.
