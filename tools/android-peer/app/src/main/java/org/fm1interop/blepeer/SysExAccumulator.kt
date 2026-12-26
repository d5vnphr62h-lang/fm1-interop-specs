package org.fm1interop.blepeer

/**
 * Turns BLE-MIDI packets into complete v0.3 SysEx frames. Android-free so that
 * the failure paths can be unit tested.
 */
internal class SysExAccumulator(private val log: (String) -> Unit = {}) {
    private val sysex = ArrayList<Byte>()
    private val decoder = BleMidiSysExPacketDecoder()

    val bufferedBytes: Int get() = sysex.size
    var transportErrorCount: Int = 0
        private set

    fun reset() {
        sysex.clear()
        transportErrorCount = 0
    }

    fun accept(packet: ByteArray): List<ByteArray> {
        val decoded = try {
            decoder.decode(packet, sysex.isNotEmpty())
        } catch (e: IllegalArgumentException) {
            // The lost packet may have carried part of the open SysEx.
            sysex.clear()
            transportErrorCount++
            log("DROP BLE-MIDI packet: ${e.message}")
            return emptyList()
        }

        val frames = ArrayList<ByteArray>()
        for (b in decoded) {
            val value = b.toInt() and 0xFF
            // MIDI System Real-Time bytes are out-of-band: they may occur
            // inside SysEx but must never become part of the SysEx payload.
            if (value >= 0xF8) {
                log("REALTIME 0x${value.toString(16)}")
                continue
            }
            if (value == 0xF0) {
                if (sysex.isNotEmpty()) log("SYSEX_ABORT_RESTART")
                sysex.clear()
                sysex.add(b)
            } else if (sysex.isNotEmpty()) {
                if (value >= 0x80 && value != 0xF7) {
                    // Any non-realtime status other than F7 aborts SysEx.
                    log("SYSEX_ABORT status=0x${value.toString(16)}")
                    sysex.clear()
                } else {
                    // A v0.3 frame is at most 25 bytes including F0/F7.
                    // Bound the transport accumulator before appending untrusted input.
                    if (sysex.size >= 25) {
                        log("SYSEX_DROP frame exceeds 25-byte v0.3 limit")
                        sysex.clear()
                        continue
                    }
                    sysex.add(b)
                    if (value == 0xF7) {
                        frames.add(sysex.toByteArray())
                        sysex.clear()
                    }
                }
            } else if (value >= 0x80) {
                log("DROP MIDI status outside SysEx: 0x${value.toString(16)}")
            }
        }
        return frames
    }
}
