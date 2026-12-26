package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class SingleCentralSessionTest {
    @Test fun firstCentralOwnsTheSession() {
        val session = SingleCentralSession()
        assertTrue(session.connect("central-A"))
        assertTrue(session.isActive("central-A"))
        assertFalse(session.isActive("central-B"))
    }

    @Test fun secondCentralCannotReplaceActiveOwner() {
        val session = SingleCentralSession()
        assertTrue(session.connect("central-A"))
        assertFalse(session.connect("central-B"))
        assertTrue(session.isActive("central-A"))
        assertFalse(session.isActive("central-B"))
    }

    @Test fun repeatedConnectionCallbackForSameCentralIsIdempotent() {
        val session = SingleCentralSession()
        assertTrue(session.connect("central-A"))
        assertTrue(session.connect("central-A"))
        assertTrue(session.isActive("central-A"))
    }

    @Test fun disconnectFromRejectedCentralDoesNotClearOwner() {
        val session = SingleCentralSession()
        assertTrue(session.connect("central-A"))
        assertFalse(session.disconnect("central-B"))
        assertTrue(session.isActive("central-A"))
    }

    @Test fun activeDisconnectAllowsNextCentral() {
        val session = SingleCentralSession()
        assertTrue(session.connect("central-A"))
        assertTrue(session.disconnect("central-A"))
        assertTrue(session.connect("central-B"))
        assertTrue(session.isActive("central-B"))
    }

    @Test fun clearDropsSessionOwnership() {
        val session = SingleCentralSession()
        assertTrue(session.connect("central-A"))
        session.clear()
        assertFalse(session.isActive("central-A"))
        assertTrue(session.connect("central-B"))
    }
}
