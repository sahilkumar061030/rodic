# Live-change playbook — variant A

The panel will ask for a change to `backend/app/domain/variants/variant_a.py`.
It is the right seam: ~180 lines, no imports from `services/`, three pure
functions plus one query.

Rehearse all five. Each is a single edit and a single command.

```bash
# after any edit
docker compose restart api
make test -k variant_a
```

Keep this file open on a second monitor; narrate the *reason*, not the syntax.

---

## Change 1 — accept "§13.3" and "clause no. 13.3"

**Why it is plausible:** real question writers use section signs and "no.".

Find `CLAUSE_REF` and add the alternatives:

```python
CLAUSE_REF = re.compile(
    r"(?:§|\b(?:clause|cl\.?|section|sec\.?|para(?:graph)?\.?|article|art\.?)\s*(?:no\.?\s*)?)"
    r"(\d+(?:\.\d+)*)",
    re.IGNORECASE,
)
```

Then:

```bash
curl -s localhost:8000/health >/dev/null && make test -k variant_a
```

Add one assertion to `test_detect_clause_phrasings`:

```python
assert detect_clauses("what does §13.3 require?") == ["13.3"]
assert detect_clauses("clause no. 13.3") == ["13.3"]
```

**Say:** "The regex is the only place phrasings are decided, so this cannot
affect retrieval, the ACL or the answer format."

---

## Change 2 — also return the parent clause

**Why it is plausible:** "clause 13.3" is often meaningless without 13.2's
claim procedure.

In `detect_clauses`, after the dedupe, append the parent of each dotted clause:

```python
    parents: list[str] = []
    for number in ordered:
        parts = number.split(".")
        for depth in range(len(parts) - 1, 0, -1):
            parent = ".".join(parts[:depth])
            if parent not in ordered and parent not in parents:
                parents.append(parent)
    return ordered + parents
```

**Say:** "Context expansion happens at candidate-selection time, so the parent is
subject to the same ACL and the same effective-date filter. It can never widen
what the user is allowed to see."

Add to the test:

```python
assert detect_clauses("clause 13.3 only") == ["13.3", "13"]
```

---

## Change 3 — make the returned clause configurable

**Why it is plausible:** some deployments want the parent *first*.

Add a parameter and read it from settings:

```python
def detect_clauses(query: str, *, include_parent: bool = True) -> list[str]:
```

and in `VariantA.candidates`:

```python
        numbers = detect_clauses(ctx.query, include_parent=settings.variant_include_parent)
```

with `variant_include_parent: bool = True` in `core/config.py` and
`VARIANT_INCLUDE_PARENT` in `.env.example`.

**Say:** "Behaviour is a knob, not a fork. The default preserves the tested path,
so nothing regresses."

---

## Change 4 — reject a clause the user is not allowed to see, without a hint

**Why it is plausible:** this is the security edge of the exact path.

In `exact_lookup`, after the query, add an explicit assertion so the invariant is
tested rather than assumed:

```python
    allowed = chunk_predicate(ctx.scope)
    rows = (await session.execute(stmt)).all()
    if not ctx.scope.is_unrestricted():
        # belt and braces: the WHERE clause already did this
        assert all(row[0].package_scope in (None, *ctx.scope.package_ids) for row in rows)
```

**Say:** "The predicate is in the SQL. This is a cheap runtime assertion that the
predicate was not accidentally dropped from the statement."

---

## Change 5 — support a bare clause number

**Why it is plausible:** users type `13.3` and nothing else.

`BARE_CLAUSE` + `BARE_INTENT` already handle it in this build. Show it, then
widen it:

```python
BARE_INTENT = re.compile(
    r"\b(what|explain|read|show|quote|text|say|says|clause|detail|details)\b",
    re.IGNORECASE,
)
```
and allow a bare number with no verb when the whole query is just the number:

```python
    if not found:
        bare = BARE_CLAUSE.match(query)
        if bare:
            found.append(bare.group(1))
```

**Say the risk out loud:** "A bare number is ambiguous — '13.3' could be a
measurement. That is why the default requires an intent word, and why the eval
set has no bare-number question."

---

## If the panel picks something not on this list

Four questions, in order:

1. **Does it change which chunks are candidates, or how they are ordered?**
   Candidates → `variant_a.py`. Ordering → also `variant_a.finalize`.
2. **Does it need data the chunk does not carry?** If yes, it is a schema change
   and a migration — say so and scope it honestly.
3. **Can it widen the authorised set?** If yes, it does not go in the variant
   module; it goes in `domain/access.py` and it needs an access test.
4. **What is the one-line test?** Write it first, watch it fail, then edit.

Then run `make test` (whole suite, not just `-k variant_a`) because a change to
candidate selection can affect the panel scenario.
