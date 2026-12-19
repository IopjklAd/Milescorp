"""Atomic ingestion for a single configured board. No network I/O here."""
from datetime import timedelta, timezone

from app.models.esp32_sensors import MOD, require

DDL = (
    """CREATE TABLE IF NOT EXISTS esp_motion(
       publication INTEGER PRIMARY KEY REFERENCES esp_publication(id) ON DELETE CASCADE,
       changed_at_ms INTEGER CHECK(changed_at_ms BETWEEN 0 AND 4294967295))""",
    """CREATE TABLE IF NOT EXISTS esp_boot(
       id INTEGER PRIMARY KEY, device_id TEXT NOT NULL, boot_id TEXT NOT NULL,
       firmware TEXT NOT NULL, uptime_ms INTEGER NOT NULL,
       UNIQUE(device_id,boot_id))""",
    """CREATE TABLE IF NOT EXISTS esp_publication(
       id INTEGER PRIMARY KEY, boot INTEGER NOT NULL REFERENCES esp_boot(id),
       sensor_id TEXT NOT NULL, epoch INTEGER NOT NULL, sequence INTEGER NOT NULL,
       sampled_at_ms INTEGER NOT NULL, uptime_ms INTEGER NOT NULL, age_ms INTEGER NOT NULL,
       received_utc TEXT NOT NULL, acquired_estimate_utc TEXT NOT NULL,
       validity TEXT NOT NULL CHECK(validity IN ('valid','invalid','stale')),
       value INTEGER, unit TEXT NOT NULL, range_status INTEGER, error TEXT,
       data_origin TEXT NOT NULL DEFAULT 'real' CHECK(data_origin='real'),
       CHECK((validity='valid')=(value IS NOT NULL)),
       UNIQUE(boot,sensor_id,epoch,sequence))""",
    """CREATE INDEX IF NOT EXISTS esp_recent ON esp_publication(boot,sensor_id,id)""",
    """CREATE INDEX IF NOT EXISTS esp_history ON esp_publication(sensor_id,id)
       WHERE validity='valid'""",
    """CREATE TABLE IF NOT EXISTS esp_event(
       id INTEGER PRIMARY KEY, boot INTEGER NOT NULL REFERENCES esp_boot(id),
       sensor_id TEXT NOT NULL, state TEXT NOT NULL, error TEXT,
       received_utc TEXT NOT NULL, uptime_ms INTEGER, sequence INTEGER,
       sampled_at_ms INTEGER, age_ms INTEGER, range_status INTEGER)""",
    "CREATE INDEX IF NOT EXISTS esp_transition ON esp_event(boot,sensor_id,id)",
)


