package com.example.app.ui.summary

import com.example.app.data.FakeSummaryRepository
import com.example.app.data.sampleDocument
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class SummaryViewModelTest {
    @Before
    fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `the screen shows the server's figures as the server wrote them`() =
        runTest {
            val viewModel = SummaryViewModel(FakeSummaryRepository(Result.success(sampleDocument())))

            val state = viewModel.uiState.value

            assertFalse(state.loading)
            assertNull(state.error)
            assertEquals("15 Jan 2026, 14:00 UTC", state.asOf)
            assertEquals(
                listOf(
                    FigureRow("cash", "Cash", "$1,000.00"),
                    FigureRow("holdings", "Holdings", "$250.00"),
                    FigureRow("total", "Total", "$1,250.00"),
                ),
                state.figures,
            )
        }

    @Test
    fun `a failed identity check is shown, not hidden`() =
        runTest {
            val failure = "cash + holdings = 1,240.00, but total = 1,250.00"
            val repository = FakeSummaryRepository(Result.success(sampleDocument(failures = listOf(failure))))

            val state = SummaryViewModel(repository).uiState.value

            assertEquals(listOf(failure), state.inconsistencies)
            assertEquals(3, state.figures.size)
        }

    @Test
    fun `a document of another major version asks for an app update`() =
        runTest {
            val repository = FakeSummaryRepository(Result.success(sampleDocument(schemaVersion = 2)))

            val state = SummaryViewModel(repository).uiState.value

            assertEquals(SummaryError.UNSUPPORTED_SCHEMA, state.error)
            assertEquals(emptyList<FigureRow>(), state.figures)
        }

    @Test
    fun `a network failure keeps the figures on screen and says why`() =
        runTest {
            val repository = FakeSummaryRepository(Result.success(sampleDocument()))
            val viewModel = SummaryViewModel(repository)

            repository.answer = Result.failure(IOException("offline"))
            viewModel.refresh()

            val state = viewModel.uiState.value
            assertEquals(SummaryError.NETWORK, state.error)
            assertFalse(state.loading)
            assertEquals(3, state.figures.size)
            assertEquals(2, repository.calls)
        }
}
