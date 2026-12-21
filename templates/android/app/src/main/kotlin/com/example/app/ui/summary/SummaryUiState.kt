package com.example.app.ui.summary

/**
 * Everything the summary screen shows, as one immutable value. The ViewModel exposes it as a
 * single StateFlow; the screen renders it and sends events back. State flows down, events up.
 */
data class SummaryUiState(
    val loading: Boolean = true,
    val asOf: String? = null,
    val figures: List<FigureRow> = emptyList(),
    /** The server's failed identity checks. The screen shows them; it never hides them. */
    val inconsistencies: List<String> = emptyList(),
    val error: SummaryError? = null,
)

/** One figure, ready to show: the server's label and its formatted value, untouched. */
data class FigureRow(
    val id: String,
    val label: String,
    val display: String,
)

/** Why there is nothing to show. The screen maps each to a string resource. */
enum class SummaryError {
    NETWORK,
    UNREADABLE_DOCUMENT,
    UNSUPPORTED_SCHEMA,
}
