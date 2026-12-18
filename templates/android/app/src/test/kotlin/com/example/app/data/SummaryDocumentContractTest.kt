package com.example.app.data

import com.example.app.ui.summary.toUiState
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/**
 * The contract test: the app parses the server's current document. summary-document.json is
 * the document the server's own contract test writes (docs/server-owned-presentation.md);
 * copy it here whenever the server changes it, and this test says whether the app still
 * reads it.
 */
class SummaryDocumentContractTest {
    private fun serverDocument(): String =
        checkNotNull(javaClass.getResource("/summary-document.json")) {
            "summary-document.json is missing from the test resources"
        }.readText()

    @Test
    fun `the app reads the server's current document`() {
        val document = DocumentJson.decodeFromString<SummaryDocument>(serverDocument())

        assertEquals(SUPPORTED_SCHEMA_VERSION, document.schemaVersion)
        val state = toUiState(document)
        assertNull(state.error)
        assertEquals(document.figures.map { it.display }, state.figures.map { it.display })
    }

    @Test
    fun `a field the server added later is ignored`() {
        val withNewField = serverDocument().replaceFirst("{", "{\"added_in_a_later_release\": 1,")

        val document = DocumentJson.decodeFromString<SummaryDocument>(withNewField)

        assertEquals(SUPPORTED_SCHEMA_VERSION, document.schemaVersion)
    }
}
