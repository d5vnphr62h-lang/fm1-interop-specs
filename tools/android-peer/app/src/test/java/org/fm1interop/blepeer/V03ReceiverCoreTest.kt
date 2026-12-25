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

    @Test fun identicalDuplicateIsIgnoredWithoutConflictCount() {
        val first = frame(1,1,0,2,0x10)
        assertNull(receiver.accept(first))
        assertNull(receiver.accept(first.copyOf()))
        assertEquals(0, receiver.duplicateConflictCount)
        assertArrayEquals(ack(1), receiver.accept(frame(1,1,1,2,0x20)))
        assertEquals(1, commits)
    }

    @Test fun conflictingDuplicateIsCountedAndTransferPreserved() {
        assertNull(receiver.accept(frame(1,1,0,2,0x10)))
        assertNull(receiver.accept(frame(1,1,0,2,0x11)))
        assertEquals(1, receiver.duplicateConflictCount)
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
