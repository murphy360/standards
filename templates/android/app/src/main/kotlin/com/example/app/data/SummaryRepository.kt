package com.example.app.data

/**
 * The data layer for the summary screen: the single source of truth is the server's
 * document. An implementation fetches that one document and parses it with [DocumentJson].
 * It never merges two sources into one figure and never computes a figure itself.
 */
interface SummaryRepository {
    /**
     * The server's current summary document.
     *
     * @throws java.io.IOException when the server cannot be reached.
     * @throws kotlinx.serialization.SerializationException when the document cannot be read.
     */
    suspend fun summary(): SummaryDocument
}
