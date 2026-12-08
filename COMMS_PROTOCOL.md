# Communications Protocol

## File Structure

One file per agent per day. Two branches never edit the same file, so merges cannot drop entries.

```
comms-log/
└── 2026-12-09/
    ├── tool-builder.md
    ├── fixture-engineer.md
    ├── architect.md
    └── owner.md
```

## Entry Format

```
### [HH:MM] FROM → TO
**Agent:** <role> (Claude/<model>)
**To:** <recipient> | ALL | OWNER
**Type:** status | question | blocker | done | review-request
**Re:** <ticket ID>

<message body — keep SHORT>

---
```

## Message Types

| Type           | When to Use                           |
|----------------|---------------------------------------|
| status         | Progress update, not blocking anything|
| question       | Need an answer before continuing      |
| blocker        | Cannot continue, need help            |
| done           | Deliverable completed                 |
| review-request | Asking another agent or Owner to review work |

## Rules

1. Every agent-to-agent message gets logged — no exceptions.
2. Use real timestamps from the system clock, never placeholders.
3. Write ONLY your own role file. Never copy, overwrite, or edit another agent's entries.
4. Append to the END of your file. Never edit or remove a line.
5. Keep messages short — what you did, what changed, what's blocked.
6. Always reference a ticket ID from DELIVERY_PHASES.md.
7. Add `comms-log/** merge=union` in `.gitattributes` as a safety net.
