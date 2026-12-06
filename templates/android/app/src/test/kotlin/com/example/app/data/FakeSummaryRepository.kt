package com.example.app.data

/** A repository that answers with what the test gave it: a document, or a failure to throw. */
class FakeSummaryRepository(
    var answer: Result<SummaryDocument>,
) : SummaryRepository {
    var calls = 0
        private set

    override suspend fun summary(): SummaryDocument {
        calls++
        return answer.getOrThrow()
    }
}

/** A made-up document, as the server would send it. */
fun sampleDocument(
    schemaVersion: Int = SUPPORTED_SCHEMA_VERSION,
    failures: List<String> = emptyList(),
) = SummaryDocument(
    schemaVersion = schemaVersion,
    asOf = "2026-01-15T14:00:00Z",
    asOfDisplay = "15 Jan 2026, 14:00 UTC",
    figures =
        listOf(
            Figure(id = "cash", label = "Cash", display = "$1,000.00", unit = "USD"),
            Figure(id = "holdings", label = "Holdings", display = "$250.00", unit = "USD"),
            Figure(id = "total", label = "Total", display = "$1,250.00", unit = "USD"),
        ),
    consistency = Consistency(ok = failures.isEmpty(), failures = failures),
)
