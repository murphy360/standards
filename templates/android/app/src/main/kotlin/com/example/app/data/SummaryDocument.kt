package com.example.app.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/**
 * The server's view model for the summary screen (murphy360/standards, "Architecture" and
 * docs/server-owned-presentation.md). Every figure arrives computed, formatted and labelled:
 * the app shows [Figure.display] as it is and never does arithmetic on it.
 *
 * The document carries meaning, not layout: values, units, labels and as-of times, never
 * positions, colours or widgets.
 */
@Serializable
data class SummaryDocument(
    /** The major version of the document. Within one, the server only adds fields. */
    @SerialName("schema_version") val schemaVersion: Int,
    /** When the figures were true, ISO 8601. */
    @SerialName("as_of") val asOf: String,
    /** The same time, formatted by the server for the screen. */
    @SerialName("as_of_display") val asOfDisplay: String,
    val figures: List<Figure>,
    /** The server's identity checks on this document (parts sum to totals, and the like). */
    val consistency: Consistency,
)

@Serializable
data class Figure(
    /** Stable id, from the server's definitions module. */
    val id: String,
    val label: String,
    /** The figure as the screen shows it, formatted by the server: "$1,250.00". */
    val display: String,
    /** The unit of the figure ("USD", "kg", "points"), for accessibility and tests. */
    val unit: String? = null,
)

@Serializable
data class Consistency(
    val ok: Boolean,
    /** One line per identity that failed, written by the server for a person to read. */
    val failures: List<String> = emptyList(),
)

/** The schema major version this app reads. A different one is shown as "update the app". */
const val SUPPORTED_SCHEMA_VERSION = 1

/** How the app reads the document: unknown fields are ignored, so the server may add them. */
val DocumentJson = Json { ignoreUnknownKeys = true }
