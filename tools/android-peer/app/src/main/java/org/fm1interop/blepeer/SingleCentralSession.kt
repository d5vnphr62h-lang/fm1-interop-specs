package org.fm1interop.blepeer

/**
 * Enforces the v0.3 peer's one-transport-connection boundary.
 * Android GATT may report more than one central; receiver/cache state is
 * intentionally shared only with the first accepted central.
 */
internal class SingleCentralSession {
    private var activeId: String? = null

    @Synchronized
    fun connect(deviceId: String): Boolean {
        require(deviceId.isNotBlank())
        val current = activeId
        if (current == null) {
            activeId = deviceId
            return true
        }
        return current == deviceId
    }

    @Synchronized
    fun isActive(deviceId: String): Boolean = activeId == deviceId

    /** Returns true only when the active central was disconnected. */
    @Synchronized
    fun disconnect(deviceId: String): Boolean {
        if (activeId != deviceId) return false
        activeId = null
        return true
    }

    @Synchronized
    fun clear() {
        activeId = null
    }
}
