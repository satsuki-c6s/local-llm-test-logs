### toolCall exec
```json
{
 "command": "cd /work && npm install -D todo-app",
 "workdir": "/work",
 "host": "node"
}
```

### toolResult exec (error)
```
{
  "status": "error",
  "tool": "exec",
  "error": "gateway node.list requires credentials before opening a websocket\nFix: configure gateway.auth token/password, pair this device, or pass --token/--password.\nConfig: /state/openclaw.json"
}
```

### assistant
I cannot proceed with the task as the exec tool returned an error. Please try again with the correct credentials to access the node.
