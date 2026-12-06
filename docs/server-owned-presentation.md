# Server-owned presentation

How a project keeps the figures on every screen equal to the server's. The rules are in the README, "Architecture";
this page shows how to build them. Use it where the numbers matter: money, health, scores.

## The problem it solves

An app that adds, subtracts or reformats numbers itself ends up disagreeing with the server, and with its own other
screens. Two screens round differently, one screen sums two sources the server never combined, a total on the
device misses a fee the server counts. The fix is that the app never computes a figure: the server sends each one
computed, formatted and labelled, and the app shows it as it came.

## Three layers, only one coupled to the app

| Layer | Knows | Never knows |
|---|---|---|
| **Definitions module** (the domain) | what each measure is and how it is computed, from the source of truth | any client, any screen |
| **Presentation adapter** (backend for frontend) | which figures a screen needs, their labels, units and formatting | layout, colours, widgets |
| **App** | layout, navigation, interaction | how a figure is computed |

The definitions module is the only place a measure is defined. The API, the reports and the presentation adapter
all call it, so a total means the same thing everywhere. The presentation adapter is a thin translation layer: it
picks figures, formats them and labels them. It holds no business logic of its own (Azure Architecture Center,
[Backends for Frontends](https://learn.microsoft.com/azure/architecture/patterns/backends-for-frontends)). Only this
adapter changes when an app's needs change.

## The document

One document per screen (or per app), versioned. It carries meaning, not layout: values, units, labels and as-of
times. It never carries positions, colours or widget types; full server-driven UI is out of scope.

```json
{
  "schema_version": 1,
  "as_of": "2026-01-15T14:00:00Z",
  "as_of_display": "15 Jan 2026, 14:00 UTC",
  "figures": [
    {"id": "cash", "label": "Cash", "display": "$1,000.00", "unit": "USD"},
    {"id": "holdings", "label": "Holdings", "display": "$250.00", "unit": "USD"},
    {"id": "total", "label": "Total", "display": "$1,250.00", "unit": "USD"}
  ],
  "consistency": {"ok": true, "failures": []}
}
```

The app's repository fetches it, and its ViewModel maps it to the screen's `UiState` field for field, with no
arithmetic. `templates/android/` is that app side, with its tests.

## The identity test

Where the document is built, the server checks the identities that must hold between its figures: parts sum to
their total, a balance equals its opening value plus its movements. It checks the values, not the formatted text,
and money is held as a decimal or in integer minor units (cents), never as a float.

```python
from decimal import Decimal

# Which figures must add up to which: (the whole, its parts). Ids from the definitions module.
IDENTITIES = [("total", ("cash", "holdings"))]


def check_identities(values: dict[str, Decimal]) -> dict:
    failures = []
    for whole, parts in IDENTITIES:
        summed = sum((values[p] for p in parts), Decimal(0))
        if summed != values[whole]:
            failures.append(
                f"{' + '.join(parts)} = {summed}, but {whole} = {values[whole]}"
            )
    return {"ok": not failures, "failures": failures}
```

The result goes into the document as `consistency`, on every request. When it fails, the app shows the failure next
to the figures; it never hides it and never "fixes" a figure itself. The server's tests run the same check:

```python
def test_the_summary_passes_its_identities():
    document = summary_document(made_up_account(), as_of=AS_OF)
    assert document["consistency"] == {"ok": True, "failures": []}


def test_a_broken_identity_is_reported():
    result = check_identities(
        {"cash": Decimal("1000"), "holdings": Decimal("250"), "total": Decimal("1240")}
    )
    assert result == {
        "ok": False,
        "failures": ["cash + holdings = 1250, but total = 1240"],
    }
```

## Versioning: additive only

- The document has a `schema_version`, its major version.
- Within a major version the server only adds fields. It never renames a field, removes one or changes its meaning
  or type.
- Clients ignore fields they do not know (`Json { ignoreUnknownKeys = true }` with kotlinx.serialization), so an
  added field breaks no app already installed.
- A breaking change is the next major version. The server serves it beside the old one (a new path, or a version
  the client asks for) until the apps in use have moved, then retires the old one.
- A client that receives a major version it does not know says so ("update the app") instead of guessing.

## The contract test

The server and the app each test one side of the same document.

1. The server's test builds the current document from made-up data and compares it with a committed file,
   `summary-document.json`. A change to the document shows in that file's diff, in review.
2. The app keeps a copy of the file in its test resources. Its contract test parses it and maps it to `UiState`
   (`SummaryDocumentContractTest` in the template). When the server changes the document, copy the file across: the
   app's test says whether it still reads it.

Where server and app live in one repository, both tests read the same file and no copy is needed.

## The tests this gives

- ViewModel tests with a fake repository: the screen shows the server's figures as they came, shows a failed
  identity, asks for an update on an unknown major version and keeps its figures when the network fails.
- The contract test, on both sides.
- The server's identity test, where the document is built.
- Domain tests of the definitions module, with no framework: it is behind ports and adapters (README,
  "Architecture").
