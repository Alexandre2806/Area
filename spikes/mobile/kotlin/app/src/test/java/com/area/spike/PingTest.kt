package com.area.spike

import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.IOException

class PingTest {
    @Test
    fun okWhenServerAnswersStatusOk() {
        var called = ""
        val result = checkServer("http://10.0.2.2:8080/ ") { url -> called = url; HttpResponse(200, """{"status":"ok"}""") }
        assertEquals(PingResult.OK, result)
        assertEquals("http://10.0.2.2:8080/ping", called)
    }

    @Test
    fun refusesAddressWithoutScheme() {
        assertEquals(PingResult.INVALID_URL, checkServer("10.0.2.2:8080") { error("ne doit pas être appelé") })
    }

    @Test
    fun unexpectedWhenBodyIsNotOk() {
        assertEquals(PingResult.UNEXPECTED, checkServer("http://localhost:8080") { HttpResponse(200, "<html>") })
        assertEquals(PingResult.UNEXPECTED, checkServer("http://localhost:8080") { HttpResponse(500, """{"status":"ok"}""") })
    }

    @Test
    fun unreachableWhenConnectionFails() {
        assertEquals(PingResult.UNREACHABLE, checkServer("http://localhost:1") { throw IOException("refused") })
    }
}
