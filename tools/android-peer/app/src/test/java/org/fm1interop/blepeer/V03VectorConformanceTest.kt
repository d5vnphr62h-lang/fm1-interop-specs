package org.fm1interop.blepeer

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import java.nio.charset.StandardCharsets

/**
 * Runs the canonical repository v0.3 vectors against the Android receiver core.
 *
 * V3-20 is deliberately excluded: the specification leaves reassembly timeout
 * unconfigured, so this test must not invent a timeout value or claim a PASS.
 */
class V03VectorConformanceTest {
    @Test fun canonicalVectorsMatchReceiverCore() {
        val stream = javaClass.classLoader!!.getResourceAsStream("v0.3-vectors.json")
            ?: error("missing canonical v0.3-vectors.json test resource")
        val root = JSONObject(String(stream.readBytes(), StandardCharsets.UTF_8))
        assertEquals("0.3", root.getString("protocol_version"))
        val scenarios = root.getJSONArray("scenarios")
        var executed = 0
        var intentionallyOpen = 0

        for (scenarioIndex in 0 until scenarios.length()) {
            val scenario = scenarios.getJSONObject(scenarioIndex)
            val scenarioId = scenario.getString("id")
            if (scenarioId == "V3-20") {
                // Timeout value is intentionally unresolved by SPEC v0.3.
                intentionallyOpen++
                continue
            }

            var now = 0L
            var successfulCommits = 0
            var rejectApplication = false
            val receiver = V03ReceiverCore(
                maxSize = scenario.optInt("max_size", 2032),
                nowMs = { now },
                commit = {
                    if (rejectApplication) false
                    else {
                        successfulCommits++
                        true
                    }
                }
            )
            val steps = scenario.getJSONArray("steps")
            for (stepIndex in 0 until steps.length()) {
                val step = steps.getJSONObject(stepIndex)
                now = step.optLong("at_ms", now)
                val commitsBefore = successfulCommits
                val duplicateConflictsBefore = receiver.duplicateConflictCount
                val actualTx = when {
                    step.optBoolean("disconnect", false) -> {
                        receiver.resetConnection()
                        emptyList()
                    }
                    step.has("timeout") -> error("$scenarioId timeout step must remain excluded")
                    step.has("rx") -> {
                        rejectApplication = step.optString("app", "") == "reject"
                        val response = receiver.accept(parseHex(step.getString("rx")))
                        rejectApplication = false
                        if (response == null) emptyList() else listOf(response)
                    }
                    else -> error("$scenarioId step has no supported action")
                }

                val expectedTx = step.getJSONArray("tx").toByteArrays()
                assertEquals("$scenarioId step $stepIndex response count", expectedTx.size, actualTx.size)
                expectedTx.zip(actualTx).forEachIndexed { responseIndex, (expected, actual) ->
                    assertArrayEquals("$scenarioId step $stepIndex response $responseIndex", expected, actual)
                }
                val counter = step.optString("counter", "")
                val counterDelta = when (counter) {
                    "framing_or_7bit_errors" -> receiver.framingErrorCount - framingBefore
                    "checksum_errors" -> receiver.checksumErrorCount - checksumBefore
                    "protocol_errors" -> receiver.protocolErrorCount - protocolBefore
                    "sequence_errors" -> receiver.sequenceErrorCount - sequenceBefore
                    "duplicate_conflicts" -> receiver.duplicateConflictCount - conflictsBefore
                    "" -> null
                    else -> error("$scenarioId step $stepIndex has unknown counter $counter")
                }
                if (counterDelta != null) {
                    assertEquals("$scenarioId step $stepIndex counter $counter", 1, counterDelta)
                }
                val committedThisStep = successfulCommits - commitsBefore
                assertEquals(
                    "$scenarioId step $stepIndex successful commit",
                    step.optBoolean("commit", false),
                    committedThisStep == 1
                )
                if (step.optString("counter", "") == "duplicate_conflicts") {
                    assertEquals(
                        "$scenarioId step $stepIndex duplicate conflict counter",
                        1,
                        receiver.duplicateConflictCount - duplicateConflictsBefore
                    )
                }
            }
            executed++
        }

        assertEquals("all non-timeout canonical vectors should execute", 21, executed)
        assertEquals("only the unconfigured timeout vector remains open", 1, intentionallyOpen)
    }

    private fun JSONArray.toByteArrays(): List<ByteArray> =
        (0 until length()).map { parseHex(getString(it)) }

    private fun parseHex(value: String): ByteArray =
        value.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }
            .map { token -> token.toInt(16).also { require(it in 0..255) }.toByte() }
            .toByteArray()
}
