# Android BLE-MIDI peer — review update (24 Dec 2026)

This update supersedes the Android source snapshot in COMPLETE_REVIEW_PACKAGE_FOR_GEMINI.md. The original package still contains the authoritative SPEC v0.3, vectors, PR #10 harness and topology.

## Current state

- PR #12 remains Draft, open and unmerged.
- Current head: `47764b8dfb2d62c5c1c31c7f16a038063e62f321`.
- CI run 51601094317: SUCCESS. Android build, JVM unit tests and APK upload all passed.
- 15 JVM tests cover single/multi-frame transfer, ACK/re-ACK, ID conflict, cache expiry/eviction, BUSY, sequence gaps, duplicate frames, TOO_LARGE, APP_REJECTED, disconnect reset, invalid envelope/checksum, invalid sequence fields and ACK/NACK ignore.
- APK artifact ID: 17775065081; size 838,323 bytes; ZIP SHA-256 `820bb7f1ecb65288c3d7c1efaa9b3e0a2448119eadf0a6056b2cd3d048b1065e`.
- No physical Android/Bluefy validation has occurred. BLE-MIDI timestamp and fragmentation interoperability remains open.
- Reassembly timeout remains unspecified because SPEC v0.3 leaves it open pending measurement.

## Current receiver core

File: `tools/android-peer/app/src/main/java/org/fm1interop/blepeer/V03ReceiverCore.kt`

```kotlin
package org.fm1interop.blepeer

/**
 * Transport-independent v0.3 DATA receiver core.
 * The caller supplies a monotonic clock and an application commit function.
 * Reassembly timeout is intentionally not invented; SPEC v0.3 leaves it open.
 */
internal class V03ReceiverCore(
    private val maxSize: Int = 2032,
    private val nowMs: () -> Long,
    private val commit: (ByteArray) -> Boolean
) {
    private data class CacheEntry(val id: Int, val data: ByteArray, val at: Long)
    private var activeId = -1
    private var total = 0
    private val parts = ArrayList<ByteArray>()
    private val cache = ArrayDeque<CacheEntry>()
    private var rejectedId = -1

    init { require(maxSize in 0..2032) }

    fun resetConnection() {
        activeId = -1
        total = 0
        parts.clear()
        cache.clear()
        rejectedId = -1
    }

    fun accept(frame: ByteArray): ByteArray? {
        fun nack(id: Int, reason: Int): ByteArray {
            rejectedId = id
            return makeFrame(3, id, 0, 1, byteArrayOf(reason.toByte()))
        }
        // Keep validation in the SPEC's defined order.
        if (frame.size < 9 || frame.size > 25 ||
            (frame[0].toInt() and 0xFF) != 0xF0 ||
            (frame.last().toInt() and 0xFF) != 0xF7) return null
        if ((frame[1].toInt() and 0xFF) != 0x7D) return null
        if ((frame[2].toInt() and 0xFF) != 3) return null
        val payloadLength = frame.size - 9
        if (payloadLength !in 0..16) return null
        val body = frame.sliceArray(2 until frame.size - 2).map { it.toInt() and 0xFF }
        if (body.any { it > 0x7F }) return null
        var check = 0x2A
        body.forEach { check = check xor it }
        if ((check and 0x7F) != (frame[frame.size - 2].toInt() and 0xFF)) return null
        val type = body[1]
        if (type !in 1..3) return null
        val id = body[2]
        val seq = body[3]
        val count = body[4]
        val payload = body.drop(5).map { it.toByte() }.toByteArray()
        if (type != 1) return null
        // Once a message has been rejected, suppress all its later fragments.
        // A fresh seq=0 explicitly starts a new attempt and clears the slot.
        if (seq == 0 && rejectedId == id) rejectedId = -1
        if (seq > 0 && rejectedId == id) return null
        if (count !in 1..127 || seq >= count) {
            if (activeId == id) { activeId = -1; total = 0; parts.clear() }
            return nack(id, 1)
        }
        if (activeId != -1 && activeId != id) return if (seq == 0) nack(id, 3) else null
        if (activeId == -1) {
            if (seq != 0) return nack(id, 2)
            if (count * 16 > maxSize) return nack(id, 6)
            activeId = id
            total = count
            parts.clear()
        }
        if (count != total) return null
        if (seq < parts.size) return null // identical and conflicting duplicates both preserve transfer
        if (seq > parts.size) {
            activeId = -1; total = 0; parts.clear()
            return nack(id, 2)
        }
        parts.add(payload)
        if (parts.size < total) return null

        val assembled = parts.fold(ByteArray(0)) { acc, part -> acc + part }
        activeId = -1; total = 0; parts.clear()
        val now = nowMs()
        while (cache.isNotEmpty() && now - cache.first().at >= 30_000L) cache.removeFirst()
        val hit = cache.firstOrNull { it.id == id }
        if (hit != null) {
            return if (hit.data.contentEquals(assembled)) makeFrame(2, id, 0, 1, byteArrayOf())
            else nack(id, 4)
        }
        if (!commit(assembled)) return nack(id, 7)
        cache.addLast(CacheEntry(id, assembled.copyOf(), now))
        while (cache.size > 8) cache.removeFirst()
        return makeFrame(2, id, 0, 1, byteArrayOf())
    }

    private fun makeFrame(type: Int, id: Int, seq: Int, total: Int, payload: ByteArray): ByteArray {
        val body = byteArrayOf(3, type.toByte(), id.toByte(), seq.toByte(), total.toByte()) + payload
        var check = 0x2A
        body.forEach { check = check xor (it.toInt() and 0xFF) }
        return byteArrayOf(0xF0.toByte(), 0x7D) + body + byteArrayOf((check and 0x7F).toByte(), 0xF7.toByte())
    }
}

```

