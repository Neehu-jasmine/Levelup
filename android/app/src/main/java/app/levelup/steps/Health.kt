package app.levelup.steps

import android.content.Context
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.HealthConnectFeatures
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.SleepSessionRecord
import androidx.health.connect.client.records.StepsRecord
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.request.AggregateGroupByPeriodRequest
import androidx.health.connect.client.request.AggregateRequest
import androidx.health.connect.client.request.ReadRecordsRequest
import androidx.health.connect.client.time.TimeRangeFilter
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.Period
import java.time.ZoneId

private const val DAYS = 7L

/** A night runs from six in the evening to six in the evening, and belongs to the day it ends on. */
private const val EVENING = 18

/** Reads steps and sleep from Health Connect, which adds up the phone's own counter and other apps. */
class Health(private val context: Context) {
    private val client by lazy { HealthConnectClient.getOrCreate(context) }

    val status get() = HealthConnectClient.getSdkStatus(context)
    val ready get() = status == HealthConnectClient.SDK_AVAILABLE

    private val background get() = client.features.getFeatureStatus(
        HealthConnectFeatures.FEATURE_READ_HEALTH_DATA_IN_BACKGROUND,
    ) == HealthConnectFeatures.FEATURE_STATUS_AVAILABLE

    fun wanted(): Set<String> = buildSet {
        add(STEPS)
        add(SLEEP)
        if (background) add(HealthPermission.PERMISSION_READ_HEALTH_DATA_IN_BACKGROUND)
    }

    private suspend fun granted() = client.permissionController.getGrantedPermissions()
    suspend fun mayRead() = STEPS in granted()
    suspend fun mayReadSleep() = SLEEP in granted()
    suspend fun mayReadAlone() = HealthPermission.PERMISSION_READ_HEALTH_DATA_IN_BACKGROUND in granted()

    /** Today and the six days before it. Days without a number are left out, not sent as zero. */
    suspend fun days(): List<Day> {
        val today = LocalDate.now()
        val range = TimeRangeFilter.between(today.minusDays(DAYS - 1).atStartOfDay(), LocalDateTime.now())
        val typed = typed(range)
        return client.aggregateGroupByPeriod(
            AggregateGroupByPeriodRequest(setOf(StepsRecord.COUNT_TOTAL), range, Period.ofDays(1)),
        ).mapNotNull { day ->
            val total = day.result[StepsRecord.COUNT_TOTAL] ?: return@mapNotNull null
            val date = day.startTime.toLocalDate()
            val byHand = minOf(total, typed[date] ?: 0)
            Day(date.toString(), total - byHand, byHand)
        }
    }

    /** Steps somebody entered by hand in a health app, for each day. */
    private suspend fun typed(range: TimeRangeFilter): Map<LocalDate, Long> {
        val found = mutableMapOf<LocalDate, Long>()
        var page: String? = null
        do {
            val answer = client.readRecords(ReadRecordsRequest(StepsRecord::class, range, pageToken = page))
            for (record in answer.records) {
                if (record.metadata.recordingMethod != Metadata.RECORDING_METHOD_MANUAL_ENTRY) continue
                val date = record.startTime.atZone(record.startZoneOffset ?: ZoneId.systemDefault()).toLocalDate()
                found.merge(date, record.count, Long::plus)
            }
            page = answer.pageToken
        } while (!page.isNullOrEmpty())
        return found
    }

    /** Sleep for today and the six days before it. Nights without a number are left out. */
    suspend fun nights(): List<Night> {
        if (!mayReadSleep()) return emptyList()
        val today = LocalDate.now()
        return (0 until DAYS).mapNotNull { back ->
            val date = today.minusDays(back)
            val range = TimeRangeFilter.between(date.minusDays(1).atTime(EVENING, 0), date.atTime(EVENING, 0))
            val slept = client.aggregate(AggregateRequest(setOf(SleepSessionRecord.SLEEP_DURATION_TOTAL), range))
            slept[SleepSessionRecord.SLEEP_DURATION_TOTAL]?.let { Night(date.toString(), it.toMinutes()) }
        }
    }

    companion object {
        val STEPS = HealthPermission.getReadPermission(StepsRecord::class)
        val SLEEP = HealthPermission.getReadPermission(SleepSessionRecord::class)
    }
}
