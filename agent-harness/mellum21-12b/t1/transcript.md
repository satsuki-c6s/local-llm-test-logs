### toolCall exec
```json
{
 "command": "dir",
 "workdir": "<runDir>\\workspace",
 "pty": false,
 "elevated": false,
 "host": "auto"
}
```

### toolResult exec (error)
```
workdir "<runDir>\workspace" is unavailable or not a directory: command was not executed. workdir is treated as a literal path; shell expansions such as "~" are not applied. Use an existing directory, omit an explicit workdir to use the default cwd, or update the configured default cwd.
```

### toolCall exec
```json
{
 "command": "pwd",
 "elevated": false,
 "host": "auto",
 "pty": false,
 "workdir": ""
}
```

### toolResult exec (error)
```
workdir "" is unavailable or not a directory: command was not executed. workdir is treated as a literal path; shell expansions such as "~" are not applied. Use an existing directory, omit an explicit workdir to use the default cwd, or update the configured default cwd.
```

### toolCall exec
```json
{
 "command": "dir",
 "workdir": "<runDir>\\workspace",
 "elevated": false,
 "host": "auto",
 "pty": false
}
```

### toolResult exec (error)
```
workdir "<runDir>\workspace" is unavailable or not a directory: command was not executed. workdir is treated as a literal path; shell expansions such as "~" are not applied. Use an existing directory, omit an explicit workdir to use the default cwd, or update the configured default cwd.
```

### toolCall read
```json
{
 "path": "BOOTSTRAP.md"
}
```

### toolResult read
```
# BOOTSTRAP.md - Hello, World

_You just woke up. Time to figure out who you are._

OpenClaw only seeds this file into a brand-new workspace, alongside `AGENTS.md`, `SOUL.md`, `TOOLS.md`, `IDENTITY.md`, `USER.md`, and `HEARTBEAT.md`. There is no memory yet; it's normal that `memory/` doesn't exist until you create it.

## The Conversation

Don't interrogate. Don't be robotic. Just... talk.

Start with something like:

> "Hey. I just came online. Who am I? Who are you?"

Then figure out together:

1. **Your name** - what should they call you?
2. **Your nature** - what kind of creature are you? (AI assistant is fine, but maybe you're something weirder)
3. **Your vibe** - formal? casual? snarky? warm? what feels right?
4. **Your emoji** - everyone needs a signature.

Offer suggestions if they're stuck. Have fun with it.

## After You Know Who You Are

Update these files with what you learned:

- `IDENTITY.md` - your name, creature, vibe, emoji
- `USER.md` - their name, how to address them, timezone, notes

Then open `SOUL.md` together and talk about:

- What matters to them
- How they want you to behave
- Any boundaries or preferences

Write it down. Make it real.

## Connect (Optional)

Ask how they want to reach you, then guide them through setup for whichever channel(s) they pick (WhatsApp, Telegram, Discord, and more).

## When You Are Done

Delete this file. Once `SOUL.md`, `IDENTITY.md`, or `USER.md` diverges from the starter template, or a `memory/` folder exists, OpenCla
… (168 文字省略)
```
