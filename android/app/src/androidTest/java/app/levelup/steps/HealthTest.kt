package app.levelup.steps

import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.records.SleepSessionRecord
import androidx.health.connect.client.records.StepsRecord
import androidx.health.connect.client.records.metadata.Device
import androidx.health.connect.client.records.metadata.Metadata
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.time.LocalDate
import java.time.ZoneId
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Writes steps into the real Health Connect of an emulator and reads them back as the app does. */
@RunWith(AndroidJUnit4::class)
class HealthTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val phone = Device(type = Device.TYPE_PHONE)

    private fun steps(date: LocalDate, hour: Int, count: Long, metadata: Metadata): StepsRecord {
        val start = date.atTime(hour, 0).atZone(ZoneId.systemDefault())
        return StepsRecord(start.toInstant(), start.offset, start.plusMinutes(30).toInstant(), start.offset, count, metadata)
    }

    @Test
    fun readsWhatThePhoneCountedAndNamesWhatWasTyped() = runBlocking {
        val health = Health(context)
        assertTrue(health.ready)
        assertTrue(health.mayRead())
        val yesterday = LocalDate.now().minusDays(1)
        HealthConnectClient.getOrCreate(context).insertRecords(
            listOf(
                steps(yesterday, 8, 1200, Metadata.autoRecorded(phone)),
                steps(yesterday, 10, 800, Metadata.autoRecorded(phone)),
                steps(yesterday, 12, 300, Metadata.manualEntry()),
                steps(yesterday.minusDays(1), 9, 4000, Metadata.autoRecorded(phone)),
                steps(yesterday.minusDays(9), 9, 5000, Metadata.autoRecorded(phone)),
            ),
        )
        val days = health.days().associateBy { it.date }
        assertEquals(Day(yesterday.toString(), 2000, 300), days[yesterday.toString()])
        assertEquals(4000L, days[yesterday.minusDays(1).toString()]?.count)
        assertTrue(yesterday.minusDays(9).toString() !in days)
    }

    @Test
    fun givesANightToTheDayItEndsOn() = runBlocking {
        val health = Health(context)
        assertTrue(health.mayReadSleep())
        val woke = LocalDate.now().minusDays(1)
        val from = woke.minusDays(1).atTime(23, 0).atZone(ZoneId.systemDefault())
        val until = woke.atTime(6, 30).atZone(ZoneId.systemDefault())
        HealthConnectClient.getOrCreate(context).insertRecords(
            listOf(SleepSessionRecord(from.toInstant(), from.offset, until.toInstant(), until.offset, Metadata.autoRecorded(phone))),
        )
        assertEquals(listOf(Night(woke.toString(), 450)), health.nights())
    }

    @Test
    fun sendsTheFormatTheServerReads() {
        val body = syncBody(listOf(Day("2026-12-25", 2000, 300)), listOf(Night("2026-12-25", 450)), "permission")
        assertEquals("""{"days":[{"day":"2026-12-25","count":2000,"typed":300}],"nights":[{"day":"2026-12-25","minutes":450}],"problem":"permission"}""", body.toString())
    }
}