## Current JVM tests

File: `tools/android-peer/app/src/test/java/org/fm1interop/blepeer/V03ReceiverCoreTest.kt`

```kotlin
package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class V03ReceiverCoreTest {
    private var now = 0L
    private var commits = 0
    private var rejectCommit = false
    private val receiver = V03ReceiverCore(nowMs = { now }, commit = { commits++; !rejectCommit })

    private fun frame(type: Int, id: Int, seq: Int, total: Int, vararg payload: Int): ByteArray {
        val body = listOf(3, type, id, seq, total) + payload.toList()
        var x = 0x2A
        body.forEach { x = x xor it }
        return (listOf(0xF0, 0x7D) + body + listOf(x and 0x7F, 0xF7)).map { it.toByte() }.toByteArray()
    }
    private fun ack(id: Int) = frame(2, id, 0, 1)
    private fun nack(id: Int, reason: Int) = frame(3, id, 0, 1, reason)

    @Test fun singleFrameCommitsAndAcks() {
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10,0x20)))
        assertEquals(1, commits)
    }

    @Test fun multiFrameCommitsOnlyAfterLastFrame() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10,0x20)))
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x30,0x40)))
        assertEquals(1, commits)
    }

    @Test fun sameMessageWithinCacheIsReAckedWithoutSecondCommit() {
        val f = frame(1,1,0,1,0x10,0x20)
        assertArrayEquals(ack(1), receiver.accept(f))
        now = 1_000
        assertArrayEquals(ack(1), receiver.accept(f))
        assertEquals(1, commits)
    }

    @Test fun sameIdDifferentContentIsConflict() {
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10,0x20)))
        now = 1_000
        assertArrayEquals(nack(1,4), receiver.accept(frame(1,1,0,1,0x30,0x40)))
        assertEquals(1, commits)
    }

    @Test fun cacheExpiresAtThirtySeconds() {
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10,0x20)))
        now = 30_000
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x30,0x40)))
        assertEquals(2, commits)
    }

    @Test fun busyDoesNotDestroyActiveTransfer() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10)))
        assertArrayEquals(nack(2,3), receiver.accept(frame(1,2,0,1,0x20)))
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x30)))
    }

    @Test fun sequenceGapNacksAndRejectsRemainder() {
        assertNull(receiver.accept(frame(1,1,0,3,0x10)))
        assertArrayEquals(nack(1,2), receiver.accept(frame(1,1,2,3,0x30)))
        assertNull(receiver.accept(frame(1,1,1,3,0x20)))
    }

    @Test fun conflictingDuplicatePreservesTransfer() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10)))
        assertNull(receiver.accept(frame(1,1,0,2,0x11)))
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x20)))
        assertEquals(1, commits)
    }

    @Test fun tooLargeIsRejectedBeforeReassembly() {
        val small = V03ReceiverCore(maxSize = 32, nowMs = { now }, commit = { commits++; true })
        assertArrayEquals(nack(1,6), small.accept(frame(1,1,0,3,0x10)))
        assertEquals(0, commits)
    }

    @Test fun applicationRejectIsNotCached() {
        rejectCommit = true
        assertArrayEquals(nack(1,7), receiver.accept(frame(1,1,0,1,0x10)))
        rejectCommit = false
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,0,1,0x10)))
        assertEquals(2, commits)
    }

    @Test fun disconnectClearsCompletionCache() {
        val f = frame(1,1,0,1,0x10)
        assertArrayEquals(ack(1), receiver.accept(f))
        receiver.resetConnection()
        assertArrayEquals(ack(1), receiver.accept(f))
        assertEquals(2, commits)
    }

    @Test fun invalidEnvelopeAndChecksumAreDropped() {
        val f = frame(1,1,0,1,0x10)
        val bad = f.copyOf().also { it[it.lastIndex - 1] = 0 }
        assertNull(receiver.accept(bad))
        assertNull(receiver.accept(f.copyOfRange(0, 8)))
        assertEquals(0, commits)
    }

    @Test fun ninthCommitEvictsOldestCacheEntry() {
        for (id in 0..8) assertArrayEquals(ack(id), receiver.accept(frame(1,id,0,1,id)))
        now = 100
        assertArrayEquals(ack(0), receiver.accept(frame(1,0,0,1,0x55)))
        assertEquals(10, commits)
    }

    @Test fun invalidSequenceFieldsReturnInvalidFieldNack() {
        assertArrayEquals(nack(1,1), receiver.accept(frame(1,1,1,1,0x10)))
        assertNull(receiver.accept(frame(1,1,2,1,0x20)))
        assertEquals(0, commits)
    }

    @Test fun incomingAckAndNackAreNeverAnswered() {
        assertNull(receiver.accept(ack(1)))
        assertNull(receiver.accept(nack(1,2)))
        assertEquals(0, commits)
    }

}

```

## CI command

`gradle --no-daemon :app:testDebugUnitTest :app:assembleDebug`

Do not interpret the CI PASS as physical BLE interoperability. Do not merge PR #12 or alter firmware/product code.