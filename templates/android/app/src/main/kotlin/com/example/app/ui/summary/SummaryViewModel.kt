package com.example.app.ui.summary

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.SUPPORTED_SCHEMA_VERSION
import com.example.app.data.SummaryDocument
import com.example.app.data.SummaryRepository
import java.io.IOException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.serialization.SerializationException

/**
 * Holds the summary screen's state. It maps the server's document to [SummaryUiState] and
 * does no arithmetic: every figure is the server's, as the server formatted it.
 */
class SummaryViewModel(
    private val repository: SummaryRepository,
) : ViewModel() {
    private val _uiState = MutableStateFlow(SummaryUiState())

    /** The one state of the screen. */
    val uiState: StateFlow<SummaryUiState> = _uiState.asStateFlow()

    init {
        refresh()
    }

    /** An event from the screen: fetch the document again. */
    fun refresh() {
        _uiState.update { it.copy(loading = true, error = null) }
        viewModelScope.launch {
            val error =
                try {
                    _uiState.value = toUiState(repository.summary())
                    null
                } catch (e: CancellationException) {
                    throw e
                } catch (e: IOException) {
                    SummaryError.NETWORK
                } catch (e: SerializationException) {
                    SummaryError.UNREADABLE_DOCUMENT
                }
            if (error != null) {
                // Keep what was on screen; say why it could not be refreshed.
                _uiState.update { it.copy(loading = false, error = error) }
            }
        }
    }
}

/** The document as the screen shows it: a mapping, field for field, with no arithmetic. */
internal fun toUiState(document: SummaryDocument): SummaryUiState {
    if (document.schemaVersion != SUPPORTED_SCHEMA_VERSION) {
        return SummaryUiState(loading = false, error = SummaryError.UNSUPPORTED_SCHEMA)
    }
    return SummaryUiState(
        loading = false,
        asOf = document.asOfDisplay,
        figures = document.figures.map { FigureRow(id = it.id, label = it.label, display = it.display) },
        inconsistencies = document.consistency.failures,
    )
}