def forward(new, old):
    delta = (new - old) % MOD
    require(delta < MOD // 2, "out_of_order")
    return delta


def transition(conn, boot, sid, state, error, now, uptime=None, sample=None):
    prev = conn.execute(
        "SELECT state,error FROM esp_event WHERE boot=? AND sensor_id=? ORDER BY id DESC LIMIT 1",
        (boot, sid)).fetchone()
    if prev and tuple(prev) == (state, error):
        return
    fields = ((sample.sequence, sample.sampled_at_ms, sample.age_ms, sample.range_status)
              if sample else (None,) * 4)
    conn.execute(
        """INSERT INTO esp_event(boot,sensor_id,state,error,received_utc,uptime_ms,
           sequence,sampled_at_ms,age_ms,range_status) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (boot, sid, state, error, now, uptime, *fields))


def publication(conn, boot, uptime, x, received):
    now = received.isoformat()
    transition(conn, boot, x.id, x.validity, x.error, now, uptime, x)
    if not x.online:
        return 0
    prev = conn.execute(
        "SELECT * FROM esp_publication WHERE boot=? AND sensor_id=? ORDER BY id DESC LIMIT 1",
        (boot, x.id)).fetchone()
    epoch = 0
    if prev:
        epoch = prev["epoch"]
        step = forward(x.sequence, prev["sequence"])
        ticks = forward(x.sampled_at_ms, prev["sampled_at_ms"])
        if x.id == "motion_01":
            old = conn.execute("SELECT changed_at_ms FROM esp_motion WHERE publication=?",
                               (prev["id"],)).fetchone()
            require(old is not None, "motion_metadata")
            if not step:
                require(old[0] == x.changed_at_ms, "publication_conflict")
            elif old[0] != x.changed_at_ms:
                require(x.changed_at_ms is not None and
                        0 < forward(x.changed_at_ms, prev["sampled_at_ms"]) <= ticks,
                        "motion_order")
            elif x.validity == prev["validity"] == "valid":
                require(x.reading == prev["value"], "motion_transition")
        if not step:
            # Age may grow and the firmware may hide a formerly valid value.
            require(not ticks and x.range_status == prev["range_status"] and
                    x.error == prev["error"] and x.age_ms >= prev["age_ms"] and
                    (x.validity == "stale" or
                     (x.validity == prev["validity"] and x.reading == prev["value"])),
                    "publication_conflict")
            return 0
        require(ticks > 0, "timestamp_order")
        epoch += int(x.sequence < prev["sequence"])
    estimate = received - timedelta(milliseconds=x.age_ms)
    cursor = conn.execute(
        """INSERT INTO esp_publication(boot,sensor_id,epoch,sequence,sampled_at_ms,
           uptime_ms,age_ms,received_utc,acquired_estimate_utc,validity,value,unit,
           range_status,error) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (boot, x.id, epoch, x.sequence, x.sampled_at_ms, uptime, x.age_ms,
         now, estimate.isoformat(), x.validity, x.reading, x.unit, x.range_status, x.error))
    if x.id == "motion_01":
        conn.execute("INSERT INTO esp_motion(publication,changed_at_ms) VALUES(?,?)",
                     (cursor.lastrowid, x.changed_at_ms))
    return 1


def current_boot(conn, device):
    return conn.execute(
        "SELECT id,boot_id,uptime_ms,firmware FROM esp_boot WHERE device_id=? ORDER BY id DESC LIMIT 1",
        (device,)).fetchone()


def persist(db, frame, received):
    require(received.utcoffset() is not None, "utc")
    received = received.astimezone(timezone.utc)
    conn = db._get_connection()
    if conn.in_transaction:
        raise RuntimeError("active_transaction")
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        row = current_boot(conn, frame.device_id)
        if row and row[1] == frame.boot_id:
            require(row[3] == frame.firmware, "boot_profile")
            boot = row[0]
            if forward(frame.uptime_ms, row[2]):
                conn.execute("UPDATE esp_boot SET uptime_ms=? WHERE id=?", (frame.uptime_ms, boot))
        else:
            require(not conn.execute("SELECT 1 FROM esp_boot WHERE device_id=? AND boot_id=?",
                                     (frame.device_id, frame.boot_id)).fetchone(), "retired_boot")
            boot = conn.execute(
                "INSERT INTO esp_boot(device_id,boot_id,firmware,uptime_ms) VALUES(?,?,?,?)",
                (frame.device_id, frame.boot_id, frame.firmware, frame.uptime_ms)).lastrowid
        previous = conn.execute(
            "SELECT state FROM esp_event WHERE boot=? AND sensor_id='*' ORDER BY id DESC LIMIT 1",
            (boot,)).fetchone()
        if previous and previous[0] == "disconnected":
            transition(conn, boot, "*", "connected", None, received.isoformat(), frame.uptime_ms)
        return sum(publication(conn, boot, frame.uptime_ms, x, received) for x in frame.sensors)


def outage(db, device, reason, received):
    conn = db._get_connection()
    if conn.in_transaction:
        raise RuntimeError("active_transaction")
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        boot = current_boot(conn, device)
        if boot:
            transition(conn, boot[0], "*", "disconnected", reason, received.isoformat())
