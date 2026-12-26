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
    var framingErrorCount: Int = 0
        private set
    var checksumErrorCount: Int = 0
        private set
    var protocolErrorCount: Int = 0
        private set
    var sequenceErrorCount: Int = 0
        private set
    var duplicateConflictCount: Int = 0
        private set

    init { require(maxSize in 0..2032) }

    fun resetConnection() {
        activeId = -1
        total = 0
        parts.clear()
        cache.clear()
        rejectedId = -1
        framingErrorCount = 0
        checksumErrorCount = 0
        protocolErrorCount = 0
        sequenceErrorCount = 0
        duplicateConflictCount = 0
    }

    fun accept(frame: ByteArray): ByteArray? {
        fun nack(id: Int, reason: Int): ByteArray {
            rejectedId = id
            return makeFrame(3, id, 0, 1, byteArrayOf(reason.toByte()))
        }
        // Keep validation in the SPEC's defined order.
        if (frame.size < 9 || frame.size > 25 ||
            (frame[0].toInt() and 0xFF) != 0xF0 ||
            (frame.last().toInt() and 0xFF) != 0xF7) {
            framingErrorCount++
            return null
        }
        if ((frame[1].toInt() and 0xFF) != 0x7D) {
            protocolErrorCount++
            return null
        }
        if ((frame[2].toInt() and 0xFF) != 3) {
            protocolErrorCount++
            return null
        }
        val payloadLength = frame.size - 9
        if (payloadLength !in 0..16) {
            framingErrorCount++
            return null
        }
        val body = frame.sliceArray(2 until frame.size - 2).map { it.toInt() and 0xFF }
        if (body.any { it > 0x7F }) {
            framingErrorCount++
            return null
        }
        var check = 0x2A
        body.forEach { check = check xor it }
        if ((check and 0x7F) != (frame[frame.size - 2].toInt() and 0xFF)) {
            checksumErrorCount++
            return null
        }
        val type = body[1]
        if (type !in 1..3) {
            protocolErrorCount++
            return null
        }
        val id = body[2]
        val seq = body[3]
        val count = body[4]
        val payload = body.drop(5).map { it.toByte() }.toByteArray()

        // A rejected DATA message suppresses later fragments before their
        // transfer fields are interpreted. A new seq=0 attempt clears the slot.
        // This ordering also applies when the later fragment has invalid fields.
        if (type == 1) {
            if (seq == 0 && rejectedId == id) rejectedId = -1
            else if (seq > 0 && rejectedId == id) return null
        }

        // Apply the common SPEC field checks to DATA, ACK and NACK. ACK/NACK
        // are never answered, but malformed control frames still count.
        if (count !in 1..127 || seq >= count) {
            protocolErrorCount++
            if (type == 1) {
                if (activeId == id) { activeId = -1; total = 0; parts.clear() }
                return nack(id, 1)
            }
            return null
        }
        if (type == 2 && (seq != 0 || count != 1 || payload.isNotEmpty())) {
            protocolErrorCount++
            return null
        }
        if (type == 3 && (seq != 0 || count != 1 || payload.size != 1)) {
            protocolErrorCount++
            return null
        }
        if (type != 1) return null
        if (count !in 1..127 || seq >= count) {
            protocolErrorCount++
            if (activeId == id) { activeId = -1; total = 0; parts.clear() }
            return nack(id, 1)
        }
        if (activeId != -1 && activeId != id) return if (seq == 0) nack(id, 3) else null
        if (activeId == -1) {
            if (seq != 0) {
                sequenceErrorCount++
                return nack(id, 2)
            }
            if (count * 16 > maxSize) return nack(id, 6)
            activeId = id
            total = count
            parts.clear()
        }
        if (count != total) {
            duplicateConflictCount++
            return null
        }
        if (seq < parts.size) {
            if (!parts[seq].contentEquals(payload)) duplicateConflictCount++
            return null
        }
        if (seq > parts.size) {
            sequenceErrorCount++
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
            else {
                duplicateConflictCount++
                nack(id, 4)
            }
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
