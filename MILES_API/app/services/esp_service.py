"""Queries for the configured device, independent of legacy/simulated history."""
from collections import Counter

from app.services.sensor_service import SensorService

SOURCE = "esp_publication p JOIN esp_boot b ON b.id=p.boot"


class ESP32Service(SensorService):
    def get_last_measurement(self, sensor_id):
        return self.provider.get_measurement(sensor_id)

    def is_stale(self, sensor_id, max_age_seconds=5):
        row = self.get_last_measurement(sensor_id)
        return bool(row and row["data_validity"] == "stale")

    def _where(self, sensor_id, start, end):
        # Reuse the v2 timezone and date range checks.
        _, args = self._history_filters(sensor_id, start, end)
        where = "p.sensor_id=? AND b.device_id=? AND p.validity='valid'"
        if start:
            where += " AND p.acquired_estimate_utc>=?"
        if end:
            where += " AND p.acquired_estimate_utc<=?"
        return where, [sensor_id, self.provider.device, *args[2:]]

    def count_measurements(self, sensor_id, start_time=None, end_time=None):
        where, args = self._where(sensor_id, start_time, end_time)
        return self.database._get_connection().execute(
            f"SELECT COUNT(*) FROM {SOURCE} WHERE {where}", args).fetchone()[0]

    def get_measurements_history(self, sensor_id, start_time=None, end_time=None,
                                 limit=50, offset=0):
        where, args = self._where(sensor_id, start_time, end_time)
        rows = self.database._get_connection().execute(
            f"""SELECT p.id,p.sensor_id,p.value,p.unit,p.data_origin,p.validity data_validity,
                p.acquired_estimate_utc timestamp_utc,p.received_utc,p.uptime_ms,p.age_ms,
                p.sampled_at_ms,p.sequence,p.epoch,p.range_status,b.firmware,m.changed_at_ms
                FROM {SOURCE} LEFT JOIN esp_motion m ON m.publication=p.id
                WHERE {where} ORDER BY p.id DESC LIMIT ? OFFSET ?""",
            [*args, limit, offset])
        results = [dict(row) for row in rows]
        if sensor_id != "motion_01":
            for item in results:
                del item["changed_at_ms"]
        return results

    def telemetry(self):
        rows = self.database._get_connection().execute(
            f"""SELECT p.sensor_id, p.unit, p.data_origin, COUNT(*) count,
                MIN(p.value) minimum, MAX(p.value) maximum, AVG(p.value) average,
                MAX(p.received_utc) latest FROM {SOURCE}
                WHERE b.device_id=? AND p.validity='valid'
                GROUP BY p.sensor_id,p.unit,p.data_origin ORDER BY p.sensor_id""",
            (self.provider.device,))
        stats = [dict(x) for x in rows]
        by_unit = Counter()
        for stat in stats:
            by_unit[stat["unit"]] += stat["count"]
        return dict(total_measurements=sum(x["count"] for x in stats),
                    average_value=None, statistics=stats,
                    measurements_by_unit=dict(by_unit),
                    last_update=max((x["latest"] for x in stats), default=None),
                    connector=self.provider.health_check())
