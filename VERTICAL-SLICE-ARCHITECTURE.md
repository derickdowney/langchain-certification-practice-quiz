# Architecture: Vertical Slices

Organize code by **feature**, not by technical layer. Optimize for the fewest files an agent must read to make a change.

## Layout

```
features/<verb_noun>/   # one folder per user action
  handler.py            # pure logic + its own request/response/error types
  <adapter>.py          # thin I/O entry points (web.py, cli.py, api.py, ...)
  test_handler.py       # tests live with the slice
shared/                 # small kernel: core domain rules, persistence, telemetry, Result type
hosts/                  # app shells (web server, CLI loop) that only register slices
bootstrap/              # config + wiring: config -> dependencies -> host
```

## Rules

1. **A feature is a folder.** Adding one means adding a new `features/` folder plus one registration line per host. Don't edit other slices.
2. **Handlers are pure.** No framework imports (HTTP, CLI, ORM sessions) in `handler.py`. Dependencies come in through the constructor.
3. **Adapters are thin.** They parse input, call the handler and format output. No business logic.
4. **Slices own their models.** Request, response and error types live in the slice. No global `dtos/`, `view_models/` or `presenters/`.
5. **Prefer duplication over coupling.** Two similar slices may repeat code. Extract to `shared/` only when there are 3 or more real users and the concept is truly shared.
6. **Keep `shared/` small.** Put core domain rules and invariants there (one source of truth), plus infrastructure every slice needs.
7. **Add interfaces only when there are 2+ implementations.** No speculative ABCs, ports or factories.
8. **Slices don't import each other.** If they need to, move the shared piece to `shared/` or let the host compose them.
9. **Make dependencies explicit.** Pass dependencies in. Reach for global/app state only inside adapters.
10. **Keep names predictable.** Every slice uses the same filenames, so paths can be guessed without searching.

## When a slice grows

If one slice gets large (a few hundred lines with real business rules), add internal structure *inside that slice only*, e.g. `domain.py` / `handler.py`. Never add app-wide layers.

## Don't

- Add app-wide layers (`domain/`, `application/`, `interfaces/`, `infrastructure/`)
- Add controllers, presenters or mapping layers between handler and adapter
- Put DI containers or registries in place of plain constructor wiring
