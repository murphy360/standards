package com.example.app.ui.summary

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.app.R

/** The screen's entry point: collects the ViewModel's one state, lifecycle-aware. */
@Composable
fun SummaryRoute(
    viewModel: SummaryViewModel,
    modifier: Modifier = Modifier,
) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    SummaryScreen(uiState = uiState, onRefresh = viewModel::refresh, modifier = modifier)
}

/**
 * Renders [uiState] and sends events up through [onRefresh]. No arithmetic, no formatting
 * rules and no business decisions here: every figure is shown as the server wrote it.
 */
@Composable
fun SummaryScreen(
    uiState: SummaryUiState,
    onRefresh: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (uiState.loading) {
            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
        }
        uiState.error?.let { error ->
            Text(text = stringResource(error.message()), color = MaterialTheme.colorScheme.error)
            Button(onClick = onRefresh) { Text(stringResource(R.string.summary_retry)) }
        }
        if (uiState.inconsistencies.isNotEmpty()) {
            Text(stringResource(R.string.summary_inconsistent), color = MaterialTheme.colorScheme.error)
            uiState.inconsistencies.forEach { Text(it, style = MaterialTheme.typography.bodySmall) }
        }
        LazyColumn(modifier = Modifier.weight(1f)) {
            items(uiState.figures, key = { it.id }) { figure -> FigureLine(figure) }
        }
        uiState.asOf?.let { Text(stringResource(R.string.summary_as_of, it)) }
    }
}

@Composable
private fun FigureLine(figure: FigureRow) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(figure.label)
        Text(figure.display, style = MaterialTheme.typography.titleMedium)
    }
}

private fun SummaryError.message(): Int =
    when (this) {
        SummaryError.NETWORK -> R.string.summary_error_network
        SummaryError.UNREADABLE_DOCUMENT -> R.string.summary_error_unreadable
        SummaryError.UNSUPPORTED_SCHEMA -> R.string.summary_error_update_app
    }
